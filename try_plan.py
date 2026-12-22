from app.graph import build_planner, make_plan_node

node = make_plan_node(build_planner())

questions = [
    "How tall is the Eiffel Tower and who designed it?",
    "Compare the population of Kazakhstan and Canada.",
]

for q in questions:
    print(q, "->", node({"question": q})["queries"])

