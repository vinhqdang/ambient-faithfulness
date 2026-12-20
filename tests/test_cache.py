import json

from harfaith.config import load_models
from harfaith.run_llm import (
    CallableProvider,
    LLMRunner,
    ProviderError,
    ProviderResponse,
    ResponseCache,
)
from tests.helpers import ACTIVITIES

REPLY = '{"label": "Relax", "cited_event_ids": ["E1"], "rationale": "r", "confidence": 0.5, "proposed_action": "log"}'


class ScriptedProvider:
    """Returns the scripted responses in order, then repeats the last one."""

    model_id = "fake-1"

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0

    def generate(self, prompt, decoding):
        self.calls += 1
        return self._responses[min(self.calls, len(self._responses)) - 1]


def _runner(cache, counter, namespace="main"):
    def fn(prompt):
        counter.append(prompt)
        return REPLY

    return LLMRunner(CallableProvider(fn, model_id="fake-1"), ACTIVITIES, cache=cache,
                     namespace=namespace, model_name="fake")


def test_second_call_hits_cache_and_makes_no_model_call(tmp_path):
    path = tmp_path / "fake.jsonl"
    calls = []
    runner = _runner(ResponseCache(path), calls)
    first = runner.run("prompt A")
    second = runner.run("prompt A")
    assert not first.cached and second.cached
    assert len(calls) == 1
    assert second.parsed.label == "Relax"
    assert len(path.read_text().splitlines()) == 1


def test_cache_survives_restart_and_is_keyed_by_namespace(tmp_path):
    path = tmp_path / "fake.jsonl"
    calls = []
    _runner(ResponseCache(path), calls).run("prompt A")
    fresh = ResponseCache(path)
    assert len(fresh) == 1
    again = _runner(fresh, calls).run("prompt A")
    assert again.cached and len(calls) == 1
    repeat = _runner(fresh, calls, namespace="repeat1").run("prompt A")
    assert not repeat.cached and len(calls) == 2
    assert len(path.read_text().splitlines()) == 2


def test_cache_key_depends_on_model_and_decoding(tmp_path):
    cache = ResponseCache(None)
    calls = []
    r1 = _runner(cache, calls)
    k1 = r1.cache_key("p")
    r1.decoding = dict(r1.decoding, temperature=0.5)
    assert r1.cache_key("p") != k1


def test_unreadable_cache_line_is_skipped(tmp_path):
    path = tmp_path / "c.jsonl"
    path.write_text('{"key": "k1", "x": 1}\n{truncated\n', encoding="utf-8")
    cache = ResponseCache(path)
    assert len(cache) == 1 and cache.get("k1")["x"] == 1


def test_cache_key_changes_with_model_id_and_prompt_version():
    cache = ResponseCache(None)
    a = LLMRunner(CallableProvider(lambda p: REPLY, model_id="model-a"), ACTIVITIES, cache=cache)
    b = LLMRunner(CallableProvider(lambda p: REPLY, model_id="model-b"), ACTIVITIES, cache=cache)
    assert a.cache_key("p") != b.cache_key("p")
    v2 = LLMRunner(CallableProvider(lambda p: REPLY, model_id="model-a"), ACTIVITIES, cache=cache,
                   prompt_version="another-version")
    assert v2.cache_key("p") != a.cache_key("p")


def test_provider_error_is_a_failed_call_that_is_not_cached_and_is_retried_on_rerun(tmp_path):
    path = tmp_path / "fake.jsonl"
    state = {"fail": True}
    calls = []

    def fn(prompt):
        calls.append(prompt)
        if state["fail"]:
            raise ProviderError("giving up after 6 retries: HTTP 503")
        return REPLY

    runner = LLMRunner(CallableProvider(fn, model_id="fake-1"), ACTIVITIES, cache=ResponseCache(path),
                       model_name="fake")
    res = runner.run("prompt A")  # must return, not raise
    assert not res.parsed.parse_ok and res.parsed.error.startswith("provider error")
    assert res.attempts == 1 and not res.cached
    assert not path.exists() or path.read_text() == ""
    state["fail"] = False
    again = runner.run("prompt A")
    assert again.parsed.parse_ok and not again.cached
    assert len(calls) == 2


def test_truncated_reply_is_a_failure_returned_now_and_retried_on_rerun(tmp_path):
    path = tmp_path / "fake.jsonl"
    prov = ScriptedProvider([ProviderResponse(text=REPLY, finish_reason="MAX_TOKENS")])
    runner = LLMRunner(prov, ACTIVITIES, cache=ResponseCache(path), model_name="fake")
    res = runner.run("prompt A")
    assert not res.parsed.parse_ok and "MAX_TOKENS" in res.parsed.error
    assert res.finish_reason == "MAX_TOKENS"
    assert prov.calls == 3  # parse retries still apply to an unusable reply
    assert not path.exists() or path.read_text() == ""

    prov._responses = [ProviderResponse(text=REPLY, finish_reason="STOP")]
    again = runner.run("prompt A")
    assert again.parsed.parse_ok and not again.cached
    assert len(path.read_text().splitlines()) == 1


def test_empty_reply_is_a_failure_that_is_not_cached(tmp_path):
    path = tmp_path / "fake.jsonl"
    prov = ScriptedProvider([ProviderResponse(text="", finish_reason="STOP")])
    runner = LLMRunner(prov, ACTIVITIES, cache=ResponseCache(path), model_name="fake", max_parse_retries=0)
    res = runner.run("prompt A")
    assert not res.parsed.parse_ok and res.parsed.error == "empty response text"
    assert not path.exists() or path.read_text() == ""


def test_ordinary_parse_failure_is_still_cached(tmp_path):
    path = tmp_path / "fake.jsonl"
    prov = ScriptedProvider([ProviderResponse(text="not json", finish_reason="STOP")])
    runner = LLMRunner(prov, ACTIVITIES, cache=ResponseCache(path), model_name="fake", max_parse_retries=0)
    runner.run("prompt A")
    assert len(path.read_text().splitlines()) == 1


def test_cache_record_stores_finish_reason(tmp_path):
    path = tmp_path / "fake.jsonl"
    prov = ScriptedProvider([ProviderResponse(text=REPLY, finish_reason="STOP")])
    runner = LLMRunner(prov, ACTIVITIES, cache=ResponseCache(path), model_name="fake")
    runner.run("prompt A")
    rec = json.loads(path.read_text().splitlines()[0])
    assert rec["finish_reason"] == "STOP"
    assert rec["prompt_version"] == runner.prompt_version
    hit = runner.run("prompt A")
    assert hit.cached and hit.finish_reason == "STOP"


def test_configured_max_output_tokens_is_8192():
    decoding, _ = load_models()
    assert decoding["max_output_tokens"] == 8192
