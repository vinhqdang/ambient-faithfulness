"""Command-line interface: ``python -m harfaith <subcommand>``."""

from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter

from harfaith.interventions import DEFAULT_K


def _cmd_build_windows(args: argparse.Namespace) -> int:
    from harfaith.windows import build_dataset, write_outputs

    ds = build_dataset()
    paths = write_outputs(ds)
    print("Scan and window statistics:")
    for key in sorted(ds.stats):
        print(f"  {key}: {ds.stats[key]}")
    print(f"Distinct days: {len(ds.days)}; training days: {len(ds.train_days)} "
          f"(first {min(ds.train_days)} to {max(ds.train_days)})")
    print(f"Train windows (all training days): {len(ds.train)}")
    for name, group in (("dev", ds.dev), ("eval", ds.eval)):
        counts = Counter(w.label for w in group)
        print(f"{name} windows: {len(group)}")
        for label in sorted(counts):
            print(f"  {label}: {counts[label]}")
    for key, path in paths.items():
        print(f"wrote {key}: {path}")
    return 0


def _cmd_sanity(args: argparse.Namespace) -> int:
    from harfaith.sanity_checks import run_all

    result = run_all(k=args.k, planted_n=args.planted_per_class)
    print(result["markdown"])
    print(f"wrote {result['path']}")
    if not result["planted"]["passed"]:
        print("Planted-evidence criterion FAILED", file=sys.stderr)
        return 1
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    from harfaith.pipeline import run_cell

    path = run_cell(args.model, args.condition, args.split, limit=args.limit, workers=args.workers,
                    k=args.k)
    print(f"wrote {path}")
    return 0


def _cmd_repeat(args: argparse.Namespace) -> int:
    from harfaith.pipeline import REPEAT_NAMESPACE, run_cell

    path = run_cell(args.model, args.condition, "eval", limit=args.n, workers=args.workers,
                    namespace=REPEAT_NAMESPACE, interventions=False)
    print(f"wrote {path}")
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    from harfaith.analysis import run_analysis

    info = run_analysis()
    print(f"analysed {info['cells']} cells ({info['eval_cells']} eval); tables in {info['tables']}; "
          f"figures in {info['figures']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="harfaith", description="Counterfactual faithfulness pilot (CASAS Aruba)")
    p.add_argument("-v", "--verbose", action="store_true", help="log progress")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("build-windows", help="parse the raw Aruba log and write data/processed").set_defaults(
        func=_cmd_build_windows)

    s = sub.add_parser("sanity", help="planted-evidence and known-dependence checks")
    s.add_argument("--k", type=int, default=DEFAULT_K)
    s.add_argument("--planted-per-class", type=int, default=40)
    s.set_defaults(func=_cmd_sanity)

    r = sub.add_parser("run", help="run one model x condition x split cell (calls the model API)")
    r.add_argument("--model", required=True, help="name from configs/models.yaml")
    r.add_argument("--condition", required=True, choices=["plain", "context"])
    r.add_argument("--split", required=True, choices=["dev", "eval"])
    r.add_argument("--limit", type=int, default=None,
                   help="seeded class-balanced subset of N windows (round-robin over classes)")
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--k", type=int, default=DEFAULT_K)
    r.set_defaults(func=_cmd_run)

    rp = sub.add_parser("repeat", help="repeat original calls on a seeded class-balanced subset of N eval windows")
    rp.add_argument("--model", required=True)
    rp.add_argument("--condition", required=True, choices=["plain", "context"])
    rp.add_argument("--n", type=int, required=True)
    rp.add_argument("--workers", type=int, default=1)
    rp.set_defaults(func=_cmd_repeat)

    sub.add_parser("analyze", help="tables, comparisons, figures and failure examples").set_defaults(
        func=_cmd_analyze)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
