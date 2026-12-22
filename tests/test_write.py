from app.research import NO_ANSWER, TIME_UP_HEADER, TIME_UP_NO_NOTES, make_write_node

class FakeReply:
    def __init__(self, content):
        self.content = content


class FakeLLM:
    def __init__(self, content="Tall [1]."):
        self.content = content
        self.calls = 0
        self.last_prompt = ""

    def invoke(self, prompt):
        self.calls += 1
        self.last_prompt = prompt
        return FakeReply(self.content)


GOOD = {
    "query": "Eiffel Tower height",
    "summary": "It is 330 m tall [Eiffel Tower].",
    "sources": [{"title": "Eiffel Tower", "url": "https://x/eiffel"}],
    "error": None,
}

BAD = {"query": "Eiffel Tower designer", "summary": "", "sources": [], "error": "no results"}


def test_no_usable_notes_gives_no_answer_and_no_model_call():
    llm = FakeLLM()
    out = make_write_node(llm)({"question": "q", "notes": [BAD]})
    assert out == {"answer": NO_ANSWER}
    assert llm.calls == 0


def test_answer_is_model_text_plus_sources():
    out = make_write_node(FakeLLM())({"question": "q", "notes": [GOOD]})
  
    assert out["answer"].startswith("Tall [1].")
    assert "[1] Eiffel Tower: https://x/eiffel" in out["answer"]
    assert "Sources:" in out["answer"]
    assert "https://x/eiffel" in out["answer"]


def test_prompt_contains_question_and_good_notes():
    llm = FakeLLM()
    make_write_node(llm)({"question": "How tall is it?", "notes": [GOOD]})
    assert "How tall is it?" in llm.last_prompt
    assert "It is 330 m tall" in llm.last_prompt


def test_prompt_lists_searches_that_found_nothing():
    llm = FakeLLM()
    make_write_node(llm)({"question": "q", "notes": [GOOD, BAD]})
    assert "Eiffel Tower designer" in llm.last_prompt


TIMED_OUT = {"query": "q2", "summary": "", "sources": [], "error": "time budget exceeded"}


def test_all_searches_timed_out_says_time_not_nothing_found():
    llm = FakeLLM()
    out = make_write_node(llm)({"question": "q", "notes": [TIMED_OUT]})
    assert out == {"answer": TIME_UP_NO_NOTES}
    assert llm.calls == 0


def test_time_up_with_good_notes_returns_raw_notes_without_a_model_call():
    llm = FakeLLM()
    out = make_write_node(llm)({"question": "q", "notes": [GOOD], "deadline": 1.0})
    assert llm.calls == 0
    assert out["answer"].startswith(TIME_UP_HEADER)
    assert "It is 330 m tall" in out["answer"]
    assert "https://x/eiffel" in out["answer"]


def test_time_left_with_good_notes_still_calls_the_model():
    import time

    llm = FakeLLM()
    make_write_node(llm)({"question": "q", "notes": [GOOD], "deadline": time.time() + 60})
    assert llm.calls == 1