# API

Interactive documentation is at <http://localhost:8000/docs> while the backend is running. Every path below starts with `/api/v1`, and all except sign-in need an `Authorization: Bearer <token>` header.

| Method and path | Purpose |
|---|---|
| `POST /auth/login` | Sign in with form fields `username` and `password` |
| `GET /auth/me` | The signed-in user |
| `GET /claims?kind=new` | List claims. `kind` is `new` or `historical` |
| `POST /claims` | Create a claim |
| `GET /claims/{claim_id}` | Read a claim |
| `POST /claims/{claim_id}/evidence` | Upload a PDF, PNG, JPEG or text file |
| `POST /claims/{claim_id}/analyses` | Run an analysis |
| `GET /analyses/{id}` | Read a saved analysis |
| `POST /analyses/{id}/review` | Record a review: `accepted`, `needs_more_information` or `rejected` |
| `GET /sources/{ref}` | Read a cited source |
| `GET /sources/{ref}/file` | Download the original file |
| `GET /audit` | Read the audit log (supervisors and admins) |

`GET /health` and `GET /health/ready` are outside `/api/v1` and need no sign-in.

A record you may not see returns `404`, the same as one that does not exist.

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
