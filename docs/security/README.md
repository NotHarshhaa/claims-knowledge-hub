# Security

## Who can see what

| Role | Regions | Restricted claims | Claimant details on resolved claims | Audit log |
|---|---|---|---|---|
| Adjuster | Assigned | No | Hidden | No |
| Supervisor | Assigned | Yes | Shown | Yes |
| Admin | All | Yes | Shown | Yes |

- The access rule is in `backend/app/core/access.py`. Every query for claims, sources and search passages applies it in the database.
- A saved analysis can name restricted claims. Users can only open one if they may see every claim it names.
- Hidden and missing records both return `404`, and refused requests are written to the audit log.

## Personal data

- Names, emails, phone numbers, policy numbers, VINs, card numbers and national IDs are masked before text is sent to a language model or embedding service. The masking uses patterns and the claimant's recorded name, so it can miss other people's names, street addresses and unusual formats.
- With `LLM_PROVIDER=gemini`, masked claim text is sent to Google. With `offline`, nothing leaves your servers.

## Sign-in

- Passwords are hashed with Argon2. Ten failed attempts block an email for five minutes. The count is held in memory, so it is separate for each backend process.
- The dashboard keeps the access token in an `httpOnly` cookie that browser code cannot read.
- Signing in or out reloads the whole page, so claims one person opened do not stay in the tab for the next person.

## Untrusted documents

Claim text and uploads are marked as data in every prompt, and the model is told not to follow instructions in them. That lowers the risk of prompt injection but does not remove it. The main protection is that model output cannot trigger actions. It can only add cited statements for a person to check.

## Before production

- [ ] Set `APP_ENV=production` and a random `JWT_SECRET`. The backend will not start in production without one.
- [ ] Set a strong `POSTGRES_PASSWORD`, and use a database user that is not a superuser.
- [ ] Put HTTPS in front of the frontend, and do not expose the backend or database.
- [ ] Encrypt the database and evidence storage at rest. The app does not do this itself.
- [ ] Create real user accounts. There is no user management screen yet, so add them to the `users` table.
- [ ] Decide how long to keep audit events, uploads and analyses. Nothing is deleted automatically.
- [ ] Scan uploads for malware. The app checks type and size only.
- [ ] Get approval for sending masked claim text to Google, if you use Gemini.
