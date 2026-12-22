import httpx

from app.wiki import parse_results, search_wikipedia

SAMPLE = {
    "query": {
        "pages": [
            {"pageid": 2, "title": "Second", "index": 2, "extract": "Second text.",
             "fullurl": "https://en.wikipedia.org/wiki/Second"},
            {"pageid": 1, "title": "First", "index": 1, "extract": "First text.",
             "fullurl": "https://en.wikipedia.org/wiki/First"},
            {"pageid": 3, "title": "Empty", "index": 3, "extract": "",
             "fullurl": "https://en.wikipedia.org/wiki/Empty"},
        ]
    }
}


def test_parse_orders_by_rank_and_drops_empty():
    results = parse_results(SAMPLE)
    assert [r["title"] for r in results] == ["First", "Second"]


def test_parse_truncates_long_text():
    data = {"query": {"pages": [{"title": "T", "index": 1, "extract": "a" * 5000, "fullurl": "u"}]}}
    assert len(parse_results(data, max_chars=100)[0]["text"]) == 100


def test_parse_no_results():
    assert parse_results({"batchcomplete": True}) == []


def test_search_sends_query_and_parses():
    seen = {}

    def handler(request):
        seen["q"] = request.url.params["gsrsearch"]
        return httpx.Response(200, json=SAMPLE)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    results = search_wikipedia("eiffel tower height", client=client)
    assert seen["q"] == "eiffel tower height"
    assert results[0]["title"] == "First"


def test_empty_query_makes_no_request():
    def handler(request):
        raise AssertionError("no request should be sent")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert search_wikipedia("   ", client=client) == []

from app.wiki import build_user_agent


def test_user_agent_has_contact():
    ua = build_user_agent("me@example.com")
    assert "me@example.com" in ua
    assert ua.startswith("ResearchAgentDemo/")

def test_search_passes_max_chars_to_the_parser():
    def handler(request):
        return httpx.Response(200, json=SAMPLE)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    results = search_wikipedia("x", client=client, max_chars=4)
    assert [r["text"] for r in results] == ["Firs", "Seco"]