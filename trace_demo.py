from langfuse import get_client
from langfuse.langchain import CallbackHandler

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

handler = CallbackHandler()

for question in [
    "Which has a bigger population, Kazakhstan or Canada?",   # a normal run
    "What is the weather in Almaty today?",                         # a refusal
]:
    out = run_research(graph, question, callbacks=[handler])
    print(question, "->", out["answer"][:100].replace("\n", " "))

get_client().flush()   # send the traces before the script ends