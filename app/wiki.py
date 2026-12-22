import httpx
import os

API = "https://en.wikipedia.org/w/api.php"


MAX_CHARS = 3000

def build_user_agent(contact: str) -> str:
    return f"ResearchAgentDemo/0.1 ({contact}) httpx"

def parse_results(data: dict, max_chars: int = MAX_CHARS) -> list[dict]:
    """Turn Wikipedia's JSON into a clean list of {title, url, text}."""
    pages = data.get("query", {}).get("pages", [])
    pages = sorted(pages, key=lambda p: p.get("index", 0))  # best match first
    results = []
    for p in pages:
        text = (p.get("extract") or "").strip()
        if not text:
            continue
        results.append(
            {
                "title": p.get("title", ""),
                "url": p.get("fullurl", ""),
                "text": text[:max_chars],
            }
        )
    return results


def search_wikipedia(
    query: str, limit: int = 3, client: httpx.Client | None = None, max_chars: int = MAX_CHARS
) -> list[dict]:
    """Search Wikipedia and return up to `limit` articles (intro text only)."""
    if not query.strip():
        return []
    params = {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": limit,
        "prop": "extracts|info",
        "exintro": 1,
        "explaintext": 1,
        "exlimit": "max",
        "inprop": "url",
    }
    own_client = client is None

    if own_client:

        contact = os.environ.get("WIKI_CONTACT")
        if not contact:
            
            raise RuntimeError(
                "Set WIKI_CONTACT to your email or GitHub URL "
                "(Wikimedia requires contact information in the User-Agent)."
            )
        client = httpx.Client(timeout=10, headers={"User-Agent": build_user_agent(contact)})
    try:
        response = client.get(API, params=params)
        response.raise_for_status()
        return parse_results(response.json(),max_chars )
    finally:
        if own_client:
            client.close()