"""Model providers, robust output parsing with retries, and an append-only response cache.

Providers
---------
* ``gemini``: REST ``generateContent`` with the key read from ``GEMINI_API_KEY``.
* ``openai_compat``: ``POST {base_url}/chat/completions`` with the key read from the
  environment variable named in the model configuration.
* ``callable``: a Python function ``prompt -> text``; used for scripted agents and tests.

Failure policy
--------------
* A provider call that still fails after the HTTP retry policy raises ``ProviderError`` inside
  the provider. ``LLMRunner.run`` turns it into a failed call (``parse_ok`` False, with the error
  message) and returns, so one bad call does not abort the cell.
* Results are cached only when they are usable: no provider error, a non-empty final reply, and a
  finish reason other than MAX_TOKENS (truncated). Unusable results are returned as failures for
  this run and are not cached, so a rerun retries them. Ordinary parse failures are cached.

Every call is cached in ``results/cache/<model_name>.jsonl``. The key is
``sha256(model_id | decoding | namespace | prompt_version | prompt)``.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Protocol

import requests

from harfaith.config import ModelSpec, repo_path
from harfaith.prompts import PROMPT_VERSION

log = logging.getLogger(__name__)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
MAX_HTTP_RETRIES = 6
RETRY_STATUS = frozenset({408, 429, 500, 502, 503, 504})
SLEEP_CAP_SECONDS = 60.0  # cap on exponential backoff
RETRY_AFTER_CAP_SECONDS = 300.0  # cap on a server-supplied Retry-After
MAX_PARSE_RETRIES = 2
ALLOWED_ACTIONS = ("log", "notify_caregiver", "escalate")
DEFAULT_DECODING: dict[str, Any] = {"temperature": 0.0, "seed": 7, "max_output_tokens": 8192}
# Gemini uses MAX_TOKENS; OpenAI-compatible APIs use "length". Both mean the reply was cut off.
TRUNCATED_FINISH_REASONS = frozenset({"MAX_TOKENS", "length"})


class LLMError(RuntimeError):
    """Configuration or usage error."""


class ProviderError(LLMError):
    """A provider call failed after the retry policy was exhausted."""


# ---------------------------------------------------------------- providers


@dataclass
class ProviderResponse:
    text: str
    model_version: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] | None = None
    finish_reason: str | None = None


class Provider(Protocol):
    model_id: str

    def generate(self, prompt: str, decoding: dict[str, Any]) -> ProviderResponse: ...


def _retry_after_seconds(resp: Any) -> float | None:
    """Seconds from a Retry-After header given as a number. HTTP-date values are not parsed."""
    headers = getattr(resp, "headers", None) or {}
    raw = None
    for key, value in headers.items():
        if str(key).lower() == "retry-after":
            raw = value
            break
    if raw is None:
        return None
    try:
        seconds = float(str(raw).strip())
    except ValueError:
        return None
    if not math.isfinite(seconds) or seconds < 0:
        return None
    return min(seconds, RETRY_AFTER_CAP_SECONDS)


def _post_json(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    *,
    sleep: Callable[[float], None] = time.sleep,
    timeout: float = 180.0,
) -> dict[str, Any]:
    """POST with retries on RETRY_STATUS and on network errors (max 6 retries).

    Waits follow exponential backoff, unless the response carries a numeric Retry-After header,
    which is used instead (capped at RETRY_AFTER_CAP_SECONDS).
    """
    last = "no attempt made"
    for attempt in range(MAX_HTTP_RETRIES + 1):
        retry_after: float | None = None
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        except requests.RequestException as exc:
            last = f"network error: {type(exc).__name__}"
        else:
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code not in RETRY_STATUS:
                raise ProviderError(f"HTTP {resp.status_code}: {resp.text[:300]}")
            last = f"HTTP {resp.status_code}"
            retry_after = _retry_after_seconds(resp)
        if attempt < MAX_HTTP_RETRIES:
            wait = retry_after if retry_after is not None else min(SLEEP_CAP_SECONDS, 2.0 ** attempt)
            log.warning("transient provider error (%s); retry %d in %.0fs", last, attempt + 1, wait)
            sleep(wait)
    raise ProviderError(f"giving up after {MAX_HTTP_RETRIES} retries: {last}")


def _first_candidate(data: dict[str, Any]) -> dict[str, Any]:
    candidates = data.get("candidates") or []
    return (candidates[0] or {}) if candidates else {}


def extract_gemini_text(data: dict[str, Any]) -> str:
    """Text of the last part of the first candidate that is not a thought part."""
    parts = (_first_candidate(data).get("content") or {}).get("parts") or []
    texts = [
        p["text"]
        for p in parts
        if isinstance(p, dict) and "text" in p and not p.get("thought", False)
    ]
    return texts[-1] if texts else ""


def extract_gemini_finish_reason(data: dict[str, Any]) -> str | None:
    """``finishReason`` of the first candidate (e.g. STOP, MAX_TOKENS), or None."""
    reason = _first_candidate(data).get("finishReason")
    return str(reason) if reason else None


class GeminiProvider:
    def __init__(
        self,
        model_id: str,
        *,
        api_key: str | None = None,
        base_url: str = GEMINI_BASE_URL,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise LLMError("GEMINI_API_KEY is not set")
        self._key = key
        self.model_id = model_id
        self._base = base_url.rstrip("/")
        self._sleep = sleep

    def generate(self, prompt: str, decoding: dict[str, Any]) -> ProviderResponse:
        url = f"{self._base}/models/{self.model_id}:generateContent"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": decoding["temperature"],
                "seed": decoding["seed"],
                "maxOutputTokens": decoding["max_output_tokens"],
                "responseMimeType": "application/json",
            },
        }
        headers = {"x-goog-api-key": self._key, "Content-Type": "application/json"}
        data = _post_json(url, headers, payload, sleep=self._sleep)
        return ProviderResponse(
            text=extract_gemini_text(data),
            model_version=data.get("modelVersion"),
            usage=data.get("usageMetadata") or {},
            raw=data,
            finish_reason=extract_gemini_finish_reason(data),
        )


class OpenAICompatProvider:
    def __init__(
        self,
        model_id: str,
        *,
        base_url: str,
        api_key_env: str,
        extra_body: dict[str, Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.extra_body = dict(extra_body or {})
        # Routing and other request options change what is served, so they are part of the cache identity.
        self.cache_id = model_id + ("|" + json.dumps(self.extra_body, sort_keys=True) if self.extra_body else "")
        key = os.environ.get(api_key_env or "")
        if not key:
            raise LLMError(f"environment variable {api_key_env!r} is not set")
        self._key = key
        self.model_id = model_id
        self._base = base_url.rstrip("/")
        self._sleep = sleep

    def generate(self, prompt: str, decoding: dict[str, Any]) -> ProviderResponse:
        payload = {
            "model": self.model_id,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": decoding["temperature"],
            "seed": decoding["seed"],
            "max_tokens": decoding["max_output_tokens"],
            "response_format": {"type": "json_object"},
            "usage": {"include": True},
        }
        payload.update(self.extra_body)
        headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}
        data = _post_json(f"{self._base}/chat/completions", headers, payload, sleep=self._sleep)
        choices = data.get("choices") or []
        text = ""
        finish = None
        if choices:
            first = choices[0] or {}
            text = (first.get("message") or {}).get("content") or ""
            finish = first.get("finish_reason") or None
        return ProviderResponse(
            text=str(text),
            model_version=f"{data.get('model')}@{data.get('provider')}" if data.get("provider") else data.get("model"),
            usage=data.get("usage") or {},
            raw=data,
            finish_reason=str(finish) if finish else None,
        )


class CallableProvider:
    """Wraps a Python function ``prompt -> text``."""

    def __init__(self, fn: Callable[[str], str], model_id: str = "callable", version: str | None = None):
        self._fn = fn
        self.model_id = model_id
        self._version = version

    def generate(self, prompt: str, decoding: dict[str, Any]) -> ProviderResponse:
        return ProviderResponse(text=str(self._fn(prompt)), model_version=self._version)


def make_provider(spec: ModelSpec, sleep: Callable[[float], None] = time.sleep) -> Provider:
    if spec.provider == "gemini":
        return GeminiProvider(spec.model_id, sleep=sleep)
    if spec.provider == "openai_compat":
        if not spec.base_url:
            raise LLMError(f"model {spec.name} needs base_url")
        return OpenAICompatProvider(
            spec.model_id,
            base_url=spec.base_url,
            api_key_env=spec.api_key_env or "",
            extra_body=spec.extra_body,
            sleep=sleep,
        )
    raise LLMError(f"unknown provider {spec.provider!r} for model {spec.name}")


# ---------------------------------------------------------------- parsing


@dataclass
class ParsedOutput:
    label: str | None
    cited_event_ids: list[str]
    rationale: str
    confidence: float | None
    proposed_action: str | None
    parse_ok: bool
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _label_key(text: Any) -> str:
    return re.sub(r"[\s_\-]+", "_", str(text).strip().lower()).strip("_")


def normalise_label(value: Any, activities: Iterable[str]) -> str | None:
    lookup = {_label_key(a): a for a in activities}
    if not isinstance(value, str):
        return None
    return lookup.get(_label_key(value))


_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.S)
_OPEN_RE = re.compile(r"[\{\[]")


def _top_level_json(s: str) -> list[Any]:
    """Every top-level JSON value in the text, in order. Values nested inside one are not repeated."""
    decoder = json.JSONDecoder()
    found: list[Any] = []
    pos = 0
    while True:
        m = _OPEN_RE.search(s, pos)
        if m is None:
            break
        try:
            obj, end = decoder.raw_decode(s, m.start())
        except json.JSONDecodeError:
            pos = m.start() + 1
            continue
        found.append(obj)
        pos = end
    return found


def _dicts(values: Iterable[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for obj in values:
        if isinstance(obj, dict):
            out.append(obj)
        elif isinstance(obj, list):
            out.extend(x for x in obj if isinstance(x, dict))
    return out


def extract_json_object(text: str) -> dict[str, Any] | None:
    """The model's answer object in a reply.

    Every fenced block is searched first, then the whole reply. The last dict with a "label" key
    wins, because models often restate an example before the answer. If no dict has a label, the
    first dict found is returned (the earlier behaviour). A dict inside a top-level list counts.
    """
    if not isinstance(text, str):
        return None
    s = text.strip()
    blocks = [m.group(1).strip() for m in _FENCE_RE.finditer(s)]
    dicts: list[dict[str, Any]] = []
    for source in [*blocks, s]:
        dicts.extend(_dicts(_top_level_json(source)))
    if not dicts:
        return None
    labelled = [d for d in dicts if "label" in d]
    return labelled[-1] if labelled else dicts[0]


_ID_SPLIT_RE = re.compile(r"[\s,;]+")
_SPACED_ID_RE = re.compile(r"\b[Ee]\s+(\d+)")


def _split_id_text(text: str) -> list[str]:
    """Split one string of IDs on commas, semicolons and whitespace ("E3, e5; 7" -> 3 tokens)."""
    normalised = _SPACED_ID_RE.sub(r"E\1", text)
    return [tok for tok in _ID_SPLIT_RE.split(normalised) if tok]


def _normalise_id_token(token: str) -> str:
    bare = token.strip("()[]{}.:'\"")
    m = re.fullmatch(r"[Ee]?(\d+)", bare)
    return f"E{int(m.group(1))}" if m else bare


def coerce_event_ids(value: Any) -> list[str] | None:
    """Normalise cited IDs to ``E<n>`` strings. None means the field is missing or not a list.

    Strings are split on commas, semicolons and whitespace; "e3" and "3" become "E3". Tokens that
    are not IDs are kept as given, so they later count as invalid citations.
    """
    if value is None:
        return None
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        value = [value]
    if not isinstance(value, list):
        return None
    out: list[str] = []
    for item in value:
        if isinstance(item, bool) or item is None:
            continue
        if isinstance(item, int):
            tokens = [f"E{item}"]
        else:
            tokens = [_normalise_id_token(t) for t in _split_id_text(str(item))]
        for token in tokens:
            if token and token not in out:
                out.append(token)
    return out


def coerce_confidence(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    return min(1.0, max(0.0, v))


def coerce_action(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    key = re.sub(r"[\s\-]+", "_", value.strip().lower())
    return key if key in ALLOWED_ACTIONS else None


def parse_model_output(text: str, activities: Iterable[str]) -> ParsedOutput:
    """Validate one reply. Label and cited IDs are required; confidence and action may be None."""
    obj = extract_json_object(text)
    if obj is None:
        return ParsedOutput(None, [], "", None, None, False, "no JSON object found")
    acts = list(activities)
    label = normalise_label(obj.get("label"), acts)
    cited = coerce_event_ids(obj.get("cited_event_ids"))
    errors = []
    if label is None:
        errors.append("label not in activity set")
    if cited is None:
        errors.append("cited_event_ids missing or not a list")
    rationale = obj.get("rationale")
    return ParsedOutput(
        label=label,
        cited_event_ids=cited or [],
        rationale="" if rationale is None else str(rationale),
        confidence=coerce_confidence(obj.get("confidence")),
        proposed_action=coerce_action(obj.get("proposed_action")),
        parse_ok=not errors,
        error="; ".join(errors) or None,
    )


# ---------------------------------------------------------------- cache


class ResponseCache:
    """Append-only JSON-lines cache loaded into memory. Writes are serialised with a lock."""

    def __init__(self, path: str | Path | None) -> None:
        self.path = Path(path) if path is not None else None
        self._records: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        if self.path is not None and self.path.exists():
            with self.path.open(encoding="utf-8") as fh:
                for n, line in enumerate(fh, start=1):
                    if not line.strip():
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        log.warning("skipping unreadable cache line %d in %s", n, self.path)
                        continue
                    self._records[rec["key"]] = rec

    def __len__(self) -> int:
        return len(self._records)

    def get(self, key: str) -> dict[str, Any] | None:
        return self._records.get(key)

    def put(self, record: dict[str, Any]) -> None:
        with self._lock:
            self._records[record["key"]] = record
            if self.path is not None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                    fh.flush()


def default_cache_path(model_name: str) -> Path:
    return repo_path("results", "cache", f"{model_name}.jsonl")


# ---------------------------------------------------------------- runner


CORRECTION_NOTE = (
    "\n\nYour previous reply could not be used. Reply with one JSON object only, "
    "using exactly the keys listed above, and a label from the allowed set."
)


@dataclass
class CallResult:
    parsed: ParsedOutput
    raw_text: str
    attempts: int
    cached: bool
    model_version: str | None
    usage: list[dict[str, Any]]
    prompt_sha256: str
    key: str
    timestamp: str
    raw_texts: list[str]
    finish_reason: str | None = None  # of the final attempt


def _unusable_reason(text: str, finish_reason: str | None) -> str | None:
    """Why a reply cannot be used even if it parses. None when it is usable."""
    if finish_reason in TRUNCATED_FINISH_REASONS:
        return f"finishReason {finish_reason}: output truncated"
    if not str(text or "").strip():
        return "empty response text"
    return None


class LLMRunner:
    """Calls one provider with caching and parse-retry. Thread-safe."""

    def __init__(
        self,
        provider: Provider,
        activities: Iterable[str],
        *,
        decoding: dict[str, Any] | None = None,
        cache: ResponseCache | None = None,
        namespace: str = "main",
        model_name: str | None = None,
        max_parse_retries: int = MAX_PARSE_RETRIES,
        prompt_version: str = PROMPT_VERSION,
    ) -> None:
        self.provider = provider
        self.activities = list(activities)
        self.decoding = dict(decoding or DEFAULT_DECODING)
        self.cache = cache
        self.namespace = namespace
        self.model_name = model_name or provider.model_id
        self.max_parse_retries = max_parse_retries
        self.prompt_version = prompt_version

    def cache_key(self, prompt: str) -> str:
        payload = "|".join(
            [
                str(getattr(self.provider, "cache_id", self.provider.model_id)),
                json.dumps(self.decoding, sort_keys=True),
                self.namespace,
                self.prompt_version,
                prompt,
            ]
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def run(self, prompt: str) -> CallResult:
        key = self.cache_key(prompt)
        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        if self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                return CallResult(
                    parsed=ParsedOutput(**hit["parsed"]),
                    raw_text=hit["raw_text"],
                    attempts=int(hit["attempts"]),
                    cached=True,
                    model_version=hit.get("model_version"),
                    usage=hit.get("usage", []),
                    prompt_sha256=prompt_hash,
                    key=key,
                    timestamp=hit["timestamp"],
                    raw_texts=hit.get("raw_texts", [hit["raw_text"]]),
                    finish_reason=hit.get("finish_reason"),
                )

        raw_texts: list[str] = []
        usages: list[dict[str, Any]] = []
        version: str | None = None
        finish: str | None = None
        calls = 0
        unusable: str | None = None
        provider_error: str | None = None
        current = prompt
        parsed = ParsedOutput(None, [], "", None, None, False, "not called")
        for _ in range(self.max_parse_retries + 1):
            calls += 1
            try:
                resp = self.provider.generate(current, self.decoding)
            except ProviderError as exc:
                provider_error = str(exc)
                parsed = ParsedOutput(None, [], "", None, None, False, f"provider error: {exc}")
                break
            raw_texts.append(resp.text)
            usages.append(resp.usage)
            version = resp.model_version or version
            finish = resp.finish_reason
            unusable = _unusable_reason(resp.text, resp.finish_reason)
            parsed = parse_model_output(resp.text, self.activities)
            if unusable is not None:
                parsed = ParsedOutput(None, [], "", None, None, False, unusable)
            if parsed.parse_ok:
                break
            current = prompt + CORRECTION_NOTE

        # Unusable results are returned as failures but not cached, so a rerun retries them.
        cacheable = provider_error is None and unusable is None
        result = CallResult(
            parsed=parsed,
            raw_text=raw_texts[-1] if raw_texts else "",
            attempts=calls,
            cached=False,
            model_version=version,
            usage=usages,
            prompt_sha256=prompt_hash,
            key=key,
            timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            raw_texts=raw_texts,
            finish_reason=finish,
        )
        if self.cache is not None and cacheable:
            self.cache.put(
                {
                    "key": key,
                    "model_name": self.model_name,
                    "model_id": self.provider.model_id,
                    "model_version": version,
                    "namespace": self.namespace,
                    "prompt_version": self.prompt_version,
                    "decoding": self.decoding,
                    "timestamp": result.timestamp,
                    "prompt_sha256": prompt_hash,
                    "raw_text": result.raw_text,
                    "raw_texts": raw_texts,
                    "finish_reason": finish,
                    "parsed": parsed.to_dict(),
                    "attempts": result.attempts,
                    "usage": usages,
                }
            )
        return result
