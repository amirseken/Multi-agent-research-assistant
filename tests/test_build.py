from app.graph import Plan
from app.research import NO_ANSWER, build_research_graph, TIME_UP_NO_NOTES


class FakePlanner:
    def __init__(self, queries):
        self.queries = queries

    def invoke(self, prompt):
        return Plan(queries=self.queries)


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


def fake_search(query):
    if query == "nothing":
        return []
    return [{"title": query.title(), "url": f"https://x/{query}", "text": f"About {query}."}]


def run(queries, write_llm=None):
    write_llm = write_llm or FakeLLM("Final answer [Alpha] [Beta].")
    graph = build_research_graph(
        FakePlanner(queries), fake_search, FakeLLM("A fact [1]."), write_llm
    )
    return graph.invoke({"question": "q", "notes": []}), write_llm


def test_every_query_gets_a_note():
    out, _ = run(["alpha", "beta", "gamma"])
    assert sorted(n["query"] for n in out["notes"]) == ["alpha", "beta", "gamma"]


def test_answer_has_text_and_sources():
    out, _ = run(["alpha", "beta"])
    assert out["answer"].startswith("Final answer")
    assert "https://x/alpha" in out["answer"] and "https://x/beta" in out["answer"]


def test_failed_search_does_not_stop_the_others():
    out, _ = run(["alpha", "nothing"])
    errors = {n["query"]: n["error"] for n in out["notes"]}
    assert errors == {"alpha": None, "nothing": "no results"}
    assert "https://x/alpha" in out["answer"]


def test_all_searches_failing_gives_no_answer_and_no_writer_call():
    out, writer = run(["nothing"])
    assert out["answer"] == NO_ANSWER
    assert writer.calls == 0


def test_expired_deadline_stops_all_searches_and_skips_the_writer():
    writer = FakeLLM("never used")
    graph = build_research_graph(
        FakePlanner(["alpha", "beta"]), fake_search, FakeLLM("x [1]."), writer
    )
    out = graph.invoke({"question": "q", "notes": [], "deadline": 1.0})
    assert [n["error"] for n in out["notes"]] == ["time budget exceeded"] * 2
    assert out["answer"] == TIME_UP_NO_NOTES
    assert writer.calls == 0


def test_a_future_deadline_lets_the_run_finish():
    import time

    graph = build_research_graph(
        FakePlanner(["alpha"]), fake_search, FakeLLM("x [1]."), FakeLLM("Done [Alpha].")
    )
    out = graph.invoke({"question": "q", "notes": [], "deadline": time.time() + 60})
    assert out["answer"].startswith("Done")