import time

from app.wiki import search_wikipedia

# (article-name query, words the answer needs)
CHECKS = [
    ("Eiffel Tower", ["330", "324"]),
    ("Amazon River", ["Atlantic"]),
    ("Pride and Prejudice", ["Austen", "1813"]),
    ("General relativity", ["Einstein", "1915"]),
    ("Sydney Opera House", ["Utzon", "1973"]),
    ("Penicillin", ["Fleming", "1928"]),
    ("Canberra", ["Canberra"]),
    ("Kazakhstan", ["million"]),
    ("Canada", ["million"]),
]

for query, words in CHECKS:
    print(f"\nQUERY: {query}")
    for max_chars in (1500, 3000):
        results = search_wikipedia(query, max_chars=max_chars)
        if not results:
            print(f"  max_chars={max_chars}: no results")
            continue
        top = results[0]
        in_top = [w for w in words if w in top["text"]]
        in_any = [w for w in words if any(w in r["text"] for r in results)]
        print(f"  max_chars={max_chars}: top={top['title']!r} ({len(top['text'])} chars)"
              f"  top has={in_top}  any has={in_any}")
    time.sleep(0.5)