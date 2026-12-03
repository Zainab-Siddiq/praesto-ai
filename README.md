# 🚨 Praesto AI

**AI-powered emergency response & relief coordination platform.**

Praesto AI turns a person's raw, panicked emergency message into structured, verified
information — then helps coordinators match the right resources and volunteers to each
case, with a human always approving the final action.

> ⚠️ **Disclaimer:** Praesto AI is decision-support and coordination software. It is **not**
> a replacement for professional emergency services, and **not** an autonomous dispatch or
> medical-diagnosis system. In a real emergency, always contact local emergency services.

---

## The Problem

In an emergency, information is messy, scattered, and slow. A frightened person types a few
unclear lines; coordinators are buried under unstructured requests; and matching available
help to real need is manual and error-prone. Minutes lost to confusion cost lives.

## The Solution

Praesto AI connects the person in trouble to organized help through **one reliable workflow**:

```
Citizen reports  ->  AI understands  ->  Safety check  ->  Case created
   ->  Coordinator receives  ->  Resources + Volunteers suggested
      ->  Human approves  ->  Timeline tracks
```

AI does the language-heavy work (understanding messy input, summarizing). Deterministic code
handles everything that must be exact and auditable: safety triggers, authorization,
inventory math, and database state.

---

## ✨ Key Features

### 🆘 Module A — Citizen Emergency Assistant
- Text (or voice) emergency reporting
- AI extraction of structured facts (category, people affected, risk indicators)
- Deterministic **safety rules** that flag critical conditions (not left to AI mood)
- Immediate, reviewed emergency guidance for high-risk cases
- Missing-information detection — unknown facts stay **unknown**, never guessed
- Consent-based location sharing
- Auto-generated emergency summary for a fast responder handoff

### 🧭 Module B — Relief Coordination Center
- Central dashboard of all incoming cases (Critical / High / Pending / Active)
- AI **priority recommendation with reasons** — reviewed by a human coordinator
- Resource inventory + smart matching that **never over-allocates** stock
- Volunteer records + skill / availability / distance matching
- **Human approval required** for every assignment — AI only recommends
- Map-based incident context and a full, timestamped case timeline

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React + Vite + Tailwind CSS + Axios |
| Backend | Python 3.11 + FastAPI + Pydantic + SQLAlchemy |
| AI | Groq API (structured JSON output) |
| Orchestration | LangGraph (stateful workflow + conditional routing) |
| Database | PostgreSQL (Supabase / Neon) |
| Maps | Leaflet + OpenStreetMap |
| Deployment | Frontend → Vercel · Backend → Render · DB → Supabase/Neon |

---

## 📁 Project Structure

```
praesto-ai/
├── frontend/          # React + Vite app (citizen + coordinator UIs)
├── backend/           # FastAPI app
│   └── app/
│       ├── agents/        # LangGraph AI agents
│       ├── rules/         # deterministic safety & priority rules
│       ├── workflows/     # LangGraph emergency workflow
│       ├── api/           # API routers
│       ├── models/        # SQLAlchemy models
│       ├── schemas/       # Pydantic request/response contracts
│       └── database/      # DB connection & session
├── data/
│   └── seed/          # resources.json, volunteers.json, facilities.json
├── docs/              # architecture.md, API.md, SAFETY.md
├── README.md
└── .gitignore
```

---

## 👥 Team & Responsibilities (layer-based)

| Member | Role | Owns |
|---|---|---|
| **M1** | Backend & Data | FastAPI, PostgreSQL, models, API contracts, endpoints, roles, deployment |
| **M2** | AI / Agents | LangGraph workflow, all agents, prompts, safety rules, Groq integration |
| **M3** | Citizen Frontend | Emergency input, guidance, summary, consent, location & map (citizen) |
| **M4** | Coordinator Frontend | Dashboard, requests, resources, volunteers, approval, timeline |

---

## 🔄 Development Workflow

Work is done **one phase at a time**, not in parallel:

1. **Phase 1 — Backend** (M1 → M2): build and finish the full backend, push to GitHub.
2. **Phase 2 — Frontend** (M3 → M4): build the UIs against the finished backend.
3. **Phase 3 — Integration & Deploy**: end-to-end test, then deploy.

**Branching**
- `main` — stable, protected (no direct pushes)
- `dev` — daily integration branch
- `backend`, `ai`, `frontend-citizen`, `frontend-coordinator` — per-member work branches

**Rule:** never push directly to `main`. Merge into `dev` via pull request, then `dev` → `main`.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11, Node.js 18+, Git
- A Groq API key and a PostgreSQL database URL (Supabase or Neon, free tier)

### 1. Clone
```bash
git clone https://github.com/<username>/praesto-ai.git
cd praesto-ai
```

### 2. Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Backend runs at `http://localhost:8000` — check `http://localhost:8000/health`.

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

### 4. Environment variables

`backend/.env`
```
GROQ_API_KEY=your_key_here
DATABASE_URL=your_database_url
FRONTEND_URL=http://localhost:5173
MAP_PROVIDER=openstreetmap
```

`frontend/.env`
```
VITE_API_URL=http://localhost:8000
```
> Never commit real keys. A `.env.example` with empty values is committed instead.

---

## 📡 API

Full contracts live in [`docs/API.md`](docs/API.md). Example:

```http
POST /api/emergency/analyze
Request:  { "message": "There is a fire and two people are trapped", "location": null }
Response: { "category": "fire", "priority": "critical",
            "facts": { "people_affected": 2, "people_trapped": true },
            "risk_indicators": ["active_fire", "people_trapped"],
            "missing_information": ["location"],
            "immediate_action_required": true }
```

---

## 🛡️ Safety & Privacy

The AI must **never**:
- Diagnose a disease or injury, or tell a user they are definitely safe
- Autonomously dispatch emergency services or promise an ambulance / hospital bed
- Invent resources, people, locations, or emergency numbers
- Assign a volunteer without authorization, or override a coordinator

Core guarantees:
- Location and case sharing require **explicit user consent**
- Every assignment requires **human approval**
- Unknown information stays unknown — never fabricated
- Secrets stay on the backend; every important action is logged to the case timeline
- Demo data is clearly fictional / simulated

---


## 📄 License

Built for educational / hackathon purposes. See `LICENSE` for details.
