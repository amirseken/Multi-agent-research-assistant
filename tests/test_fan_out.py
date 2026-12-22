from langgraph.types import Send

from app.research import fan_out


def test_one_send_per_query():
    state = {"queries": ["Eiffel Tower height", "Eiffel Tower designer"]}
    assert len(fan_out(state)) == 2


def test_each_send_targets_the_search_node_with_its_own_query():
    sends = fan_out({"queries": ["a", "b"]})
    assert sends == [
        Send("search", {"query": "a", "deadline": None}),
        Send("search", {"query": "b", "deadline": None}),
    ]


def test_the_deadline_is_passed_to_every_search():
    sends = fan_out({"queries": ["a", "b"], "deadline": 123.0})
    assert [s.arg["deadline"] for s in sends] == [123.0, 123.0]


def test_no_queries_means_no_searches():
    assert fan_out({"queries": []}) == []