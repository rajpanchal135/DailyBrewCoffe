# AI_NOTES.md

**Mistake 1: rate-limit wait counted as latency (`measure.py`, `llm.py`).** On the Gemini free tier, a `429` made `llm.py` sleep about 20 s inside the timed call, so my optimized version looked slower (2.149 s vs 1.029 s). I noticed because it sends 78.4% fewer tokens, and Q5 alone showed 21.029 s in `results_optimized.json`.
**Fix:** I moved the pacing outside the timer (`EVAL_PACE_SECONDS=4.5`) and re-ran. Latency went to 0.509 s and cost fell from ₹35.42 to ₹11.72 per 1,000 questions (66.9% lower).

**Mistake 2: LLM judge was inconsistent (`eval/judge.py`).** It failed baseline Q9 (IPL) but passed the almost identical optimized answer (only `.` vs `!` differed). It also passed Q7 but failed Q8 for the same missing "food, not medicine" line.
**Fix:** I read all 30 answers myself against `eval/expected.md` and scored 13/15 baseline vs 15/15 optimized. The README shows both scores.

**Mistake 3: keyword search missed Q5 (shipping) and Q10 (leaking bottle) (`retriever.py`).** I found it by checking which KB ids were sent for each question. BM25 needs exact words, so "shipping" did not match "ship".
**Fix:** I added general word mappings to `config/synonyms.yaml` (not full test sentences) and added tests. `tests/test_assistant.py` now gives 33 passed.

**Decision against the AI:** it suggested `BM25Okapi` and caching. I used `BM25Plus`, always added `kb-003`, and skipped the LLM only for simple order-status questions. With 18 entries, `BM25Okapi` gives common words like "cold" and "brew" little weight. Safety should not depend on search ranking. Caching a ~1,100-token KB saves little, and reusing "similar" answers can be wrong.
