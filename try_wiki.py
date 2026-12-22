from app.wiki import search_wikipedia

for r in search_wikipedia("How tall is the Eiffel Tower?"):
    print(r["title"], "|", r["url"])
    print("  ", r["text"][:150].replace("\n", " "), "...")