from app.graph import Plan
from app.research import build_research_graph


class Dummy:
    """Stand-in for the planner and the models. We only draw the graph, so nothing is called."""

    def invoke(self, prompt):
        return Plan(queries=["x"])


graph = build_research_graph(Dummy(), lambda q: [], Dummy(), Dummy())
print(graph.get_graph().draw_mermaid())