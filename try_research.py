import time

from app.budget import SEARCH_MAX_TOKENS, WRITE_MAX_TOKENS
from app.graph import build_planner, make_llm
from app.research import build_research_graph, run_research
from app.wiki import search_wikipedia

graph = build_research_graph(
    build_planner(),
    search_wikipedia,
    make_llm("openai/gpt-oss-20b", max_tokens=SEARCH_MAX_TOKENS),
    make_llm("openai/gpt-oss-120b", max_tokens=WRITE_MAX_TOKENS),
)

question = "How tall is the Eiffel Tower, and who designed it?"
start = time.perf_counter()
out = run_research(graph, question)

print("queries:", out["queries"])
for n in out["notes"]:
    print("note:", n["query"], "|", n["error"], "|", n["summary"][:120])
print("\nANSWER:\n", out["answer"])
print(f"\n{time.perf_counter() - start:.1f}s")

 