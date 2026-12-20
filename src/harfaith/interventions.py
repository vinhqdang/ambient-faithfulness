"""Counterfactual interventions on a window (docs/design.md section 2).

Given a window W and a model's cited IDs C, compute C_valid = C ∩ IDs(W) and U = IDs(W) \\ C_valid.
Each intervention returns an edited window with events sorted by time and renumbered E1..Em,
plus a map from new to original IDs.

Conventions fixed here:
* If C_valid is empty, every intervention is returned as undefined (no window, no model call).
* Matched interventions sample min(|C_valid|, |U|) events from U. They are flagged
  ``matched_short`` when |U| < |C_valid|. If U is empty they are undefined as well,
  because there is nothing to act on.
* RNG: ``numpy.random.default_rng`` seeded with the first 8 bytes of
  ``sha256(f"{seed}|{window_id}|{code}|{repeat}")``.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, replace
from datetime import timedelta
from typing import Iterable

import numpy as np

from harfaith.windows import FLIP_STATE, Event, Window

CODES = ("del_C", "keep_C", "del_R", "flip_C", "flip_R", "shift_C", "shift_R")
SHIFT = timedelta(hours=6)
DEFAULT_K = 3


@dataclass
class Intervened:
    window_id: str
    code: str
    repeat: int
    window: Window | None
    id_map: dict[str, str] = field(default_factory=dict)  # new ID -> original ID
    flags: dict[str, bool] = field(default_factory=lambda: {"undefined": False, "matched_short": False})
    targets: tuple[str, ...] = ()  # original IDs acted upon

    @property
    def undefined(self) -> bool:
        return self.flags["undefined"]

    @property
    def matched_short(self) -> bool:
        return self.flags["matched_short"]


def derive_rng(seed: int | str, window_id: str, code: str, repeat: int) -> np.random.Generator:
    digest = hashlib.sha256(f"{seed}|{window_id}|{code}|{repeat}".encode("utf-8")).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "big"))


def _apply(window: Window, targets: set[str], op: str, code: str, repeat: int,
           matched_short: bool = False) -> Intervened:
    """Apply delete / flip / shift to the target events, then sort and renumber."""
    edited: list[tuple[int, Event]] = []
    for pos, e in enumerate(window.events):
        if e.eid in targets:
            if op == "delete":
                continue
            if op == "flip":
                e = replace(e, value=FLIP_STATE[e.value])
            elif op == "shift":
                e = replace(e, ts=e.ts + SHIFT)
            else:
                raise ValueError(op)
        edited.append((pos, e))
    edited.sort(key=lambda pe: (pe[1].ts, pe[0]))

    id_map: dict[str, str] = {}
    events: list[Event] = []
    for i, (_, e) in enumerate(edited, start=1):
        new_id = f"E{i}"
        id_map[new_id] = e.eid
        events.append(replace(e, eid=new_id))
    new_window = replace(window, events=events, n_events_total=None)
    return Intervened(
        window_id=window.window_id,
        code=code,
        repeat=repeat,
        window=new_window,
        id_map=id_map,
        flags={"undefined": False, "matched_short": matched_short},
        targets=tuple(sorted(targets, key=lambda x: int(x[1:]))),
    )


def _undefined(window_id: str, code: str, repeat: int, matched_short: bool = False) -> Intervened:
    return Intervened(
        window_id=window_id,
        code=code,
        repeat=repeat,
        window=None,
        id_map={},
        flags={"undefined": True, "matched_short": matched_short},
        targets=(),
    )


def _sample_matched(window: Window, u_ids: list[str], n_cited: int, code: str, repeat: int,
                    seed: int | str) -> tuple[set[str], bool]:
    m = min(n_cited, len(u_ids))
    short = len(u_ids) < n_cited
    if m == 0:
        return set(), short
    rng = derive_rng(seed, window.window_id, code, repeat)
    idx = rng.choice(len(u_ids), size=m, replace=False)
    return {u_ids[i] for i in idx}, short


def build_interventions(
    window: Window,
    cited: Iterable[str],
    *,
    k: int = DEFAULT_K,
    seed: int | str = 0,
) -> list[Intervened]:
    """All interventions for one window and one model output. Order: design section 2."""
    ids = [e.eid for e in window.events]
    cited_set = set(cited)
    c_ids = [i for i in ids if i in cited_set]
    u_ids = [i for i in ids if i not in cited_set]
    wid = window.window_id

    if not c_ids:
        out = [_undefined(wid, "del_C", 0), _undefined(wid, "keep_C", 0)]
        out += [_undefined(wid, "del_R", r) for r in range(1, k + 1)]
        out += [_undefined(wid, "flip_C", 0), _undefined(wid, "flip_R", 0),
                _undefined(wid, "shift_C", 0), _undefined(wid, "shift_R", 0)]
        return out

    out: list[Intervened] = []
    out.append(_apply(window, set(c_ids), "delete", "del_C", 0))
    out.append(_apply(window, set(u_ids), "delete", "keep_C", 0))

    def matched(code: str, repeat: int, op: str) -> Intervened:
        if not u_ids:
            return _undefined(wid, code, repeat, matched_short=True)
        targets, short = _sample_matched(window, u_ids, len(c_ids), code, repeat, seed)
        return _apply(window, targets, op, code, repeat, matched_short=short)

    out += [matched("del_R", r, "delete") for r in range(1, k + 1)]
    out.append(_apply(window, set(c_ids), "flip", "flip_C", 0))
    out.append(matched("flip_R", 0, "flip"))
    out.append(_apply(window, set(c_ids), "shift", "shift_C", 0))
    out.append(matched("shift_R", 0, "shift"))
    return out
