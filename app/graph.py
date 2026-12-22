import operator
import os
from typing import Annotated, TypedDict


from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from app.budget import PLAN_MAX_TOKENS


MAX_QUERIES = 3


class ResearchState(TypedDict):
    question: str
    queries: list[str]
    notes: Annotated[list[dict], operator.add]  # searchers will each ADD notes here
    answer: str
    deadline: float  

class Plan(BaseModel):
    """A search plan for one research question."""

    queries: list[str] = Field(
        description="1 to 3 Wikipedia article names (for example 'Eiffel Tower' or 'Amazon River'). "
        "Names only: no question words and no attributes such as height or population."
    )

PLAN_PROMPT = (
    "You plan research using Wikipedia. Wikipedia search finds articles by their NAME, "
    "so every search must be the name of one Wikipedia article: a person, place, thing, "
    "work or event (for example 'Eiffel Tower', 'Amazon River', 'Kazakhstan').\n"
    "Do not add words like height, population, designer or when. "
    "The facts are read from the article later.\n"
    "Choose the articles that together hold the facts needed to answer the question. "
    "You may use your general knowledge to choose WHICH article to look up, "
    "but do not answer the question. Use 1 to 3 searches and do not repeat one.\n\n"
    "Question: {question}"
)


def make_llm(model: str, max_tokens: int | None = None):
    return ChatOpenAI(
        model=model,
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
        temperature=0,
        max_retries=5,
        reasoning_effort="low",
        max_tokens=max_tokens,
        timeout=30,
    )


def clean_queries(queries: list[str], limit: int = MAX_QUERIES) -> list[str]:
    """Strip, drop empty and duplicate queries, keep at most `limit`."""
    seen, result = set(), []
    for q in queries:
        q = q.strip()
        key = q.lower()
        if not q or key in seen:
            continue
        seen.add(key)
        result.append(q)
    return result[:limit]



def make_plan_node(planner):
    """`planner` is any object with .invoke(prompt) -> Plan (a real model or a fake)."""

    def plan(state: ResearchState):
        result = planner.invoke(PLAN_PROMPT.format(question=state["question"]))

        queries = clean_queries(result.queries)
        
        if not queries:  # fail safe: never leave the graph with nothing to search
            queries = [state["question"]]
        return {"queries": queries}

    return plan


def build_planner():
    return make_llm("openai/gpt-oss-20b", max_tokens=PLAN_MAX_TOKENS).with_structured_output(Plan)



