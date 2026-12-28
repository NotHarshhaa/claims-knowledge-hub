# Security

## Who can see what

| Role | Regions | Restricted claims | Claimant details on resolved claims | Outcomes, insights and audit log | Accounts and imports |
|---|---|---|---|---|---|
| Adjuster | Assigned | No | Hidden | No | No |
| Supervisor | Assigned | Yes | Shown | Yes | No |
| Admin | All | Yes | Shown | Yes | Yes |

Everyone can create and edit open claims in their regions, add notes and documents to them, and run and review analyses.

- The access rule is in `backend/app/core/access.py`. Every query for claims, sources and search passages applies it in the database.
- A saved analysis can name restricted claims. Users can only open one if they may see every claim it names.
- Hidden and missing records both return `404`, and refused requests are written to the audit log.

## Personal data

- Names, emails, phone numbers, policy numbers, VINs, card numbers and national IDs are masked before text is sent to a language model or embedding service. The masking uses patterns and the claimant's recorded name, including each part of it where it is capitalized. It can miss other people's names, misspelled or lower-case names, street addresses and unusual formats. After upgrading from a version that only masked the full name, run `python scripts/seed.py --reindex` to rebuild the stored search passages.
- With `LLM_PROVIDER=gemini`, masked claim text is sent to Google. With `offline`, nothing leaves your servers.
- With `READ_PHOTOS=true`, whole photographs are sent to Google. They cannot be masked, so number plates and faces are included. It is off by default.

## Sign-in

- Passwords are hashed with Argon2. Ten failed attempts block an email for five minutes. The count comes from the audit log, so it is the same for every backend process and survives a restart.
- Admins create accounts in the dashboard. Each starts with a temporary password that is shown once and has to be replaced at the first sign-in.
- Changing or resetting a password ends the person's other sessions. So does turning an account off. Anyone can also sign out everywhere.
- An admin cannot change their own role or turn off their own access, so the last admin cannot lock everyone out.
- The dashboard keeps the access token in an `httpOnly` cookie that browser code cannot read.
- Signing in or out reloads the whole page, so claims one person opened do not stay in the tab for the next person.

## Untrusted documents

Uploads are checked for type and size, and a damaged PDF is refused. Set `CLAMAV_HOST` to have a ClamAV server check each one for malware. While that is set, uploads are refused if the scanner cannot be reached.

Claim text and uploads are marked as data in every prompt, and the model is told not to follow instructions in them. Text is escaped so it cannot close its own tag. A document that looks like it gives an AI instructions is kept from the model, and the adjuster is told to read it. These patterns are in English and will miss some attempts, so this lowers the risk of prompt injection but does not remove it. The main protection is that model output cannot trigger actions or change how a match is labelled. It can only add cited statements for a person to check.

## First admin

With `SEED_DEMO_DATA=false` there are no accounts to begin with. Create the first admin once, and add everyone else in the dashboard:

```bash
python scripts/create_admin.py --email you@example.com --name "Your Name"
```

Run it with the backend's virtual environment active. With Docker, run it in the backend container:

```bash
docker compose exec backend python /srv/scripts/create_admin.py --email you@example.com --name "Your Name"
```

## Deleting old data

`scripts/purge.py` deletes analyses, withdrawn documents and audit events. You choose an age for each kind, and kinds without one are kept. Claims and their documents are never deleted.

```bash
python scripts/purge.py --withdrawn-days 90 --audit-days 730           # list only
python scripts/purge.py --withdrawn-days 90 --audit-days 730 --apply   # delete
```

## Before production

- [ ] Set `APP_ENV=production` and a random `JWT_SECRET`. The backend will not start in production without one.
- [ ] Set a strong `POSTGRES_PASSWORD`, and use a database user that is not a superuser.
- [ ] Put HTTPS in front of the frontend, and do not expose the backend or database.
- [ ] Encrypt the database and evidence storage at rest. The app does not do this itself.
- [ ] Set `SEED_DEMO_DATA=false` and create the first admin, as described above.
- [ ] Decide how long to keep analyses, withdrawn documents and audit events, and run `scripts/purge.py` on a schedule. Nothing is deleted automatically.
- [ ] Back up the database and the evidence files, and try restoring them. The app does not make backups.
- [ ] Set `CLAMAV_HOST` to scan uploads for malware.
- [ ] Get approval for sending masked claim text, and photographs if you turn that on, to Google.
