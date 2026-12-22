"""Run the 10 evaluation questions through the real agent.

From the project root:   python -m evaluation.run
Uses about 50 model calls and takes roughly 5 minutes.
"""
import json
import statistics
import time
from collections import defaultdict

from langchain_core.callbacks import BaseCallbackHandler

from evaluation.cases import CASES
from evaluation.score import score_case

# USD per 1M tokens (input, output). From a news summary of Groq's December 2026
# price change: check them in the Groq console and edit if they differ.
PRICES = {
    "openai/gpt-oss-20b": (0.17, 0.36),
    "openai/gpt-oss-120b": (0.33, 0.71),
}
PAUSE = 25  # seconds between questions, to stay under the free per-minute token limit


class Usage(BaseCallbackHandler):
    """Counts model calls and tokens, per model."""

    def __init__(self):
        self.calls = 0
        self.by_model = defaultdict(lambda: [0, 0])  # model -> [tokens in, tokens out]

    def on_llm_end(self, response, **kwargs):
        for generations in response.generations:
            for g in generations:
                message = getattr(g, "message", None)
                usage = getattr(message, "usage_metadata", None)
                if not usage:
                    continue
                meta = getattr(message, "response_metadata", None) or {}
                model = meta.get("model_name", "unknown")
                self.calls += 1
                self.by_model[model][0] += usage.get("input_tokens", 0)
                self.by_model[model][1] += usage.get("output_tokens", 0)


def cost_usd(by_model) -> float:
    total = 0.0
    for model, (tokens_in, tokens_out) in by_model.items():
        price_in, price_out = PRICES.get(model, PRICES["openai/gpt-oss-120b"])  # unknown: assume the dearer one
        total += tokens_in / 1e6 * price_in + tokens_out / 1e6 * price_out
    return total


def evaluate(graph, cases, pause=0):
    from app.research import run_research

    rows = []
    for i, case in enumerate(cases):
        usage = Usage()
        start = time.perf_counter()
        row = {"id": case["id"], "kind": case["kind"], "question": case["question"]}
        try:
            out = run_research(graph, case["question"], callbacks=[usage])
            row["answer"] = out["answer"]
            row["queries"] = out.get("queries", [])
            row["note_errors"] = [n["error"] for n in out.get("notes", []) if n["error"]]
            row["score"] = score_case(case, out["answer"])
            row["crashed"] = None
        except Exception as e:  # one bad question must not throw away a 5-minute run
            row["answer"] = ""
            row["queries"] = []
            row["note_errors"] = []
            row["score"] = {"facts": False, "sources": False, "citations": False,
                            "auto_pass": False if case["kind"] == "answerable" else None}
            row["crashed"] = f"{type(e).__name__}: {e}"
        row["seconds"] = round(time.perf_counter() - start, 1)
        row["calls"] = usage.calls
        row["tokens_in"] = sum(v[0] for v in usage.by_model.values())
        row["tokens_out"] = sum(v[1] for v in usage.by_model.values())
        row["cost_usd"] = round(cost_usd(usage.by_model), 6)
        rows.append(row)

        print(f"{row['id']:>2} {row['kind']:12} {row['seconds']:>5}s  calls={row['calls']}  "
              f"pass={row['score']['auto_pass']}  {row['crashed'] or ''}")
              
        if pause and i < len(cases) - 1:
            time.sleep(pause)
    return rows


def summarize(rows) -> dict:
    answerable = [r for r in rows if r["kind"] == "answerable"]
    return {
        "answerable_passed": sum(1 for r in answerable if r["score"]["auto_pass"] is True),
        "answerable_total": len(answerable),
        "crashed": sum(1 for r in rows if r["crashed"]),
        "median_seconds": statistics.median(r["seconds"] for r in rows),
        "max_seconds": max(r["seconds"] for r in rows),
        "median_calls": statistics.median(r["calls"] for r in rows),
        "median_tokens": statistics.median(r["tokens_in"] + r["tokens_out"] for r in rows),
        "median_cost_usd": statistics.median(r["cost_usd"] for r in rows),
        "failed_ids": [r["id"] for r in answerable if r["score"]["auto_pass"] is not True],
    }


def main():
    from app.budget import SEARCH_MAX_TOKENS, WRITE_MAX_TOKENS
    from app.graph import build_planner, make_llm
    from app.research import build_research_graph
    from app.wiki import search_wikipedia

    graph = build_research_graph(
        build_planner(),
        search_wikipedia,
        make_llm("openai/gpt-oss-20b", max_tokens=SEARCH_MAX_TOKENS),
        make_llm("openai/gpt-oss-120b", max_tokens=WRITE_MAX_TOKENS),
    )
    rows = evaluate(graph, CASES, pause=PAUSE)
    summary = summarize(rows)
    with open("evaluation/results.json", "w") as f:
        json.dump({"summary": summary, "rows": rows}, f, indent=2)

    print("\n--- summary ---")
    for key, value in summary.items():
        print(f"{key}: {value}")
    print("\n--- answers to read by hand ---")
    for r in rows:
        if r["kind"] == "unanswerable" or r["score"]["auto_pass"] is not True:
            print(f"\n[{r['id']}] {r['question']}\n{r['answer'] or r['crashed']}")


if __name__ == "__main__":
    main()