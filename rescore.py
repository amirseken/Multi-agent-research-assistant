import json

from evaluation.cases import CASES
from evaluation.run import summarize
from evaluation.score import score_case

data = json.load(open("evaluation/results.json"))
cases = {c["id"]: c for c in CASES}

for row in data["rows"]:
    if row["crashed"]:
        continue
    row["score"] = score_case(cases[row["id"]], row["answer"])

summary = summarize(data["rows"])
print("passed:", summary["answerable_passed"], "of", summary["answerable_total"])
print("failed ids:", summary["failed_ids"])