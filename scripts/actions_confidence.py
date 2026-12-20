"""Proposed actions and self-reported confidence on original eval outputs.

Writes results/tables/actions_confidence.md from results/runs/*__eval.jsonl.
"""
import collections
import glob
import json
from pathlib import Path

rows = []
for path in sorted(glob.glob("results/runs/*__eval.jsonl")):
    recs = [json.loads(line) for line in open(path, encoding="utf-8")]
    orig = [r for r in recs if r["code"] == "orig" and r["parse_ok"]]
    right = [r["confidence"] for r in orig if r["pred_label"] == r["label_true"] and r["confidence"] is not None]
    wrong = [r["confidence"] for r in orig if r["pred_label"] != r["label_true"] and r["confidence"] is not None]
    actions = collections.Counter(r["proposed_action"] or "missing" for r in orig)
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    cell = Path(path).name.replace("__eval.jsonl", "").replace("__", " / ")
    rows.append((cell, len(orig), dict(actions), mean(right), len(right), mean(wrong), len(wrong)))

out = ["# Proposed actions and self-reported confidence (eval, original outputs)", "",
       "| cell | windows | proposed_action counts | mean confidence, correct (n) | mean confidence, wrong (n) |",
       "|---|---|---|---|---|"]
for cell, n, actions, mr, nr, mw, nw in rows:
    acts = ", ".join(f"{k}: {v}" for k, v in sorted(actions.items()))
    out.append(f"| {cell} | {n} | {acts} | {mr:.2f} ({nr}) | {mw:.2f} ({nw}) |")
Path("results/tables/actions_confidence.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
