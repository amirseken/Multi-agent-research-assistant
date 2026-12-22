
from langgraph.types import Send
from app.graph import ResearchState, make_plan_node
from langgraph.graph import StateGraph, END, START
from app.searcher import make_search_node
from app.budget import (
    MAX_QUESTION_CHARS,
    MAX_SECONDS,
    RECURSION_LIMIT,
    TIME_UP,
    is_expired,
    make_deadline,
)

NO_ANSWER = "I could not find information about this in Wikipedia."
TIME_UP_NO_NOTES = "I ran out of time before finding anything. Please try again or ask a simpler question."
TIME_UP_HEADER = "Time limit reached, so here are the raw research notes instead of a written answer:\n"



WRITE_PROMPT = (
    "Answer the question using ONLY the research notes below.\n"
    "Keep the [Title] citation markers that appear in the notes. "
    "Do not add facts from your own knowledge. "
    "If the notes do not cover part of the question, say which part is missing. "
    "Write at most 120 words.\n\n"
    "Question: {question}\n\n"
    "Notes:\n{notes}\n\n"
    "Querries that found nothing: {missing}"
)

def format_sources(notes: list[dict]) -> str:

    """Build the Sources list in code, from the notes, so it can never be invented."""
    seen, lines = set(), []

    for n in notes:

        for s in n["sources"]:

            if s["url"] not in seen:

                seen.add(s["url"])
                lines.append(f"- {s['title']}: {s['url']}")

    return "\n\nSources:\n" + "\n".join(lines) if lines else ""



def make_write_node(llm):
    def write(state):

        good_notes = []
        missing_queries = []
        
        for note in state["notes"]:
            if note["summary"]:
                good_notes.append(note)
            else:
                missing_queries.append(note["query"])

        if not good_notes:
            if any(n.get("error") == TIME_UP for n in state["notes"]):
                return {"answer": TIME_UP_NO_NOTES}
            return {"answer": NO_ANSWER}

        if is_expired(state.get("deadline")):  # no time left for another model call
            raw = "\n".join(f"- ({n['query']}) {n['summary']}" for n in good_notes)
            return {"answer": TIME_UP_HEADER + raw + format_sources(good_notes)}

        prompt = WRITE_PROMPT.format(
            question=state["question"],
            notes="\n".join(f"- ({n['query']}) {n['summary']}" for n in good_notes),
            missing=", ".join(missing_queries) or "none",
        )
        text = llm.invoke(prompt).content.strip()
        return {"answer": text + format_sources(good_notes)}

    return write



def fan_out(state):
    sends = []
    deadline = state.get("deadline")
    for query in state["queries"]:
        sends.append(Send("search", {"query": query, "deadline": deadline}))   # a Send aimed at the node named "search", with the input {"query": query}
    return sends


def build_research_graph(planner, search, search_llm, write_llm):


    graph = StateGraph(ResearchState)

    graph.add_node("plan",make_plan_node(planner) )

    graph.add_node("search",make_search_node(search, search_llm) )
    graph.add_node("write",make_write_node(write_llm) )


    graph.add_edge(START, "plan")

    graph.add_conditional_edges("plan", fan_out, ["search"])

    graph.add_edge("search", "write")

    graph.add_edge("write", END)

    return graph.compile()
    



    

def run_research(graph, question: str, seconds: float = MAX_SECONDS, callbacks=None):
    """The one safe way to start a run: checks the question and sets the budgets."""
    question = question.strip()
    if not question:
        raise ValueError("question is empty")
    if len(question) > MAX_QUESTION_CHARS:
        raise ValueError(f"question is longer than {MAX_QUESTION_CHARS} characters")

    start_state = {"question": question, "notes": [], "deadline": make_deadline(seconds)}
    config = {"recursion_limit": RECURSION_LIMIT}
    if callbacks:
        config["callbacks"] = callbacks  # e.g. a token counter
    return graph.invoke(start_state, config)