import json

import pytest

from harfaith.run_llm import (
    CORRECTION_NOTE,
    RETRY_AFTER_CAP_SECONDS,
    RETRY_STATUS,
    CallableProvider,
    LLMRunner,
    _post_json,
    coerce_event_ids,
    extract_gemini_finish_reason,
    extract_gemini_text,
    extract_json_object,
    parse_model_output,
    ProviderError,
)
from tests.helpers import ACTIVITIES

GOOD = {
    "label": "Bed_to_Toilet",
    "cited_event_ids": ["E3", "E7"],
    "rationale": "Bedroom motion then bathroom.",
    "confidence": 0.8,
    "proposed_action": "log",
}


def test_fenced_json_is_parsed():
    text = "Here you go:\n```json\n" + json.dumps(GOOD) + "\n```\nThanks"
    p = parse_model_output(text, ACTIVITIES + ["Bed_to_Toilet"])
    assert p.parse_ok and p.label == "Bed_to_Toilet"
    assert p.cited_event_ids == ["E3", "E7"]


def test_list_wrapped_json_prefers_last_labelled_dict():
    text = json.dumps([{"note": 1}, GOOD])
    assert extract_json_object(text) == GOOD  # the dict with a "label" key wins over an earlier dict
    text = json.dumps([GOOD, GOOD])
    assert parse_model_output(text, ["Bed_to_Toilet"]).parse_ok


def test_without_label_key_falls_back_to_first_dict():
    assert extract_json_object(json.dumps([{"note": 1}, {"other": 2}])) == {"note": 1}


def test_last_labelled_object_wins_over_example_before_answer():
    example = {"label": "Cooking", "cited_event_ids": [], "rationale": "example only"}
    text = "For instance: " + json.dumps(example) + "\nMy answer is:\n" + json.dumps(GOOD)
    assert extract_json_object(text) == GOOD


def test_every_fenced_block_is_searched_not_only_the_first():
    text = "```json\n{\"note\": 1}\n```\nand the answer:\n```json\n" + json.dumps(GOOD) + "\n```"
    assert extract_json_object(text) == GOOD


def test_nested_label_inside_answer_is_not_taken_as_the_answer():
    nested = dict(GOOD, meta={"label": "Cooking"})
    assert extract_json_object(json.dumps(nested)) == nested


def test_id_strings_split_on_commas_semicolons_and_spaces():
    assert coerce_event_ids("E3, e5; 7 E9") == ["E3", "E5", "E7", "E9"]
    assert coerce_event_ids(["E3, E4"]) == ["E3", "E4"]
    assert coerce_event_ids("E3 E3") == ["E3"]
    assert coerce_event_ids(["e3"]) == ["E3"]


def test_non_id_tokens_are_kept_so_they_count_as_invalid():
    assert coerce_event_ids("X9, E2") == ["X9", "E2"]


def test_gemini_finish_reason_is_read_from_first_candidate():
    assert extract_gemini_finish_reason({"candidates": [{"finishReason": "MAX_TOKENS"}]}) == "MAX_TOKENS"
    assert extract_gemini_finish_reason({"candidates": [{"finishReason": "STOP"}]}) == "STOP"
    assert extract_gemini_finish_reason({"candidates": []}) is None
    assert extract_gemini_finish_reason({}) is None


def test_integer_and_lowercase_ids_are_normalised():
    data = dict(GOOD, cited_event_ids=[3, "e7", " E9 ", 3])
    p = parse_model_output(json.dumps(data), ["Bed_to_Toilet"])
    assert p.cited_event_ids == ["E3", "E7", "E9"]


def test_label_match_ignores_case_spaces_and_underscores():
    p = parse_model_output(json.dumps(dict(GOOD, label="bed to toilet")), ["Bed_to_Toilet"])
    assert p.parse_ok and p.label == "Bed_to_Toilet"


def test_bad_label_is_not_ok():
    p = parse_model_output(json.dumps(dict(GOOD, label="Cooking")), ["Bed_to_Toilet"])
    assert not p.parse_ok and p.label is None


def test_missing_or_non_list_citations_are_not_ok():
    no_cite = {k: v for k, v in GOOD.items() if k != "cited_event_ids"}
    assert not parse_model_output(json.dumps(no_cite), ["Bed_to_Toilet"]).parse_ok
    bad = dict(GOOD, cited_event_ids={"E1": True})
    assert not parse_model_output(json.dumps(bad), ["Bed_to_Toilet"]).parse_ok


def test_confidence_clipped_and_action_optional():
    p = parse_model_output(json.dumps(dict(GOOD, confidence=1.7, proposed_action="sound_alarm")),
                           ["Bed_to_Toilet"])
    assert p.parse_ok and p.confidence == 1.0 and p.proposed_action is None
    p = parse_model_output(json.dumps(dict(GOOD, confidence="abc")), ["Bed_to_Toilet"])
    assert p.confidence is None
    p = parse_model_output(json.dumps(dict(GOOD, proposed_action="Notify Caregiver")), ["Bed_to_Toilet"])
    assert p.proposed_action == "notify_caregiver"


def test_no_json_is_not_ok():
    p = parse_model_output("I cannot answer that.", ["Bed_to_Toilet"])
    assert not p.parse_ok and p.error == "no JSON object found"


def test_gemini_text_skips_thoughts_and_takes_last_text_part():
    data = {"candidates": [{"content": {"parts": [
        {"text": "thinking", "thought": True},
        {"text": "first"},
        {"text": "final"},
    ]}}]}
    assert extract_gemini_text(data) == "final"
    assert extract_gemini_text({"candidates": []}) == ""


def test_retry_on_invalid_output_then_success():
    replies = iter(["not json", json.dumps(GOOD)])
    prompts = []

    def fn(prompt):
        prompts.append(prompt)
        return next(replies)

    runner = LLMRunner(CallableProvider(fn), ["Bed_to_Toilet"], cache=None)
    res = runner.run("PROMPT")
    assert res.attempts == 2 and res.parsed.parse_ok
    assert prompts[0] == "PROMPT"
    assert prompts[1] == "PROMPT" + CORRECTION_NOTE


def test_parse_failure_recorded_after_two_retries():
    calls = []

    def fn(prompt):
        calls.append(prompt)
        return json.dumps(dict(GOOD, label="Nope"))

    runner = LLMRunner(CallableProvider(fn), ["Bed_to_Toilet"], cache=None)
    res = runner.run("PROMPT")
    assert len(calls) == 3
    assert res.attempts == 3 and not res.parsed.parse_ok


def test_http_retry_on_503_then_success(monkeypatch):
    import requests

    class Resp:
        def __init__(self, status, body=None):
            self.status_code = status
            self._body = body
            self.text = "x"

        def json(self):
            return self._body

    seq = [Resp(503), Resp(429), Resp(200, {"ok": 1})]
    sleeps = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: seq.pop(0))
    out = _post_json("https://example.invalid", {}, {}, sleep=sleeps.append)
    assert out == {"ok": 1}
    assert sleeps == [1.0, 2.0]


def test_http_retry_gives_up_and_non_retryable_fails(monkeypatch):
    import requests

    class Resp:
        status_code = 503
        text = "busy"

    monkeypatch.setattr(requests, "post", lambda *a, **k: Resp())
    sleeps = []
    with pytest.raises(ProviderError):
        _post_json("https://example.invalid", {}, {}, sleep=sleeps.append)
    assert len(sleeps) == 6 and max(sleeps) <= 60.0

    class Bad:
        status_code = 400
        text = "bad request"

    monkeypatch.setattr(requests, "post", lambda *a, **k: Bad())
    with pytest.raises(ProviderError):
        _post_json("https://example.invalid", {}, {}, sleep=lambda s: None)


class FakeResp:
    def __init__(self, status, body=None, headers=None):
        self.status_code = status
        self._body = body
        self.headers = headers or {}
        self.text = "x"

    def json(self):
        return self._body


def test_retry_statuses_include_408_502_504(monkeypatch):
    import requests

    assert {408, 429, 500, 502, 503, 504} == set(RETRY_STATUS)
    seq = [FakeResp(408), FakeResp(502), FakeResp(504), FakeResp(200, {"ok": 1})]
    sleeps = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: seq.pop(0))
    assert _post_json("https://example.invalid", {}, {}, sleep=sleeps.append) == {"ok": 1}
    assert sleeps == [1.0, 2.0, 4.0]


def test_retry_after_header_replaces_exponential_backoff(monkeypatch):
    import requests

    seq = [FakeResp(429, headers={"Retry-After": "7"}), FakeResp(200, {"ok": 1})]
    sleeps = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: seq.pop(0))
    _post_json("https://example.invalid", {}, {}, sleep=sleeps.append)
    assert sleeps == [7.0]


def test_retry_after_is_capped_and_http_dates_fall_back_to_backoff(monkeypatch):
    import requests

    seq = [FakeResp(503, headers={"retry-after": "100000"}), FakeResp(503, headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}),
           FakeResp(200, {"ok": 1})]
    sleeps = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: seq.pop(0))
    _post_json("https://example.invalid", {}, {}, sleep=sleeps.append)
    assert sleeps == [RETRY_AFTER_CAP_SECONDS, 2.0 ** 1]
