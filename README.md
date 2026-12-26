<img src="docs/images/banner.png" alt="Claims Knowledge Hub: compare a new claim with resolved ones, and check every source" />

# 🚀 Claims Knowledge Hub

**Find resolved insurance claims that resemble a new one, see what differs, and check the sources behind each comparison.**

<p>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11+-blue?logo=python" />
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-Agentic%20Workflows-1C3C3C" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/Database-PostgreSQL-336791?logo=postgresql" />
  <img alt="Gemini" src="https://img.shields.io/badge/AI-Gemini-4285F4?logo=google" />
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-yellow.svg" /></a>
</p>

Claims Knowledge Hub helps claims adjusters learn from past cases while they investigate a new one. Two claims can read almost the same and still end differently because of an exclusion or a liability finding, so the platform compares them point by point instead of only listing similar text.

**It supports people and does not replace them. Coverage, liability and settlement decisions always stay with authorized staff.**

## ✨ Features

- **Similar claims:** combines vector search, BM25 keywords and structured attributes to find relevant resolved claims.
- **Side-by-side comparison:** covers incident, damage, coverage, liability, evidence, chronology and outcome, and flags near matches that differ in a way that matters.
- **Traceable sources:** every comparison and suggestion links to the claim, note, policy document or evidence behind it.
- **Conflicting evidence:** shows where sources disagree and leaves the choice to the adjuster.
- **Next steps:** suggests what to investigate, based on past claims and gaps in the file.
- **Honest gaps:** says so when there is no comparable claim or the evidence is incomplete.
- **The whole claim:** create and edit claims, add notes and documents, and withdraw what was added by mistake. Earlier analyses are kept, and the app says when one is out of date.
- **Learning from outcomes:** a supervisor records how a claim ended, and new claims are then compared with it.
- **Reports:** print an analysis or save it as a PDF.
- **Insights:** shows workload, analysis results, review decisions, speed and AI cost.
- **Access control:** limits claims by role and region, masks personal data, and keeps an audit log you can search and download.
- **Administration:** manage accounts and import claims from a JSON file in the dashboard.

## 📸 Screenshots

All claims, people and places shown are fictional.

### Analyze a claim

The result, how alike each past claim is, and what to do next:

![Analysis of an intersection collision with a chart of similar past claims, suggested next steps and a timeline](docs/images/screenshots/analysis.png)

Conflicting evidence, and the claim side by side with past ones. Differences that matter stand out:

![Conflicting dates of loss above a side-by-side table that marks a near match with different coverage](docs/images/screenshots/comparison.png)

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/source.png" alt="Panel showing the witness statement behind a comparison" />
      <br /><b>Check a source.</b> Every reference opens the note, document or evidence behind it.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/report.png" alt="Analysis report with the claim, the result and the conflicting evidence" />
      <br /><b>Share a report.</b> Print an analysis or save it as a PDF.
    </td>
  </tr>
</table>

### Manage claims

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/open-claims.png" alt="List of open claims with their progress" />
      <br /><b>Open claims.</b> Search, filter, and see which ones need a review.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/resolved-claims.png" alt="List of resolved claims with their outcomes" />
      <br /><b>Resolved claims.</b> The past claims that new ones are compared with.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/new-claim.png" alt="Empty form for a new claim" />
      <br /><b>New claim.</b> Describe what happened, the policy and the damage.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/edit-claim.png" alt="Form with the details of an existing claim" />
      <br /><b>Edit a claim.</b> If someone else changed it first, nothing is overwritten.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/record-outcome.png" alt="Form for the outcome, liability and settlement of a claim" />
      <br /><b>Record the outcome.</b> Save how a claim ended and what helped, for later claims.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/resolved-claim.png" alt="Resolved claim that was denied because of an exclusion" />
      <br /><b>A resolved claim.</b> What was decided and why, with a timeline.
    </td>
  </tr>
</table>

### Oversight and administration

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/insights.png" alt="Insights page with open claims and analyses per day" />
      <br /><b>Insights.</b> Workload, results, review decisions, speed and cost.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/audit-log.png" alt="Audit log with a refused request" />
      <br /><b>Audit log.</b> Who opened or changed what, and what was refused.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/accounts.png" alt="List of accounts with roles and regions" />
      <br /><b>Accounts.</b> Roles, regions and access for each person.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/import.png" alt="Form for importing claims from a file" />
      <br /><b>Import claims.</b> Check a JSON file first, then import it.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/account.png" alt="Account page with a form to change the password" />
      <br /><b>Your account.</b> Change your password or sign out everywhere.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screenshots/sign-in.png" alt="Sign-in page" />
      <br /><b>Sign in.</b> New people start with a temporary password.
    </td>
  </tr>
</table>

### On a phone

<p>
  <img width="280" src="docs/images/screenshots/phone-claims.png" alt="Open claims on a phone" />
  &nbsp;&nbsp;
  <img width="280" src="docs/images/screenshots/phone-analysis.png" alt="Claim analysis on a phone" />
</p>

## 🧠 How It Works

```mermaid
flowchart LR
    A[New claim] --> B[Read attributes]
    B --> C[Search resolved claims]
    C --> D{How relevant?}
    D -->|Strong| E[Compare]
    D -->|Weak| F[Explain uncertainty]
    D -->|None| G[Report no match]
    E --> H[Check sources and conflicts]
    F --> H
    G --> H
    H --> I[Suggest next steps]
    I --> J[Adjuster reviews]
```

Every step works with built-in rules. With a Gemini API key, a language model adds to them, and anything it writes without a valid source is dropped.

## 🛠️ Technology

| Part | Built with |
|---|---|
| Dashboard | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI, LangGraph |
| Data and search | PostgreSQL, pgvector, BM25 |
| AI (optional) | Google Gemini |
| Evidence files | Local folder or S3-compatible storage |
| Monitoring (optional) | OpenTelemetry, Langfuse |

## 🏁 Getting Started

Get the code first:

```bash
git clone https://github.com/NotHarshhaa/claims-knowledge-hub.git
cd claims-knowledge-hub
```

Then start it one of the ways below, open <http://localhost:3000>, and sign in as `adjuster@example.test`, `supervisor@example.test` or `admin@example.test`. The password is `DEMO_USER_PASSWORD` in your `.env` file. Open claim **NEW-001** and run the analysis.

The demo claims are fictional. No API key is needed. To use Gemini, set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` in `.env`.

### With one script

You need Python 3.11+ and Node.js 20.9+. Docker and PostgreSQL are not needed.

On Windows, double-click `start.cmd` or run:

```powershell
.\start.cmd
```

On macOS or Linux:

```bash
python3 start.py
```

The first run creates `.env`, installs the packages and takes a few minutes. The browser opens when the app is ready, and Ctrl+C stops it. If a port is taken, the script uses the next free one and prints the address.

Data is kept in `backend/claims.db`, a SQLite file, unless you change `DATABASE_URL` in `.env`.

### With Docker

```bash
cp .env.example .env
docker compose up --build
```

This runs PostgreSQL with pgvector as well. Its data is separate from the script's.

### By hand

`docker compose up -d db` starts a suitable PostgreSQL, or set `DATABASE_URL=sqlite:///./claims.db` in `.env` to run without one.

Copy `.env.example` to `.env`, then start the backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Start the dashboard in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

### Tests and evaluation

```bash
cd backend
pip install -r requirements-dev.txt
pytest
python -m app.evaluation
```

## 📚 Documentation

- [Website](https://notharshhaa.github.io/claims-knowledge-hub/): a guided tour with recordings, screenshots, architecture and security. Its files are in [website](website).
- [Architecture](docs/architecture/README.md): workflow, retrieval, data, operations and known limits
- [API](docs/api/README.md): endpoints and the analysis result
- [Security](docs/security/README.md): roles, personal data and a checklist before production
- [Evaluation](docs/evaluation/README.md): what is measured, and the results

## 🤝 Contributing

Bug reports, ideas and pull requests are welcome. Please add tests for changes in behavior.

## ⚖️ Disclaimer

This is a decision-support project. It does not provide coverage determinations, liability decisions, settlement approvals or legal advice.

## 👨‍💻 Author

**Harshhaa Vardhan Reddy** · [@NotHarshhaa](https://github.com/NotHarshhaa)

AI Engineer | Generative AI | Agentic Systems | RAG | MLOps | Platform Engineering

Released under the [MIT License](LICENSE).
