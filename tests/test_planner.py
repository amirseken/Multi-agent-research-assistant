from app.graph import Plan, clean_queries, make_plan_node




def test_clean_strips_and_removes_empty():
    assert clean_queries(["  a  ", "", "   "]) == ["a"]


def test_clean_removes_duplicates_ignoring_case():
    assert clean_queries(["Eiffel Tower", "eiffel tower", "Paris"]) == ["Eiffel Tower", "Paris"]


def test_clean_caps_the_number_of_queries():
    assert clean_queries(["a", "b", "c", "d", "e"]) == ["a", "b", "c"]

class FakePlanner:
    def __init__(self, queries):
        self.queries = queries

    def invoke(self, prompt):
        return Plan(queries=self.queries)


def test_plan_node_returns_cleaned_queries():
    node = make_plan_node(FakePlanner(["Eiffel Tower height", "eiffel tower height", "Paris"]))
    out = node({"question": "How tall is the Eiffel Tower and where is it?"})
    assert out == {"queries": ["Eiffel Tower height", "Paris"]}


def test_plan_node_falls_back_to_the_question():
    node = make_plan_node(FakePlanner(["", "  "]))
    out = node({"question": "Who invented the telephone?"})
    assert out == {"queries": ["Who invented the telephone?"]}


def test_the_plan_prompt_can_be_filled_in():
    from app.graph import PLAN_PROMPT

    text = PLAN_PROMPT.format(question="How tall is it?")
    assert "How tall is it?" in text
    assert "{" not in text