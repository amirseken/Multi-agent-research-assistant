from app.graph import make_llm
from app.searcher import make_search_node
from app.wiki import search_wikipedia

node = make_search_node(search_wikipedia, make_llm("openai/gpt-oss-20b"))

for query in ["Eiffel Tower height", "Kazakhstan population"]:
    note = node({"query": query})["notes"][0]
    print(query)
    print("  summary:", note["summary"])
    print("  sources:", [s["title"] for s in note["sources"]])
    print("  error:", note["error"])