# 🚀 Claims Knowledge Hub
### AI-Powered Historical Claims Intelligence & Decision-Support Platform

<p align="center">
  <strong>Learn from historical claims. Discover meaningful similarities. Investigate with evidence.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue?logo=python" />
  <img src="https://img.shields.io/badge/LangGraph-Agentic%20Workflows-1C3C3C" />
  <img src="https://img.shields.io/badge/RAG-Hybrid%20Retrieval-green" />
  <img src="https://img.shields.io/badge/Database-PostgreSQL-336791?logo=postgresql" />
  <img src="https://img.shields.io/badge/AI-Gemini-4285F4?logo=google" />
  <img src="https://img.shields.io/badge/Status-Development-orange" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" />
</p>

---

## 📌 Overview

**Claims Knowledge Hub** is an AI-powered insurance claims intelligence platform designed to help claims adjusters make better-informed investigation decisions by learning from previously resolved claims.

Insurance organizations accumulate enormous amounts of historical claims data, investigation notes, policy information, supporting documents, and settlement records.

However, discovering relevant historical cases and understanding their outcomes often requires significant manual effort.

Claims Knowledge Hub addresses this challenge through AI-powered historical claim retrieval, structured comparison, evidence analysis, and explainable investigation recommendations.

Instead of simply retrieving similar documents, the platform analyzes historical claims across multiple dimensions and explains:

- Why a historical claim is relevant.
- What similarities exist between claims.
- Which differences could materially affect the investigation.
- What historical evidence supports the analysis.
- Where conflicting or incomplete information exists.
- What additional investigation steps may be worth considering.

**The platform is designed as a human-in-the-loop decision-support system. AI assists the claims adjuster but never makes final coverage, liability, or settlement decisions.**

## 🎯 Problem Statement

Insurance claims handlers frequently investigate new claims without having an efficient way to discover and reuse organizational knowledge from previously resolved cases.

Traditional approaches create several challenges:

- Historical claims are distributed across different systems.
- Finding genuinely comparable cases is time-consuming.
- Semantic similarity alone can produce misleading results.
- Important policy exclusions and liability differences may be overlooked.
- Historical investigation evidence is difficult to trace.
- AI-generated explanations can introduce unsupported conclusions.

The objective is to transform historical claims data into an accessible, explainable, and searchable intelligence layer.

## 💡 Solution

Claims Knowledge Hub introduces an intelligent claims investigation workflow.

```text
New Insurance Claim
        |
        v
Claim Understanding
        |
        v
Structured Claim Extraction
        |
        v
Hybrid Historical Retrieval
        |
        v
Relevance Ranking & Reranking
        |
        v
Similarity / Difference Analysis
        |
        v
Evidence & Contradiction Validation
        |
        v
Investigation Recommendations
        |
        v
Claims Adjuster Review
```

The result is an evidence-backed claims intelligence experience rather than a conventional document-question-answering chatbot.

---

## ✨ Core Features

### 1. Intelligent Claim Understanding

Accept new insurance claims containing:

- Loss type and incident description.
- Date and location of loss.
- Vehicle or property information.
- Policy context.
- Damage descriptions.
- Supporting documents and evidence.

Extract and normalize important claim attributes into structured representations.

### 2. Historical Similar Claim Discovery

Retrieve relevant resolved claims using hybrid information retrieval.

Retrieval combines:

- Semantic vector search.
- Keyword-based retrieval (BM25).
- Structured metadata filtering.
- Multi-dimensional claim matching.
- Relevance reranking.

This helps discover claims that are contextually relevant rather than relying exclusively on textual similarity.

### 3. Multi-Dimensional Claim Comparison

Analyze historical claims across important dimensions:

| Dimension | Comparison |
|---|---|
| Incident | Accident circumstances and loss type |
| Damage | Type, severity, and affected components |
| Coverage | Policy context and exclusions |
| Liability | Responsibility and circumstances |
| Evidence | Documents, photographs, and investigation findings |
| Chronology | Incident and investigation timelines |
| Outcome | Historical resolution and settlement context |

The platform distinguishes genuinely comparable claims from superficial or misleading matches.

### 4. Evidence-Based Explanations

Every material AI-generated explanation should be grounded in traceable source information.

Evidence references can include:

- Historical claim identifiers.
- Investigation note identifiers.
- Policy document references.
- Supporting evidence identifiers.
- Relevant document excerpts.

Example:

> Historical Claim HC-102 demonstrates similar front-end vehicle damage and comparable accident circumstances. However, its policy context contains a different exclusion. Refer to investigation note IN-102 and policy document DOC-102.

### 5. Contradiction Detection

Identify situations where historical sources disagree.

Examples:

- Different incident dates across records.
- Conflicting damage descriptions.
- Inconsistent investigation findings.
- Missing policy information.
- Contradictory evidence references.

Conflicting information should be surfaced for human review rather than silently resolved by an LLM.

### 6. Investigation Recommendations

Generate evidence-backed suggestions for possible next investigation steps.

Examples:

- Request additional accident photographs.
- Verify policy coverage details.
- Review the incident chronology.
- Investigate conflicting witness statements.
- Obtain missing supporting documentation.

Recommendations are advisory and require adjuster review.

### 7. Uncertainty & No-Match Handling

The system must be capable of saying:

- No sufficiently comparable historical claims found.
- Historical evidence is incomplete.
- Retrieved claims contain important differences.
- Sources contain conflicting information.
- Additional investigation may be required.

The system should never force an answer when sufficient evidence is unavailable.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Claims Adjuster] --> B[Next.js Dashboard]
    B --> C[FastAPI Backend]
    C --> D[Authentication & RBAC]
    D --> E[LangGraph Orchestrator]

    E --> F[Claim Understanding]
    E --> G[Hybrid Retrieval]
    E --> H[Claim Comparison]
    E --> I[Evidence Validation]
    E --> J[Investigation Suggestions]

    F --> K[PostgreSQL]
    G --> L[Vector Search / BM25]
    H --> M[LLM Reasoning]
    I --> N[Evidence Store]
    J --> O[Human Review]

    K --> G
    L --> H
    N --> I
    O --> B
```

### Architecture Components

| Component | Responsibility |
|---|---|
| Frontend | Claims intelligence dashboard |
| API Layer | Claim ingestion and application APIs |
| LangGraph | Stateful AI workflow orchestration |
| Claim Understanding | Structured extraction and normalization |
| Hybrid Retrieval | Historical claim discovery |
| Comparison Engine | Similarity and difference analysis |
| Evidence Validation | Provenance and contradiction checks |
| PostgreSQL | Structured claims and metadata |
| Vector Database | Semantic retrieval |
| Document Storage | Supporting evidence and documents |
| LLM | Contextual analysis and structured generation |

*The architecture is an implementation proposal and can evolve as the platform develops.*

---

## 🧠 Agentic AI Workflow

The platform uses LangGraph to coordinate specialized processing stages.

Rather than introducing unnecessary independent agents, it uses a controlled workflow with explicit state transitions and conditional execution.

### Proposed Workflow Nodes

| Node | Responsibility |
|---|---|
| Claim Intake | Receive and validate new claim |
| Claim Analyzer | Extract structured claim attributes |
| Retrieval Engine | Discover historical claims |
| Relevance Evaluator | Evaluate retrieved candidates |
| Comparison Engine | Identify similarities and differences |
| Evidence Validator | Verify source references and contradictions |
| Investigation Planner | Suggest additional investigation steps |
| Response Generator | Generate structured intelligence output |

### Conditional Routing

```text
                    Claim Analysis
                          |
                          v
                   Historical Search
                          |
                          v
                  Retrieval Evaluation
                          |
             +------------+------------+
             |            |            |
          Strong        Weak         No Match
          Matches       Matches         |
             |            |             |
             v            v             v
        Comparison    Uncertainty    No-Match
             |         Analysis       Response
             v
       Evidence Validation
             |
       +-----+------+
       |            |
    Verified     Conflicting
       |            |
       v            v
 Investigation   Human Review
 Suggestions
```

---

## 🔍 Retrieval Strategy

Traditional vector search alone is insufficient for insurance claims intelligence.

Two claims may have nearly identical descriptions but completely different coverage conditions or liability circumstances.

The platform therefore adopts a hybrid retrieval strategy.

### Retrieval Pipeline

1. Extract structured claim attributes.
2. Apply authorization and metadata filters.
3. Retrieve candidates using semantic search.
4. Retrieve candidates using BM25.
5. Combine candidate rankings.
6. Rerank using contextual relevance.
7. Perform structured comparison.
8. Validate supporting evidence.

### Example Retrieval Dimensions

```json
{
  "loss_type": "vehicle_collision",
  "damage_category": "front_end_damage",
  "incident_context": "intersection_collision",
  "coverage_context": "active_policy",
  "liability_context": "under_investigation",
  "evidence_available": [
    "vehicle_photographs",
    "incident_report"
  ]
}
```

### Important Design Principle

**Retrieval relevance is not equivalent to claim outcome similarity.**

A highly similar historical claim must not automatically imply the same coverage decision or settlement outcome.

---

## 📊 Claim Intelligence Output

A typical analysis response should contain structured information.

```json
{
  "claim_id": "NEW-001",
  "retrieval_status": "matches_found",
  "historical_matches": [
    {
      "claim_id": "HC-102",
      "relevance": "high",
      "similarities": [
        "Comparable damage category",
        "Similar accident circumstances"
      ],
      "differences": [
        "Different policy exclusion"
      ],
      "evidence_references": [
        "IN-102",
        "DOC-102"
      ],
      "investigation_considerations": [
        "Verify applicable policy conditions"
      ]
    }
  ],
  "uncertainties": [
    "Liability requires further investigation"
  ],
  "human_review_required": true
}
```

*Example synthetic response schema.*

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| UI | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI |
| Agent Orchestration | LangGraph |
| LLM | Google Gemini |
| Embeddings | Configurable embedding models |
| Database | PostgreSQL |
| Vector Search | pgvector |
| Keyword Search | BM25 |
| Reranking | Cross-Encoder / LLM Reranker |
| Document Storage | S3-compatible storage |
| Authentication | JWT / RBAC |
| Deployment | Docker |
| Observability | OpenTelemetry, Langfuse |

Technology choices are modular and can be replaced as implementation requirements evolve.

---

## 📁 Project Structure

```text
claims-knowledge-hub/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   └── types/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │
│   │   ├── agents/
│   │   │   ├── claim_analyzer.py
│   │   │   ├── retrieval_agent.py
│   │   │   ├── comparison_agent.py
│   │   │   ├── evidence_validator.py
│   │   │   ├── investigation_planner.py
│   │   │   └── wording.py
│   │   │
│   │   ├── graph/
│   │   │   ├── state.py
│   │   │   ├── nodes.py
│   │   │   ├── edges.py
│   │   │   └── workflow.py
│   │   │
│   │   ├── retrieval/
│   │   ├── evaluation/
│   │   └── main.py
│   │
│   └── tests/
│
├── data/
│   ├── synthetic/
│   ├── claims/
│   └── evidence/
│
├── infrastructure/
│   ├── docker/
│   ├── postgres/
│   └── deployment/
│
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── security/
│   └── evaluation/
│
├── scripts/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🧪 Evaluation & Testing

The platform should be validated against multiple retrieval and reasoning scenarios.

### Essential Test Scenarios

| Scenario | Expected Behavior |
|---|---|
| Close Match | Retrieve and explain genuinely comparable claims |
| Misleading Near-Match | Highlight material policy or liability differences |
| No Match | Explicitly report insufficient comparable cases |
| Conflicting Evidence | Surface conflicting source information |
| Missing Evidence | Identify information gaps |
| Unauthorized Access | Prevent access to restricted claims |

### Evaluation Metrics

**Retrieval Quality**
- Precision@K
- Recall@K
- Mean Reciprocal Rank (MRR)
- Normalized Discounted Cumulative Gain (NDCG)

**AI Response Quality**
- Evidence grounding
- Citation accuracy
- Unsupported claim rate
- Similarity explanation accuracy
- Difference detection accuracy

**Operational Metrics**
- Retrieval latency
- End-to-end response time
- Token consumption
- Cost per analysis

---

## 🔐 Security & Responsible AI

Insurance claims data can contain sensitive customer and financial information.

The platform should incorporate security and responsible AI controls from the beginning.

### Security Controls

- Role-Based Access Control (RBAC).
- Authorization-aware retrieval.
- Data encryption in transit and at rest.
- Sensitive information masking.
- Secure document access.
- Audit logging.
- Environment-based secrets management.

### Responsible AI Principles

1. AI-generated insights must be grounded in retrieved evidence.
2. Historical facts must be separated from AI-generated suggestions.
3. Every material explanation must have traceable source references.
4. Conflicting evidence must be explicitly surfaced.
5. Uncertainty must be communicated.
6. Historical settlement patterns must not determine new claim settlements.
7. Final coverage, liability, and settlement decisions remain with authorized humans.

---

## 🗃️ Synthetic Dataset

The initial development environment can use fictional insurance claim records.

Suggested dataset:

- 8 fictional resolved historical claims.
- 2 fictional new claims.
- Different damage categories.
- Different liability circumstances.
- Different coverage exclusions.
- Different investigation findings.
- Different resolution outcomes.
- Supporting evidence identifiers.
- Conflicting evidence.
- At least one misleading near-match.

**All synthetic records must be clearly labelled as fictional. They must not be represented as actual customer or insurance company records.**

---

## 🚀 Getting Started

### Prerequisites

- Docker and Docker Compose, for the quick start
- Python 3.11+, Node.js 20.9+ and PostgreSQL with pgvector, to run the parts separately
- Google Gemini API key (optional: without one, the platform runs on built-in rules)

### Clone Repository

```bash
git clone https://github.com/NotHarshhaa/claims-knowledge-hub.git

cd claims-knowledge-hub
```

### Quick Start with Docker

```bash
cp .env.example .env

docker compose up --build
```

Open <http://localhost:3000> and sign in as `adjuster@example.test`, `supervisor@example.test` or `admin@example.test`. The password is `DEMO_USER_PASSWORD` in your `.env` file. Open claim **NEW-001** and run the analysis.

To run the backend and frontend separately, follow the steps below.

### Backend Setup

```bash
cd backend

python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate

pip install -r requirements.txt
```

### Configure Environment

Copy `.env.example` to `.env` in the project root. It works as it is. These are the settings you are most likely to change:

```env
# Or sqlite:///./claims.db to run without a database server
DATABASE_URL=postgresql://postgres:password@localhost:5432/claims_db

# "offline" uses built-in rules. "gemini" needs an API key.
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
```

`docker compose up -d db` starts a suitable PostgreSQL. Vectors are stored in the same database as the claims.

Never commit actual API keys or credentials.

### Run Backend

```bash
uvicorn app.main:app --reload
```

### Run Frontend

```bash
cd frontend

npm install

npm run dev
```

### Run Tests and Evaluation

```bash
cd backend

pip install -r requirements-dev.txt

pytest

python -m app.evaluation
```

More detail: [architecture](docs/architecture/README.md), [API](docs/api/README.md), [security](docs/security/README.md) and [evaluation](docs/evaluation/README.md).

---

## 🗺️ Roadmap

- [x] Problem definition and solution architecture
- [x] Initial technical stack selection
- [x] Synthetic claims dataset generation
- [x] Claim ingestion API
- [x] Structured claim extraction
- [x] PostgreSQL data model
- [x] Hybrid retrieval implementation
- [x] Historical claim reranking
- [x] Multi-dimensional comparison engine
- [x] Evidence provenance and validation
- [x] Contradiction detection
- [x] LangGraph workflow implementation
- [x] Investigation recommendation engine
- [x] Claims intelligence dashboard
- [x] Role-based access control
- [x] Retrieval and reasoning evaluation
- [x] Docker-based deployment
- [ ] Production observability

---

## 🎯 Project Vision

The long-term vision is to evolve Claims Knowledge Hub into a reusable insurance intelligence platform.

The architecture can be extended to support different insurance domains, including:

- 🚗 Auto Insurance
- 🏠 Property Insurance
- 🏥 Health Insurance
- 🏢 Commercial Insurance
- 🚚 Cargo and Transportation Insurance

Domain-specific schemas, policy rules, evidence models, and retrieval strategies can be introduced without redesigning the entire platform.

---

## 🤝 Contributing

Contributions, feature suggestions, bug reports, and architectural discussions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Add appropriate tests.
5. Submit a pull request.

---

## ⚖️ Disclaimer

Claims Knowledge Hub is an AI-assisted research and decision-support project.

It does not provide insurance coverage determinations, legal advice, liability decisions, or settlement approvals.

All final claim decisions must be made by authorized human professionals.

Unless explicitly stated otherwise, example records and demonstration data are synthetic.

---

## 👨‍💻 Author

**Harshhaa Vardhan Reddy**

AI Engineer | Generative AI | Agentic Systems | RAG | MLOps | Platform Engineering

GitHub: [@NotHarshhaa](https://github.com/NotHarshhaa)

---

<p align="center">
  <strong>Building trustworthy AI systems for real-world insurance intelligence.</strong>
</p>

<p align="center">
  ⭐ Star this repository if you find the project interesting!
</p>
