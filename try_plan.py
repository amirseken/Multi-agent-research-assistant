 
from app.graph import build_planner, make_plan_node
from evaluation.cases import CASES

node = make_plan_node(build_planner())


for case in CASES:
    print(case["id"], node({"question": case["question"]})["queries"])