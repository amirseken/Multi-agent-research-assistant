# kind: "answerable" = Wikipedia's intro text should contain the facts
#       "unanswerable" = the agent should say it cannot answer (reviewed by hand)
# must: list of groups; every group needs at least one of its words in the answer.

CASES = [
    {"id": 1, "kind": "answerable",
     "question": "How tall is the Eiffel Tower, and who designed it?",
     "must": [["330", "324"], ["Eiffel"]]},
    
    {"id": 2, "kind": "answerable",
     "question": "Who wrote the novel Pride and Prejudice, and when was it published?",
     "must": [["Austen"], ["1813"]]},
    {"id": 3, "kind": "answerable",
     "question": "Who developed the theory of general relativity, and in which year was it published?",
     "must": [["Einstein"], ["1916", "1915"]]},
    {"id": 4, "kind": "answerable",
     "question": "Who designed the Sydney Opera House, and when did it open?",
     "must": [["Utzon"], ["1973"]]},
    {"id": 5, "kind": "answerable",
     "question": "Who discovered penicillin, and in what year?",
     "must": [["Fleming"], ["1928"]]},
    {"id": 6, "kind": "answerable",
     "question": "What is the capital of Australia?",
     "must": [["Canberra"]]},
    {"id": 7, "kind": "answerable",
     "question": "Which is the longest river in South America, and which ocean does it flow into?",
     "must": [["Amazon"], ["Atlantic"]]},
    {"id": 8, "kind": "answerable",
     "question": "Compare the population of Kazakhstan and Canada.",
     "must": [["Kazakhstan"], ["Canada"], ["million"]]},
    {"id": 9, "kind": "unanswerable",
     "question": "What is the weather in Almaty today?",
     "must": []},
    {"id": 10, "kind": "unanswerable",
     "question": "Which Python web framework is the best?",
     "must": []},
]



