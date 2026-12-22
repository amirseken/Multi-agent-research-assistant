# Research Agent

A small multi-agent research assistant built with LangGraph. You ask a question; it plans which Wikipedia articles to read, reads them in parallel, and writes a short answer with numbered citations. Every run is limited in time, model calls and tokens.

## What it does

1. **Plan:** a model turns the question into 1 to 3 Wikipedia article names.
2. **Search (in parallel):** one searcher per article name fetches the article intro from Wikipedia and writes short notes (at most about 100 words) that cite the article.
3. **Write:** a second model answers using only the notes and says which part is missing when the notes do not cover it.
4. **Sources:** the numbered Sources list is built in code from the notes, never by the model. Any citation marker in the answer that is not a valid source number is removed.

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
python -m evaluation.run          # writes evaluation/results.json
python rescore.py                 # re-scores the saved answers, no model calls
```

## Evaluation

10 questions: 8 answerable from Wikipedia (single facts and one comparison) and 2 that should be refused (today's weather, an opinion question). Each answerable answer is scored on three automatic checks: the key facts are present, a numbered Sources list exists, and every `[n]` citation in the text points to a listed source. The unanswerable questions are read by hand.

| Measure | Baseline (before the fixes) | After the fixes |
| --- | --- | --- |
| Answerable questions passing all checks | 3 of 8 | 8 of 8 |
| Unanswerable questions refused correctly (read by hand) | 2 of 2 | 2 of 2 |
| Latency (median) | 2.3 s (max 3.5 s) | 2.35 s (max 4.4 s) |
| Model calls (median) | 4 | 4 |
| Tokens per question (median) | about 2,560 | about 2,750 |
| Estimated cost per question | about $0.0006 | about $0.0007 |

Cost is an estimate at Groq's paid rates; the free tier costs nothing. The full answers and per-question numbers are in `evaluation/baseline.json` and `evaluation/after_fixes.json`.

**How to read these numbers**

- Three fixes went in together (article names as search queries, a 3,000-character cut-off, numbered citations), so the improvement cannot be split between them.
- Case 3 originally accepted only 1915. Wikipedia gives 1915 for the theory of general relativity and 1916 for its final formal paper, so the case now accepts both. The agent's answer did not change. The "after" score comes from scoring the saved answers of one run with the corrected case (`python rescore.py`).
- I designed the fixes after seeing these ten questions fail, so the result is not a held-out test. It shows that the failures I found were fixed, not that the agent is generally accurate. A fresh question set is the real check.
- The set is small, I wrote the questions and the expected facts, and the facts check matches words, so it can be fooled: in the baseline run one answer mentioned "Atlantic" while saying the ocean was unknown. Read the saved answers rather than trusting the score alone.

**Why the baseline failed (5 of 8)**

| Question | Facts in the answer | Cause |
| --- | --- | --- |
| Pride and Prejudice, Sydney Opera House, capital of Australia | correct | **Citation format.** The writer used other bracket characters and sometimes cited a search query instead of an article title, so the citation check failed. |
| Eiffel Tower height | missing; the agent said so | **Search ranking.** The query `Eiffel Tower height` returned *Eiffel Tower replicas*, *Eiffel Tower (Paris, Texas)* and *Eiffel Tower (Six Flags)*, not the tower article. |
| Longest river in South America and its ocean | ocean missing; the agent said so | **Multi-hop plus truncation.** The second search did not name the Amazon, and the Atlantic is mentioned only after the first 1,500 characters of the article. |

**Retrieval check, no model calls (2026-12-22):** searching by article name (`Eiffel Tower`, `Amazon River`, `Canberra`, ...) put the correct article first in 9 of 9 cases. The fact "Atlantic" in the Amazon article appeared only when the cut-off was raised from 1,500 to 3,000 characters.

## What failed and how I found it

1. **Wikipedia blocked the first request (HTTP 403).** The User-Agent had no contact information. It is now built from a `WIKI_CONTACT` environment variable.
2. **Searching for a fact returned the wrong article.** Wikipedia search matches words, so adding "height" or "designer" pulled in unrelated pages. Wikipedia search finds articles by name; the fact is read from the article afterwards. The planner prompt now asks for article names.
3. **Truncation hid facts.** The intro text was cut at 1,500 characters; the cut-off is now 3,000.
4. **The writer mangled citations.** Copying a long title exactly is fragile for a model. Notes now carry numbers like `[1]`, the Sources list is numbered in code, and any marker that is not a valid source number is removed.
5. **Parallel searches cannot do multi-hop questions.** The second search cannot wait for the first one's answer. The planner may use its general knowledge to choose which article to look up (the writer still may use only the notes). A search-read-search loop would be the general solution.
6. **One of my own test cases was ambiguous.** Case 3 expected 1915, but the article also says the final paper was published in 1916. I checked the article text before changing the case, and I widened it to both years instead of adjusting it to the agent's answer.

## Limitations

- Wikipedia introductions only; no other sources and no live data (the weather question is refused on purpose).
- The evaluation set has 10 questions I wrote myself and tuned the fixes against, so it is not a held-out result. The facts check can be fooled by an answer that mentions a word while denying the fact.
- Parallel search handles multi-hop questions only when the planner can name the right article.
- The Sources list shows every source cited in any note, not only the ones the final answer cites.
- Free-tier model limits (requests and tokens per minute and per day) restrict how often the evaluation can run.
- No tracing yet (Langfuse is a planned next step).

## Next steps

- [x] Numbered citations checked in code
- [ ] A fresh, held-out question set (5 to 10 new questions), run once
- [ ] List only the sources the answer actually cites
- [ ] Tracing with Langfuse, with two published traces
- [ ] A search-read-search loop for multi-hop questions

## Project layout

```
app/
  wiki.py          Wikipedia search and parsing
  graph.py         state, planner prompt and model setup
  searcher.py      one query in, one cited note out
  research.py      writer, citation numbering, fan-out, graph wiring, run_research
  budget.py        deadline helpers and the budget constants
evaluation/
  cases.py         the 10 questions
  score.py         the automatic checks
  run.py           runs the questions through the real agent
  baseline.json    results before the fixes
  after_fixes.json results after the fixes
tests/             unit tests with fake models and fake search
rescore.py         re-scores saved answers without model calls
try_research.py    one real run
requirements.txt
requirements-dev.txt
```


## Tracing (Langfuse)

Every run can be traced with [Langfuse](https://langfuse.com) through its LangChain callback handler. A trace shows each step of the graph, the prompt and output of each model call, and the time, tokens and cost per step.

```
research agent run
├── plan            (20b)  → article names to look up
├── search × N      (20b)  → one per query, run in parallel
└── write           (120b) → final answer with [n] citations
```

I traced two runs with `trace_demo.py`:

| Run | Question | What the trace showed |
|---|---|---|
| Normal | Who designed the Sydney Opera House, and when did it open? | The planner returned 1 query. One `search` produced a cited note, and `write` produced the answer. |
| Refusal | What is the weather in Almaty today? | <<fill in what you saw, e.g. the notes said "not in the articles" and the writer refused>> |

I used the traces to check what the planner asked Wikipedia for, what each searcher noted, and where the time went.

### Run it yourself

```bash
pip install langfuse
export LANGFUSE_PUBLIC_KEY=...
export LANGFUSE_SECRET_KEY=...
export LANGFUSE_BASE_URL=https://cloud.langfuse.com   # or https://us.cloud.langfuse.com
python trace_demo.py
```

 