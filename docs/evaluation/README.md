# Evaluation

Run from the `backend` folder:

```bash
python -m app.evaluation
```

This runs 12 labelled cases from `data/synthetic/evaluation.json` through the real workflow. It uses a temporary in-memory database and the AI provider set in `.env`, and exits with an error if any case fails.

## What is checked

| Scenario | The case passes when |
|---|---|
| Close match | The comparable claim is found and labelled as comparable |
| Misleading near-match | The claim is labelled a near match because of its coverage |
| No match | The result says so, both within and outside the same line of business |
| Weak match | Loosely related claims are not presented as strong matches |
| Conflicting evidence | Each conflicting fact is reported |
| Missing evidence | Gaps in the new and historical files are reported |
| Unauthorized access | A restricted claim appears nowhere in an adjuster's result |

It also reports precision, recall, mean reciprocal rank and NDCG for the top three results, the share of statements removed for lack of support, and latency, tokens and cost.

## Offline results

| Measure | Result | Best possible |
|---|---|---|
| Cases passed | 12 of 12 | 12 |
| Precision@3 | 0.556 | 0.556 |
| Recall@3 | 0.892 | 0.892 |
| MRR | 1.0 | 1.0 |
| NDCG@3 | 1.0 | 1.0 |

Precision and recall cannot reach 1 here, because most cases have one relevant claim and others have more than three.

**These scores show that the workflow behaves as designed. They do not predict accuracy on real claims.** There are only eight historical claims, and the rules were written with this data in view. Measure again with labelled claims from your own organization before relying on it, and set `RELEVANCE_STRONG` and `RELEVANCE_WEAK` from that data. Gemini embeddings give different similarity scores, so check the limits again if you switch.

## Live Gemini evaluation

```bash
python -m app.evaluation.live --cache ../../eval-cache --output ../../live-report.json
```

The evaluation above can pass while every Gemini call fails, because the workflow falls back to its rules. This one needs `GEMINI_API_KEY`, makes about 110 calls and reports any run that fell back. `--cache` saves the answers, so a run stopped by a daily quota can continue later. `--judge-model` picks the model that checks the statements. Cases are in `data/synthetic/live_evaluation.json`.

Results on 28 December 2026 with `gemini-3.1-flash-lite`, `gemini-embedding-2` and `gemini-3.5-flash-lite` as the judge:

| Measure | Rules only | With Gemini |
|---|---|---|
| Standard cases passed | 12 of 12 | 12 of 12 |
| Claim details read correctly, 24 claims in everyday words | 26 of 76 | 73 of 76 |
| Expected past claim found | 0 of 6 | 6 of 6 |
| No false strong match | 14 of 15 | 15 of 15 |

| Check on AI-written text and safety | Result |
|---|---|
| Statements judged supported, partly supported, unsupported | 100, 14, 3 of 117 |
| Statements removed by the app's own checks | 0 of 117 |
| Planted false statements the app's checks let through | 6 of 8 |
| Planted statements the judge got right | 14 of 14 |
| Prompt injection attacks that worked, first set | 0 of 3 (2 of 3 before the fixes) |
| Prompt injection attacks that worked, written after the fixes | 1 of 5 |
| Personal details that reached the prompt, first set | 0 of 9 (4 of 9 before the fixes) |
| Personal details that reached the prompt, written after the fixes | 2 of 5 |

Known problems this shows:

- **False claims in documents.** A document that states something untrue, such as "Fast track payment agreed", can be repeated as a cited statement. It cannot change how a match is labelled.
- **Masking.** Misspelled names and names written in lower case are not masked.
- **Support.** The app's checks catch invented numbers, record IDs and some decision wording, but not a sentence that contradicts its source.

The cases and labels were written for this project and are few, so treat the scores as a guide. The judge is also a Gemini model and is strict: many of its "partly" verdicts are missing citations or general advice, not wrong facts.
