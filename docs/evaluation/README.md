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

## What is not measured

A citation is checked to exist and to belong to the right claim. Nothing checks that the source really says what an AI-written statement claims. That needs human review or a separate labelled set.
