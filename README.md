# Research Agent

A small multi-agent research assistant built with LangGraph. You ask a question; it plans which Wikipedia articles to read, reads them in parallel, and writes a short answer with numbered citations. Every run is limited in time, model calls and tokens.

## What it does

1. **Plan:** a model turns the question into 1 to 3 Wikipedia article names.
2. **Search (in parallel):** one searcher per article name fetches the article intro from Wikipedia and writes short notes (at most about 100 words) that cite the article.
3. **Write:** a second model answers using only the notes and says which part is missing when the notes do not cover it.
4. **Sources:** the Sources list is built in code from the notes, never by the model.

```
question --> plan --(one search per article name, in parallel)--> write --> answer + Sources
```

## Budgets

| Budget | Limit | How it is enforced |
| --- | --- | --- |
| Model calls | at most 5 per run (1 plan + 3 searches + 1 write) | at most 3 queries; the graph has no loop; `recursion_limit` of 10 as a safety net |
| Time | 60 seconds per run | a deadline stored in the state; searchers skip their work after it, and the writer returns the raw notes instead of calling the model |
| Output tokens | planner 800, searcher 1,500, writer 2,000 per call | `max_tokens` on each model (reasoning tokens count, so the caps are generous) |
| Input size | 3,000 characters per article, 700 per note, 300 per question | cut in code before anything reaches a model |
| A hanging call | 30 seconds | request timeout on every model call |

A rough worst case, estimating 4 characters per token: about 8,000 input tokens and 7,300 output tokens per run. Measured runs used far less (see Evaluation).

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export GROQ_API_KEY="your_key_here"            # never commit a real key
export WIKI_CONTACT="you@example.com"          # Wikimedia requires contact info in the User-Agent
python try_research.py
```

Tests (no key and no network needed):

```bash
pip install -r requirements-dev.txt
pytest -q
```

Evaluation (real model calls, about 50 per run, about 5 minutes):

```bash
python -m evaluation.run
```

## Evaluation

10 questions: 8 answerable from Wikipedia (single facts and one comparison) and 2 that should be refused (today's weather, an opinion question). Each answerable answer is scored on three automatic checks: the key facts are present, a Sources list exists, and every `[n]`-style citation points to a listed source. The unanswerable questions are read by hand.

**Baseline, measured on 2026-12-22 before any of the fixes below:**

| Measure | Result |
| --- | --- |
| Answerable questions passing all checks | 3 of 8 |
| Unanswerable questions refused correctly (read by hand) | 2 of 2 |
| Latency | median 2.3 s, max 3.5 s |
| Model calls | median 4 per question |
| Tokens | median about 2,560 per question |
| Estimated cost | about $0.0006 per question at Groq's paid rates (the free tier costs nothing) |

The five failures had three different causes:

| Question | Facts in the answer | Cause |
| --- | --- | --- |
| Pride and Prejudice, Sydney Opera House, capital of Australia | correct | **Citation format.** The writer used other bracket characters and sometimes cited a search query instead of an article title, so the citation check failed. |
| Eiffel Tower height | missing; the agent said so | **Search ranking.** The query `Eiffel Tower height` returned *Eiffel Tower replicas*, *Eiffel Tower (Paris, Texas)* and *Eiffel Tower (Six Flags)*, not the tower article. |
| Longest river in South America and its ocean | ocean missing; the agent said so | **Multi-hop plus truncation.** The second search did not name the Amazon, and the Atlantic is mentioned only after the first 1,500 characters of the article. |

How to read these numbers: the set is small, I wrote the questions and the expected facts, and the facts check matches words, so it can be fooled. One answer mentioned "Atlantic" while saying the ocean was unknown. The scores show where the agent fails, not a general accuracy figure.

**Retrieval check, no model calls (2026-12-22):** searching by article name (`Eiffel Tower`, `Amazon River`, `Canberra`, ...) put the correct article first in 9 of 9 cases. The fact "Atlantic" in the Amazon article appeared only when the cut-off was raised from 1,500 to 3,000 characters.

## What failed and how I found it

1. **Wikipedia blocked the first request (HTTP 403).** The User-Agent had no contact information. It is now built from a `WIKI_CONTACT` environment variable.
2. **Searching for a fact returned the wrong article.** Wikipedia search matches words, so adding "height" or "designer" pulled in unrelated pages. Wikipedia search finds articles by name; the fact is read from the article afterwards. The planner prompt now asks for article names.
3. **Truncation hid facts.** The intro text was cut at 1,500 characters; the cut-off is now 3,000.
4. **The writer mangled citations.** Copying a long title exactly is fragile for a model. The planned fix is numbered sources, with markers checked in code.
5. **Parallel searches cannot do multi-hop questions.** The second search cannot wait for the first one's answer. The planner may use its general knowledge to choose which article to look up (the writer still may use only the notes). A search-read-search loop would be the general solution.

## Status of the fixes

| Fix | Status |
| --- | --- |
| Planner writes article names (2) | applied, not yet re-measured with the full evaluation |
| Cut-off of 3,000 characters (3) | applied, not yet re-measured |
| Numbered citations checked in code (4) | planned, not applied |

## Limitations

- Wikipedia introductions only; no other sources and no live data (the weather question is refused on purpose).
- The evaluation set has 10 questions I wrote myself; the facts check can be fooled by an answer that mentions a word while denying the fact.
- Parallel search handles multi-hop questions only when the planner can name the right article.
- Free-tier model limits (requests and tokens per minute and per day) restrict how often the evaluation can run.
- No tracing yet (Langfuse is a planned next step).

## Next steps

- [ ] Numbered citations, then re-run the evaluation and record the change per fix
- [ ] Tracing with Langfuse, with two published traces
- [ ] A search-read-search loop for multi-hop questions
- [ ] A larger and less tidy question set

## Project layout

```
app/
  wiki.py        Wikipedia search and parsing
  graph.py       state, planner prompt and model setup
  searcher.py    one query in, one cited note out
  research.py    writer, fan-out, graph wiring, run_research
  budget.py      deadline helpers and the budget constants
evaluation/
  cases.py       the 10 questions
  score.py       the automatic checks
  run.py         runs the questions through the real agent
  baseline.json  the baseline results
tests/           unit tests with fake models and fake search
```
