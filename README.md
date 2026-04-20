# Smart Vegan/Vegetarian Recipe Assistant

A full-stack portfolio demo showcasing modern web development, Spring Boot microservices, and multi-agent AI using LangChain + LangGraph.

## Use Case

A conversational AI assistant that helps users discover quick, healthy vegan and vegetarian recipes. Users describe what ingredients they have, dietary goals, or meal type — the AI agent network researches, plans, and responds with recipes, nutrition info, meal plans, and shopping lists.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend                              │
│              Angular 19 · TypeScript · SCSS                  │
│         Chat UI  |  Recipe Cards  |  Meal Plan View         │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST / SSE
┌──────────────────────────▼──────────────────────────────────┐
│                   Spring Boot Backend                        │
│            REST API  |  Session Management                   │
│         Routes chat messages → AI Agent Service             │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP (FastAPI)
┌──────────────────────────▼──────────────────────────────────┐
│              Python AI Agent Service                         │
│                  LangChain + LangGraph                       │
│                                                              │
│   ┌─────────────────────────────────────────────────────┐   │
│   │              SupervisorAgent (LangGraph)             │   │
│   │      Routes tasks to specialized sub-agents         │   │
│   └──────┬──────────┬──────────┬───────────┬────────────┘   │
│          │          │          │           │                 │
│   ┌──────▼──┐ ┌─────▼──┐ ┌────▼───┐ ┌─────▼──────┐        │
│   │ Recipe  │ │Nutritn │ │Meal    │ │Shopping    │        │
│   │ Agent   │ │ Agent  │ │Planner │ │List Agent  │        │
│   └─────────┘ └────────┘ └────────┘ └────────────┘        │
└─────────────────────────────────────────────────────────────┘
                           │
                    Claude / OpenAI API
```

## Tech Stack

| Layer        | Technology                           |
|--------------|--------------------------------------|
| Frontend     | Angular 19, TypeScript, SCSS         |
| Backend      | Java 21, Spring Boot 3.x, Maven      |
| AI Agents    | Python 3.11, LangChain, LangGraph    |
| LLM          | Anthropic Claude (claude-sonnet-4-6) |
| Agent Comm   | LangGraph StateGraph, HTTP           |

## Project Structure

```
ShitalPatilPortfolioDemo/
├── README.md               ← You are here
├── frontend-ng/            ← Angular 19 chat + recipe UI (TypeScript/SCSS)
├── backend/                ← Spring Boot REST API
└── ai-agents/              ← Python LangChain + LangGraph agents
```

## Run Locally

### Prerequisites

| Tool    | Version | Purpose |
|---------|---------|---------|
| Java    | 21+     | Spring Boot backend |
| Maven   | 3.9+    | Backend build tool |
| Python  | 3.11+   | AI agent service |
| Node.js | 18+     | Angular dev server |

### 1 — Environment Variables

```bash
cp .env.example .env
```

Open `.env` and set at minimum:

```env
ANTHROPIC_API_KEY=sk-ant-api03-...    # get from console.anthropic.com
AGENT_INTERNAL_API_KEY=<random-hex>   # openssl rand -hex 32
MODEL_NAME=claude-sonnet-4-6
AGENT_SERVICE_URL=http://localhost:8000
FRONTEND_ORIGIN=http://localhost:4200
ALLOWED_ORIGINS=http://localhost:8080
ENV=development
```

### 2 — Start AI Agents (port 8000)

```bash
cd ai-agents
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Load env vars then start
export $(grep -v '^#' ../.env | xargs)
uvicorn main:app --reload --port 8000
```

Verify: http://localhost:8000/health

### 3 — Start Backend (port 8080)

In a new terminal:

```bash
cd backend

# Load env vars then start
export $(grep -v '^#' .env | xargs) 2>/dev/null || \
  export $(grep -v '^#' ../.env | xargs)

mvn spring-boot:run
```

Verify: http://localhost:8080/api/health

### 4 — Start Frontend (port 4200)

In a new terminal:

```bash
cd frontend-ng
npm install
npx ng serve
```

Open http://localhost:4200 in your browser.

The Angular dev server proxies `/api/*` requests to the backend at `http://localhost:8080` automatically via `proxy.conf.json`.

### Start Order Summary

```
ai-agents (8000) → backend (8080) → frontend-ng (4200)
```

The backend must be able to reach the agent service, so always start ai-agents first.

---

### One-Command Start

```bash
./run-local.sh
```

Starts all three services in the correct order, waits for each health check, and stops everything on `Ctrl+C`.

---

### Docker Compose (alternative)

Runs all three services with one command:

```bash
cp .env.example .env   # fill in ANTHROPIC_API_KEY + AGENT_INTERNAL_API_KEY
docker compose up --build
```

Services will be available at the same ports (4200, 8080, 8000).

> **Note:** The frontend Docker image builds the Angular app with `ng build` and serves it via nginx with `/api/*` proxied to the backend container.

---

## Deploy to Azure

See [DEPLOY.md](DEPLOY.md) for full step-by-step instructions. Two paths are available:

- **Option A (recommended):** `azd up` — one command provisions all Azure resources and deploys all three services using the pre-built Bicep templates in `infra/`
- **Option B:** Manual Azure CLI commands for each service

| Service   | Azure Target                          |
|-----------|---------------------------------------|
| Frontend  | Azure Static Web Apps                 |
| Backend   | Azure App Service (Java 21)           |
| AI Agents | Azure Container Apps (internal-only)  |

---

## Quick Start Reference

See individual README files in each folder:
- [Frontend Setup](frontend-ng/README.md)
- [Backend Setup](backend/README.md)
- [AI Agents Setup](ai-agents/README.md)

## Portfolio Highlights

- **Conversational AI** — multi-turn chat with context memory
- **Multi-Agent Architecture** — LangGraph StateGraph with agent-to-agent routing
- **Specialized Agents** — each agent has a distinct role and tool set
- **Spring Boot API** — clean REST endpoints, session handling, SSE streaming
- **Angular Frontend** — standalone components, lazy-loaded routes, signal-based state
