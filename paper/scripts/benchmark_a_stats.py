"""Benchmark A (50 questions): Tables 3, 4, 5 and 8, McNemar tests, Wilson CIs,
and Figs. 2 and 3 of the paper, recomputed from the released answers.

Run from the repository root:

    python paper/scripts/benchmark_a_stats.py [--figs paper/figs]

Input: eval/results/accuracy/three_model_50/results.json
"""
from __future__ import annotations

import argparse
import json
import math
from math import comb
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
R50 = ROOT / "eval/results/accuracy/three_model_50/results.json"
CATS = ("public", "kg-private", "kg-fact")
CFG = {"raw_3b": "Raw 3B (no RAG)", "kg_3b": "3B + KG", "cloud_120b": "Cloud 120B"}


def T(v) -> bool:
    return str(v) == "True"


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def mcnemar(rows, a: str, b: str) -> tuple[int, int, float]:
    b01 = sum(T(r[a]) and not T(r[b]) for r in rows)
    b10 = sum(T(r[b]) and not T(r[a]) for r in rows)
    n, k = b01 + b10, min(b01, b10)
    p = min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n) if n else 1.0
    return b01, b10, p


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--figs", type=Path, default=None, help="write Fig. 2/3 PNGs to this folder")
    args = ap.parse_args()
    rows = json.loads(R50.read_text(encoding="utf-8"))["answers"]
    n = len(rows)

    print("== Table 3: accuracy (Wilson 95% CI) ==")
    for key, label in CFG.items():
        k = sum(T(r[f"{key}_correct"]) for r in rows)
        lo, hi = wilson(k, n)
        print(f"{label:18s} {k}/{n} ({100*k/n:.0f}%)  CI {lo:.1f}-{hi:.1f}")

    print("\n== Table 4: correct by question type ==")
    for key, label in CFG.items():
        parts = []
        for c in CATS:
            sub = [r for r in rows if r["category"] == c]
            parts.append(f"{c} {sum(T(r[f'{key}_correct']) for r in sub)}/{len(sub)}")
        kg = [r for r in rows if r["category"] != "public"]
        parts.append(f"KG {sum(T(r[f'{key}_correct']) for r in kg)}/{len(kg)}")
        print(f"{label:18s} " + ", ".join(parts))

    print("\n== Table 5: retrieval, citation, strict grounding (3B + KG) ==")
    for c in (*CATS, "all"):
        sub = rows if c == "all" else [r for r in rows if r["category"] == c]
        rec = sum(T(r["retrieval_contains_expected"]) for r in sub)
        cit = sum(T(r["kg_citations_valid"]) for r in sub)
        grd = sum(T(r["kg_strict_grounded_correct"]) for r in sub)
        print(f"{c:11s} recall@20 {rec}/{len(sub)}  valid cit {cit}/{len(sub)}  strict {grd}/{len(sub)}")

    print("\n== McNemar (exact, two-sided): only-A / only-B / p ==")
    pairs = [("kg_3b", "raw_3b"), ("kg_3b", "cloud_120b"), ("cloud_120b", "raw_3b")]
    for a, b in pairs:
        x, y, p = mcnemar(rows, f"{a}_correct", f"{b}_correct")
        print(f"{a} vs {b}: {x} / {y} / p={p:.3f}")
    for subset, sel in (("KG (20)", lambda r: r["category"] != "public"), ("public (30)", lambda r: r["category"] == "public")):
        x, y, p = mcnemar([r for r in rows if sel(r)], "kg_3b_correct", "raw_3b_correct")
        print(f"kg_3b vs raw_3b on {subset}: {x} / {y} / p={p:.4f}")

    print("\n== Table 8: latency (s), P95 = numpy linear percentile ==")
    for key, label in CFG.items():
        v = np.array([float(r[f"{key}_ms"]) / 1000 for r in rows])
        print(f"{label:18s} mean {v.mean():.2f}  median {np.median(v):.2f}  P95 {np.percentile(v, 95):.2f}")

    if args.figs:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        args.figs.mkdir(parents=True, exist_ok=True)
        groups = [*CATS, "KG (20)"]
        x = np.arange(len(groups))
        fig, ax = plt.subplots(figsize=(5.5, 2.6))
        for i, (key, label) in enumerate(CFG.items()):
            vals = []
            for g in groups:
                sub = [r for r in rows if (r["category"] != "public" if g == "KG (20)" else r["category"] == g)]
                vals.append(100 * sum(T(r[f"{key}_correct"]) for r in sub) / len(sub))
            ax.bar(x + (i - 1) * 0.27, vals, 0.27, label=label)
        ax.set_xticks(x, ["Public (30)", "KG-private (8)", "KG-fact (12)", "KG (20)"])
        ax.set_ylabel("Accuracy (%)"); ax.set_ylim(0, 105); ax.legend(fontsize=7, frameon=False)
        fig.tight_layout(); fig.savefig(args.figs / "fig_accuracy.png", dpi=300); plt.close(fig)

        fig, ax = plt.subplots(figsize=(5.5, 2.6))
        metrics = [("retrieval_contains_expected", "Recall@20"), ("kg_citations_valid", "Valid citation"),
                   ("kg_strict_grounded_correct", "Strict grounded")]
        for i, c in enumerate((*CATS, "all")):
            sub = rows if c == "all" else [r for r in rows if r["category"] == c]
            vals = [100 * sum(T(r[m]) for r in sub) / len(sub) for m, _ in metrics]
            ax.bar(np.arange(3) + (i - 1.5) * 0.2, vals, 0.2, label=c)
        ax.set_xticks(np.arange(3), [lab for _, lab in metrics]); ax.set_ylabel("% of questions")
        ax.set_ylim(0, 105); ax.legend(fontsize=7, frameon=False)
        fig.tight_layout(); fig.savefig(args.figs / "fig_grounding.png", dpi=300); plt.close(fig)
        print(f"\nwrote {args.figs}/fig_accuracy.png and fig_grounding.png")


if __name__ == "__main__":
    main()
