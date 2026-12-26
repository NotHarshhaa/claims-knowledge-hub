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
