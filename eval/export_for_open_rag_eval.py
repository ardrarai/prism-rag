from __future__ import annotations
import argparse
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pipeline.orchestrator import run_pipeline
from utils.config_schema import PipelineConfig

CSV_COLUMNS = ["query_id", "query", "query_run", "passage_id", "passage", "generated_answer"]


def export_runs(
    pdf_path: str,
    queries_csv: str,
    out_csv: str,
    config: PipelineConfig | None = None,
    repeats: int = 1,
    allow_fallback: bool = False,
) -> pd.DataFrame:
    if config is None:
        config = PipelineConfig(
            chunk_size=600,
            chunk_overlap=150,
            embedding_model="all-MiniLM-L6-v2",
            retrieval_mode="hybrid",
            top_k=5,
            temperature=0.2,
            prompt_mode="cited",
            chunking_mode="fixed",
        )

    q_df = pd.read_csv(queries_csv)
    if "query_id" not in q_df.columns:
        q_df["query_id"] = [f"q{i+1}" for i in range(len(q_df))]

    rows: list[dict] = []
    for _, row in q_df.iterrows():
        qid = str(row["query_id"])
        qtext = str(row["query"])
        for run_idx in range(1, repeats + 1):
            res = run_pipeline(config, pdf_path, qtext, enable_db_logging=False)
            ans = res.get("output") or res.get("answer") or ""
            if not allow_fallback and "ollama" in ans.lower() and "not available" in ans.lower():
                raise SystemExit(
                    "Ollama was not available, so the answer is a fallback message, not a model answer. "
                    "Start Ollama (`ollama serve`) or pass --allow-fallback for dry runs."
                )
            passages = res.get("context_used") or res.get("retrieved_chunks") or [""]
            for p_idx, passage in enumerate(passages, start=1):
                rows.append({
                    "query_id": qid,
                    "query": qtext,
                    "query_run": run_idx,
                    "passage_id": f"{qid}_p{p_idx}",
                    "passage": passage,
                    "generated_answer": ans,
                })
            print(f"[{qid} run {run_idx}] done")

    out_df = pd.DataFrame(rows, columns=CSV_COLUMNS)
    os.makedirs(os.path.dirname(os.path.abspath(out_csv)), exist_ok=True)
    out_df.to_csv(out_csv, index=False)
    print(f"Wrote {len(out_df)} rows to {out_csv}")
    return out_df


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", default="sample.pdf")
    parser.add_argument("--queries", default="eval/queries.csv")
    parser.add_argument("--out", default="eval/results/answers.csv")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--allow-fallback", action="store_true")
    args = parser.parse_args(argv)
    export_runs(
        pdf_path=args.pdf,
        queries_csv=args.queries,
        out_csv=args.out,
        repeats=args.repeats,
        allow_fallback=args.allow_fallback,
    )


if __name__ == "__main__":
    main()
