"""Retrieval-channel ablation for Benchmark A (Sec. 5.5; not yet run).

Run from the repository root:

    python -m eval.run_retrieval_ablation                 # heuristic entities
    python -m eval.run_retrieval_ablation --cloud-entities  # entities from gpt-oss-120b (needs GROQ key)

Use the same KG snapshot as the 50-question run (1,017 triples) and make sure
sentence-transformers can load all-MiniLM-L6-v2; otherwise the semantic channel
silently switches off and the semantic rows are meaningless (the script aborts).

Retrieval only: no local model or GPU is needed. Output:
eval/results/ablation/retrieval_ablation.{json,md}
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from eval.run_50_question_three_model_eval import load_cases, matches
from src.rag_pipeline.retrieval import HybridRetriever
from src.rag_pipeline.settings import Settings
from src.rag_pipeline.stores.file import FileKnowledgeStore

STOP = {"Who", "What", "Which", "Name", "Is", "Where", "Whom", "How", "When"}


def heuristic_entities(question: str) -> list[str]:
    spans = re.findall(r"[A-Z][A-Za-z0-9+#']*(?:\s+[A-Z][A-Za-z0-9+#']*)*", question)
    return [span.replace(" ", "") for span in spans if span.split()[0] not in STOP]


class ChannelStore:
    """Wraps the real store and switches individual channels off."""

    def __init__(self, store, lexical: bool, graph: bool):
        self.store, self.lexical, self.graph = store, lexical, graph

    def lexical_search(self, query, limit=20):
        return self.store.lexical_search(query, limit) if self.lexical else []

    def graph_expand(self, entities, limit=20):
        return self.store.graph_expand(entities, limit) if self.graph else []


VARIANTS = {
    # name: (lexical, graph, semantic, pass_entities)
    "lexical only": (True, False, False, False),
    "graph only": (False, True, False, True),
    "lexical + semantic (Benchmark A config)": (True, False, True, False),
    "lexical + graph": (True, True, False, True),
    "graph + semantic": (False, True, True, True),
    "full: lexical + graph + semantic": (True, True, True, True),
}


def auroc(pos: list[float], neg: list[float]) -> float | None:
    if not pos or not neg:
        return None
    total = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return round(total / (len(pos) * len(neg)), 3)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--cloud-entities", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env")
    settings = Settings(enable_embeddings=True)
    store = FileKnowledgeStore(settings.rag_kb_path, settings.provenance_path)
    cases = load_cases(root)

    if args.cloud_entities:
        from groq import Groq
        from src.rag_pipeline.agent import extract_topics_from_question
        client = Groq()
        entities = {c["id"]: extract_topics_from_question(c["question"], client, settings.kg_model) for c in cases}
    else:
        entities = {c["id"]: heuristic_entities(c["question"]) for c in cases}

    report, results = [], {}
    for name, (lexical, graph, semantic, pass_entities) in VARIANTS.items():
        retriever = HybridRetriever(ChannelStore(store, lexical, graph), settings.embedding_model, semantic)
        if semantic and retriever.reranker._load() is None:
            raise SystemExit("Embedding model failed to load; semantic variants would be invalid.")
        rows = []
        for case in cases:
            res = retriever.retrieve(
                case["question"], entities=entities[case["id"]] if pass_entities else (),
                top_k=args.top_k, threshold=settings.confidence_threshold,
            )
            evidence = " ".join(hit.fact.text for hit in res.hits)
            rows.append({
                "id": case["id"], "category": case["category"],
                "hit": matches(evidence, case["expected"]),
                "confidence": res.confidence, "route": res.route, "latency_ms": res.latency_ms,
            })
        by_cat = Counter(r["category"] for r in rows if r["hit"])
        hits = [r["confidence"] for r in rows if r["hit"]]
        misses = [r["confidence"] for r in rows if not r["hit"]]
        summary = {
            "recall_all": sum(r["hit"] for r in rows),
            "recall_public": by_cat["public"], "recall_private": by_cat["kg-private"], "recall_fact": by_cat["kg-fact"],
            "routed_local": sum(r["route"] == "local" for r in rows),
            "misses_routed_local": sum(r["route"] == "local" and not r["hit"] for r in rows),
            "confidence_auroc": auroc(hits, misses),
            "mean_retrieval_ms": round(sum(r["latency_ms"] for r in rows) / len(rows), 2),
        }
        results[name] = {"summary": summary, "rows": rows}
        report.append(
            f"| {name} | {summary['recall_all']}/50 | {summary['recall_public']}/30 | {summary['recall_private']}/8 | "
            f"{summary['recall_fact']}/12 | {summary['routed_local']} | {summary['misses_routed_local']} | "
            f"{summary['confidence_auroc']} | {summary['mean_retrieval_ms']} |"
        )
        print(name, summary, flush=True)

    out = root / "eval" / "results" / "ablation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "retrieval_ablation.json").write_text(json.dumps({"entities": entities, "results": results}, indent=2), encoding="utf-8")
    header = [
        f"# Retrieval-channel ablation (top-{args.top_k}, entities: {'cloud' if args.cloud_entities else 'heuristic'})", "",
        f"KG facts: {store.count()}", "",
        "| Variant | Recall@k | Public | Private | KG-fact | Routed local | Misses routed local | Conf. AUROC | Mean ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    (out / "retrieval_ablation.md").write_text("\n".join(header + report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
