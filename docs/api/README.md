# API

Interactive documentation is at <http://localhost:8000/docs> while the backend is running. Every path below starts with `/api/v1`, and all except sign-in need an `Authorization: Bearer <token>` header.

| Method and path | Purpose |
|---|---|
| **Sign-in** | |
| `POST /auth/login` | Sign in with form fields `username` and `password` |
| `GET /auth/me` | The signed-in user |
| `POST /auth/password` | Change your password. Returns a new token and ends other sessions |
| `POST /auth/sign-out-everywhere` | End all your sessions |
| **Claims** | |
| `GET /claims?kind=new` | List claims. `kind` is `new` or `historical`. Filters: `q`, `line_of_business`, `region`, `sort` |
| `POST /claims` | Create a claim |
| `GET /claims/{claim_id}` | Read a claim |
| `PUT /claims/{claim_id}` | Edit an open claim. Send the `version` you read |
| `POST /claims/{claim_id}/notes` | Add a note |
| `POST /claims/{claim_id}/evidence` | Upload a PDF, PNG, JPEG or text file |
| `POST /claims/{claim_id}/resolution` | Record the outcome and close the claim (supervisors and admins) |
| `POST /claims/{claim_id}/reopen` | Reopen a resolved claim (supervisors and admins) |
| `POST /claims/import` | Import a JSON file, or only check it with `check_only` (admins) |
| **Analyses and sources** | |
| `POST /claims/{claim_id}/analyses` | Run an analysis |
| `GET /claims/{claim_id}/analyses` | List a claim's analyses |
| `GET /analyses/{id}` | Read a saved analysis |
| `POST /analyses/{id}/review` | Record a review: `accepted`, `needs_more_information` or `rejected` |
| `GET /sources/{ref}` | Read a cited source |
| `GET /sources/{ref}/file` | Download the original file |
| `POST /sources/{ref}/withdraw` | Take a note or document off an open claim |
| **Oversight** (supervisors and admins) | |
| `GET /insights?days=30` | Workload, results, speed and cost |
| `GET /audit` | Read the audit log. Filters: `actor`, `resource`, `action`, `since`, `until`, `denied_only` |
| `GET /audit/export` | Download it as CSV, with the same filters |
| **Accounts** (admins) | |
| `GET /users`, `POST /users` | List accounts, or create one with a temporary password |
| `PUT /users/{email}` | Change the name, role, regions or access |
| `POST /users/{email}/reset-password` | Set a new temporary password |

`GET /health` and `GET /health/ready` are outside `/api/v1` and need no sign-in.

The claim list and the audit log return `{"items": [...], "total": 0}` and accept `limit` and `offset`.

## Errors

| Status | Meaning |
|---|---|
| `401` | Not signed in, or the session has ended |
| `403` | Your role may not do this. With the header `X-Password-Change: required`, replace your temporary password first |
| `404` | The record does not exist, or you may not see it. The answer is the same for both |
| `409` | Someone else changed the claim first, or it is in the wrong state for this |
| `413` | The request is too large |
| `422` | A field is missing or not valid, and the answer names it |
| `429` | Too many failed sign-ins |
| `503` | The database, file storage or malware scanner cannot be reached. Try again |

## Analysis result

A shortened `result`:

```json
{
  "claim_id": "NEW-001",
  "retrieval_status": "matches_found",
  "historical_matches": [
    {
      "claim_id": "HC-102",
      "relevance": "high",
      "comparability": "near_match",
      "differences": [
        {
          "dimension": "coverage",
          "text": "HC-102 was decided by a paid delivery use exclusion. That exclusion is not listed for NEW-001.",
          "citations": ["DOC-102"],
          "material": true,
          "origin": "rule"
        }
      ]
    }
  ],
  "human_review_required": true
}
```

`retrieval_status` is `matches_found`, `weak_matches` or `no_match`. Conflicts, missing information and next steps have their own lists: `contradictions`, `information_gaps` and `recommendations`. The full schema is in `backend/app/schemas/analysis.py`.
