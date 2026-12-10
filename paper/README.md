# Reproducing the paper

*Agentic Knowledge Graph RAG: Evidence-Aware Retrieval-Augmented Generation with
Cloud-Assisted Knowledge Expansion and Local Answer Synthesis* (Karthikeyan,
Madhunala, Prasanna Kumar).

Every number, table and figure in the paper is recomputed from files in this
repository by the scripts below. None of them needs a GPU, a model or an API key.
Run from the repository root after `python -m pip install -e ".[dev]" matplotlib`.

```bash
python paper/scripts/benchmark_a_stats.py --figs paper/figs
python paper/scripts/analyse_benchmark_a.py eval/results/accuracy/three_model_50/results.json
python paper/scripts/score_benchmark_b.py eval/results/accuracy/four_model_100/results.json eval/results/accuracy/four_model_100/test_100.jsonl
python paper/scripts/audit_expansion.py src/rag_pipeline/agent.py data/rag/fact_provenance.jsonl paper/outputs/expansion_audit_sample_50.csv
python paper/scripts/make_figures.py paper/figs eval/results/accuracy/three_model_50/results.json
python paper/scripts/make_flow_figure.py paper/figs
```

The saved output of each script is in `paper/outputs/`, and the figures in `paper/figs/`.

## Where each result comes from

| Paper item | Data | Script (output) |
|---|---|---|
| Table 2, Benchmark A questions | `eval/results/accuracy/three_model_50/results.json` (`category`, `question`, `expected`) | – |
| Table 3, Table 4, Fig. 2, McNemar and Wilson CIs (Sec. 5.1–5.2) | `three_model_50/results.json` | `benchmark_a_stats.py` (`benchmark_a_stats.txt`, `figs/fig_accuracy.png`) |
| Table 5, Fig. 3, citation omissions (Sec. 5.3) | `three_model_50/results.json` | `benchmark_a_stats.py`, `analyse_benchmark_a.py` (`figs/fig_grounding.png`) |
| Table 6, Fig. 4, adapter results (Sec. 5.4) | `eval/results/accuracy/four_model_100/results.json`, `test_100.jsonl` | `score_benchmark_b.py` (`score_benchmark_b.txt`) |
| Table 7 (component analysis) | rows of Tables 3, 6 and Sec. 5.6–5.7 | as for those rows |
| Sec. 5.6 confidence gate, Fig. 5 (AUROC 0.43, 48/50 local) | `three_model_50/results.json` (`retrieval_confidence`) | `analyse_benchmark_a.py` (`analyse_benchmark_a.txt`), `make_figures.py` |
| Sec. 5.7 expansion audit, Fig. 6 (228 facts, 210 traceable, 89/29/75/35) | `data/rag/fact_provenance.jsonl` | `audit_expansion.py` (`audit_expansion.txt`) |
| Table 8, latency (Sec. 5.8) | `three_model_50/results.json` (`*_ms`), `four_model_100/results.json` (`mean_generation_ms`) | `benchmark_a_stats.py` |
| Sec. 6.1, Fig. 7 public-question errors | `three_model_50/results.json` | `analyse_benchmark_a.py` (per-question list) |
| Sec. 3.2 snapshot (1,171 triples, 33 domains, 760 provenance records, 228 web-grounded) | `data/rag/rag_knowledge.txt`, `data/rag/fact_provenance.jsonl` | `audit_expansion.py` |
| Fig. 1 architecture | – | `make_flow_figure.py` |
| Sec. 5.5 retrieval-channel ablation (released, not yet run) | – | `eval/run_retrieval_ablation.py` |

`make_figures.py` draws Figs. 4–7 from the counts printed by the scoring scripts.

## Re-running the experiments themselves

These need the local Qwen 3B model (`LOCAL_MODEL_PATH`), a CUDA GPU for 4-bit NF4,
and a `GROQ_API_KEY` for the cloud baseline (see `.env.example`).

- Benchmark A: `python -m eval.run_50_question_three_model_eval`
- Benchmark B: `python -m eval.run_100_question_four_model_eval --test eval/results/accuracy/four_model_100/test_100.jsonl`
  (the 3B + evidence and adapter answers are read from `finetune/results/grounded_v2_100_comparison.json`)
- Citation adapter: `python -m finetune.build_public_dataset`, then the training command in `finetune/README.md`.

`eval/results/accuracy/four_model_100/MANIFEST.json` lists SHA-256 checksums of the released Benchmark B files.

## Known gaps

- Benchmark A ran on an earlier 1,017-triple snapshot. The graph has grown since,
  so 196 of the 875 retrieved fact entries are not in the released snapshot; the
  per-question `evidence` field records exactly what the model received.
- The facts behind the eight KG-private questions are not in the released snapshot.
- Other folders under `eval/results/` (ablation, cost_latency, extraction, code_eval,
  quantization) and `eval/codex-accuracy/` are from earlier project iterations and are
  not used in the paper.
