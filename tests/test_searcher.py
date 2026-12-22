import httpx

from app.searcher import format_articles, make_search_node, used_sources, title_citations

ARTICLES = [
    {"title": "A", "url": "https://x/A", "text": "Text A."},
    {"title": "B", "url": "https://x/B", "text": "Text B."},
    {"title": "C", "url": "https://x/C", "text": "Text C."},
]


class FakeReply:
    def __init__(self, content):
        self.content = content


class FakeLLM:
    def __init__(self, content):
        self.content = content
        self.calls = 0

    def invoke(self, prompt):
        self.calls += 1
        return FakeReply(self.content)


def test_format_numbers_the_articles():
    text = format_articles(ARTICLES)
    assert text.startswith("[1] A")
    assert "[3] C" in text


def test_used_sources_keeps_only_cited_articles():
    sources = used_sources("Fact one [1]. Fact three [3].", ARTICLES)
    assert [s["title"] for s in sources] == ["A", "C"]


def test_used_sources_ignores_numbers_that_do_not_exist():
    assert used_sources("Made up [7].", ARTICLES) == []


def test_searcher_builds_a_note():
    node = make_search_node(lambda q: ARTICLES, FakeLLM("It is tall [2]."))
    note = node({"query": "q"})["notes"][0]
    assert note["summary"] == "It is tall [B]."
    assert note["sources"] == [{"title": "B", "url": "https://x/B"}]
    assert note["error"] is None


def test_searcher_handles_no_results_without_calling_the_llm():
    llm = FakeLLM("never used")
    node = make_search_node(lambda q: [], llm)
    note = node({"query": "q"})["notes"][0]
    assert note["error"] == "no results"
    assert llm.calls == 0

def test_title_citations_replaces_numbers_with_titles():
    assert title_citations("Tall [1]. Old [3]. Fake [9].", ARTICLES) == "Tall [A]. Old [C]. Fake ."

def test_searcher_handles_a_search_error():
    def broken(q):
        raise httpx.ConnectError("no network")

    note = make_search_node(broken, FakeLLM("x"))({"query": "q"})["notes"][0]
    assert note["error"] == "search failed: ConnectError"


def test_searcher_handles_not_found_answer():
    node = make_search_node(lambda q: ARTICLES, FakeLLM("NOT FOUND"))
    note = node({"query": "q"})["notes"][0]
    assert note["error"] == "not in the articles"
    assert note["summary"] == ""


def test_searcher_cuts_a_summary_that_is_too_long():
    node = make_search_node(lambda q: ARTICLES, FakeLLM("word " * 500 + "[1]"))
    assert len(node({"query": "q"})["notes"][0]["summary"]) == 500

def test_searcher_skips_everything_when_time_is_up():
    llm = FakeLLM("never used")
    calls = []

    def search(q):
        calls.append(q)
        return ARTICLES

    node = make_search_node(search, llm)
    note = node({"query": "q", "deadline": 1.0})["notes"][0]  # 1.0 is long in the past
    assert note["error"] == "time budget exceeded"
    assert calls == [] and llm.calls == 0


def test_searcher_works_normally_before_the_deadline():
    import time

    node = make_search_node(lambda q: ARTICLES, FakeLLM("Fact [1]."))
    note = node({"query": "q", "deadline": time.time() + 60})["notes"][0]
    assert note["error"] is None


def test_searcher_flags_an_empty_model_reply():
    node = make_search_node(lambda q: ARTICLES, FakeLLM("   "))
    note = node({"query": "q"})["notes"][0]
    assert note["error"] == "empty model reply"