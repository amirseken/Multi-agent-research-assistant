import pytest

from app.budget import MAX_QUESTION_CHARS, RECURSION_LIMIT
from app.research import run_research


class FakeGraph:
    def __init__(self):
        self.calls = []

    def invoke(self, state, config):
        self.calls.append((state, config))
        return {"answer": "ok"}


def test_empty_question_is_rejected_before_the_graph_runs():
    graph = FakeGraph()
    with pytest.raises(ValueError):
        run_research(graph, "   ")
    assert graph.calls == []


def test_too_long_question_is_rejected():
    graph = FakeGraph()
    with pytest.raises(ValueError):
        run_research(graph, "x" * (MAX_QUESTION_CHARS + 1))
    assert graph.calls == []


def test_run_sets_deadline_and_recursion_limit():
    graph = FakeGraph()
    run_research(graph, "  How tall is it?  ", seconds=30)
    state, config = graph.calls[0]
    assert state["question"] == "How tall is it?"
    assert state["notes"] == []
    assert state["deadline"] > 0
    assert config == {"recursion_limit": RECURSION_LIMIT}


    def test_callbacks_are_passed_to_the_graph():
        graph = FakeGraph()
        marker = object()
        run_research(graph, "q", callbacks=[marker])
        assert graph.calls[0][1]["callbacks"] == [marker]