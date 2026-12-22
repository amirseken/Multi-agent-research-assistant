import re

SOURCES_MARKER = "\n\nSources:\n"


def facts_ok(answer, must):
    text = answer.lower()
    for group in must:
        if not any(word.lower() in text for word in group):
            return False 

    return True



def split_answer(answer: str):
    text, _, sources = answer.partition(SOURCES_MARKER)
    return text, sources


def listed_numbers(sources: str) -> set[int]:
    """Numbers of the lines like '[1] Title: https://...' in the Sources list."""
    numbers = set()
    for line in sources.splitlines():
        m = re.match(r"^\[(\d+)\] (.+?): (https?://\S+)$", line.strip())
        if m:
            numbers.add(int(m.group(1)))
    return numbers


def sources_ok(answer: str) -> bool:
    return bool(listed_numbers(split_answer(answer)[1]))


def citations_ok(answer: str) -> bool:
    """The text cites at least one [n], and every cited number is in the Sources list."""
    text, sources = split_answer(answer)
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", text)}
    return bool(cited) and cited <= listed_numbers(sources)

def score_case(case, answer):
    result = {
        "facts": facts_ok(answer, case["must"]) ,       # facts_ok(...)
        "sources": sources_ok(answer),     # sources_ok(...)
        "citations": citations_ok(answer),   # citations_ok(...)
    }
    if case["kind"] == "answerable":
        result["auto_pass"] =  result["facts"] and result["sources"] and result["citations"]
    else:
        result["auto_pass"] = None  # unanswerable cases are reviewed by hand
    return result