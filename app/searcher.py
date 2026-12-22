import re

import httpx
from app.budget import is_expired

from app.budget import TIME_UP, is_expired


MAX_SUMMARY_CHARS = 500

SUMMARY_PROMPT = (
    "You are writing research notes.\n"
    "Search query: {query}\n\n"
    "Articles:\n{articles}\n\n"
    "Write notes of at most 100 words that answer the search query, using ONLY the articles above. "
    "Put the article number in square brackets after each fact, like [1] or [2]. "
    "Do not add facts from your own knowledge. "
    "If the articles do not contain the answer, reply with exactly: NOT FOUND"
)


def format_articles(articles: list[dict]) -> str:
    return "\n\n".join(
        f"[{i}] {a['title']}\n{a['text']}" for i, a in enumerate(articles, start=1)
    )


def used_sources(summary: str, articles: list[dict]) -> list[dict]:
    """Return only the articles the summary actually cited as [n]."""
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", summary)}
    return [
        {"title": a["title"], "url": a["url"]}
        for i, a in enumerate(articles, start=1)
        if i in cited
    ]


def title_citations(summary: str, articles: list[dict]) -> str:
    """Replace [1], [2] with [Title], so the numbers still make sense after notes are merged."""
    def swap(m):
        i = int(m.group(1))
        return f"[{articles[i - 1]['title']}]" if 1 <= i <= len(articles) else ""
    return re.sub(r"\[(\d+)\]", swap, summary)



def make_search_node(search, llm):
    """`search(query) -> list[dict]` and `llm.invoke(prompt).content` can be real or fake."""

    def searcher(state: dict):
        query = state["query"]
        note = {"query": query, "summary": "", "sources": [], "error": None}

        if is_expired(state.get("deadline")):
            note["error"] = TIME_UP
            return {"notes": [note]}

        try:

            articles = search(query)

        except (httpx.HTTPError, ValueError) as e:
            note["error"] = f"search failed: {type(e).__name__}"
            return {"notes": [note]}

        if not articles:
            note["error"] = "no results"
            return {"notes": [note]}

        prompt = SUMMARY_PROMPT.format(query=query, articles=format_articles(articles))

        summary = llm.invoke(prompt).content.strip()

        if not summary:  # e.g. the model used up its token cap while thinking
            note["error"] = "empty model reply"
            return {"notes": [note]}

        if summary.upper().startswith("NOT FOUND"):
            note["error"] = "not in the articles"
            return {"notes": [note]}

        note["sources"] = used_sources(summary, articles)

        note["summary"] = title_citations(summary, articles)[:MAX_SUMMARY_CHARS]
        
        return {"notes": [note]}

    return searcher


