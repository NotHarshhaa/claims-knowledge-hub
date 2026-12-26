# Architecture

## How a claim is analyzed

The workflow is a LangGraph graph in `backend/app/graph/workflow.py`. Each step is a function in `nodes.py`, and the reasoning behind it lives in `backend/app/agents/`.

```text
claim_intake -> claim_analyzer -> retrieval_engine -> relevance_evaluator
    strong matches -> comparison_engine    -+
    weak matches   -> uncertainty_analysis -+-> evidence_validator
    no match       -> no_match_response    -+
evidence_validator
    conflicting -> human_review -> investigation_planner
    verified    -> investigation_planner
investigation_planner -> response_generator
```

The README diagram stops at human review when sources conflict. Here the workflow records the conflict for the adjuster and then still plans next steps. Otherwise one inconsistent past claim would hide useful suggestions from the others.

## Rules first, language model second

Every step has a rule-based version that runs without a language model. When `LLM_PROVIDER=gemini`, the model adds to four steps:

| Step | What the model adds |
|---|---|
| Claim analyzer | Reads attributes from free text. It never overwrites what the user entered. |
| Reranker (`RERANKER=llm`) | Rates how alike the incidents are. This is 30% of the final score. |
| Comparison | Up to three more similarities and three more differences for each match. |
| Planner | Up to three more next steps. |

Model output is shown only if it cites a source that belongs to the claims being compared, and it is dropped if it states a decision, such as "should be denied". If a model call fails, the step uses its rules and adds a warning to the result.

## Retrieval

1. PostgreSQL filters claims by the user's access, by line of business, and to resolved claims only.
2. pgvector ranks passages by meaning, and BM25 ranks them by keywords.
3. Reciprocal rank fusion merges the two lists.
4. The reranker scores each claim from 0 to 1:

| Part | Weight |
|---|---|
| Circumstances | 0.30 |
| Wording (vector and BM25 scores) | 0.25 |
| Type of loss | 0.20 |
| Damage | 0.20 |
| Severity | 0.05 |

A score of 0.65 or more is a strong match, and 0.45 or more is a weak one. Both limits can be changed in `.env`.

Coverage, liability and outcome are not part of the score. They are compared afterwards, so a claim that looks alike but was decided on a different exclusion shows up as a **near match** instead of a precedent.

## Data

| Table | Contents |
|---|---|
| `claims` | New and historical claims, with attributes and resolution |
| `sources` | Notes, policy documents and evidence that can be cited |
| `claim_chunks` | Searchable passages and their vectors |
| `analysis_runs` | Saved results, metrics and reviews |
| `users`, `audit_events` | Accounts and the audit log |

Vectors are in the same database as the claims, so the access filter and the vector search run in one query.

## Known limits

- **Schema changes.** Tables are created at startup if missing. There are no migrations, so changing a column means altering the database yourself. Add Alembic before storing data you need to keep.
- **BM25 scale.** The keyword index is built in memory for each search. It suits thousands of claims. For more, move it to a search engine or a PostgreSQL BM25 extension.
- **Offline embeddings.** Without Gemini, vectors only capture shared wording. "Car" and "vehicle" are unrelated to them.
- **Conflict detection.** Sources are compared on a fixed set of facts, such as date of loss, traffic signal, point of impact and vehicle use. For uploaded files in offline mode, only a line like `Date of loss: 2026-01-31` is read.
- **Images.** Photographs are stored but not analyzed.
