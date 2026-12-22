from evaluation.run import evaluate, summarize

GOOD_ANSWER = "Tall [Eiffel Tower]. By Eiffel.\n\nSources:\n- Eiffel Tower: https://x/e"
CASES = [
    {"id": 1, "kind": "answerable", "question": "q1", "must": [["Eiffel"]]},
    {"id": 2, "kind": "answerable", "question": "q2", "must": [["Eiffel"]]},
    {"id": 3, "kind": "unanswerable", "question": "q3", "must": []},
]


class FakeGraph:
    def invoke(self, state, config):
        q = state["question"]
        if q == "q2":
            raise RuntimeError("boom")
        return {"answer": GOOD_ANSWER if q == "q1" else "I could not find it.", "queries": ["a"], "notes": []}


def test_one_row_per_case():
    rows = evaluate(FakeGraph(), CASES)
    assert [r["id"] for r in rows] == [1, 2, 3]


def test_a_crashing_case_is_recorded_and_the_rest_continue():
    rows = evaluate(FakeGraph(), CASES)
    assert rows[1]["crashed"] == "RuntimeError: boom"
    assert rows[1]["score"]["auto_pass"] is False
    assert rows[2]["crashed"] is None


def test_summary_counts_only_answerable_cases():
    summary = summarize(evaluate(FakeGraph(), CASES))
    assert summary["answerable_total"] == 2
    assert summary["answerable_passed"] == 1
    assert summary["crashed"] == 1
    assert summary["failed_ids"] == [2]