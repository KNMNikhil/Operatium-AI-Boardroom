# Operatium: AI Boardroom

![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)
![React 19](https://img.shields.io/badge/React-19-blue.svg)
![Ollama](https://img.shields.io/badge/Ollama-local_inference-orange.svg)

![Operatium Boardroom](screenshot.png)

Operatium puts a startup idea in front of a board of AI executives. Each one analyses it from their own seat, a core group debates it, and you can question them before the CEO writes up a scored report with risks, decisions and next steps.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, meeting flow and model routing
- [API reference](docs/API.md): REST and WebSocket endpoints
- [Contributing](CONTRIBUTING.md): dev setup, tests and conventions
- [Evals](evals/README.md): offline checks of the report parser and mode prompts

## The board

| Executive | Looks at |
| --- | --- |
| CEO | Vision, market opportunity, final verdict |
| CTO | Feasibility, architecture, scaling |
| Product Manager | MVP scope, users, roadmap |
| Product Designer | User experience and friction |
| Growth & Marketing | Go-to-market and competitors, using a live web search |
| Finance & Operations | Revenue model, unit economics, runway |
| Investor & Risk Advisor | Market, regulatory and investment risk |

## Features

- **Live meeting** in an animated 2D office, streamed word by word. A dropped or reloaded session resumes where it stopped.
- **Follow-up questions** answered by the CEO using the meeting history.
- **Reports** with a validation score, scorecard, decisions, risks, kill criteria, interview playbook and burn estimate. Export as Markdown or save as PDF.
- **Meeting modes.** *Shark Tank* turns the board hostile, *Investor Lens* judges on return and market size, and *Red Team* adds a Devil's Advocate.
- **Pivot.** When an idea scores below 40, the CEO can rework it and open a new meeting.
- **Workspace** to reopen startups, start a new session with updates, and read past reports.
- **Industry suggestions** while you type, from keywords first and then the model.

## What leaves your machine

The default model runs locally through Ollama, but the app is not fully offline:

| Service | Used for | What is sent | Required |
| --- | --- | --- | --- |
| Supabase | Database | Startups, meetings, messages, reports | Yes |
| DuckDuckGo | Competitor search | Startup name, industry and the start of the description | Used by Growth & Marketing |
| Google Gemini | Embeddings for the knowledge base and meeting memory | Pitches, transcripts, uploaded documents | Only with `GOOGLE_API_KEY` |
| OpenRouter | Fallback model when Ollama fails | The full prompt | Only with `OPENROUTER_API_KEY` |

Leave the two optional keys empty if pitches must not reach those providers.

The API has no user accounts. Run it locally, or put authentication in front of it before exposing it.

## Requirements

- Python 3.10 or newer
- Node.js 20.19 or newer
- [Ollama](https://ollama.com)
- A [Supabase](https://supabase.com) project (the free tier is enough)

The default model, `qwen2.5:1.5b`, is about 1 GB and runs on a laptop CPU with 8 GB of RAM. A GPU or Apple Silicon makes meetings noticeably faster.

## Setup

### 1. Database

Create a Supabase project, open the SQL editor and run [`backend/schema.sql`](backend/schema.sql). The script is safe to run again after an update.

From the project's API settings, copy the project URL and the `service_role` key. That key bypasses row level security, so it belongs only in `backend/.env`.

### 2. Install

With Ollama installed and running:

```bash
./setup.sh
```

On Windows run `setup.bat`. Either script pulls the model, installs both apps and creates `backend/.env`.

To do it by hand:

```bash
ollama pull qwen2.5:1.5b
```

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

```bash
cd frontend
npm ci
```

### 3. Configure

Fill in `backend/.env`:

| Variable | Purpose | Default |
| --- | --- | --- |
| `SUPABASE_URL` | Project URL | required |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-side database key | required |
| `OLLAMA_BASE_URL` | Ollama server | `http://localhost:11434` |
| `OLLAMA_MODEL` | Local model | `qwen2.5:1.5b` |
| `OPENROUTER_API_KEY` | Enables the cloud fallback | empty |
| `OPENROUTER_MODEL` | Fallback model | `openai/gpt-oss-120b:free` |
| `GOOGLE_API_KEY` | Enables the knowledge base (`gemini-embedding-2`) | empty |
| `REDIS_URL` | Enables response caching | empty |
| `FRONTEND_URL` | Extra allowed CORS origin | `http://localhost:5173` |

The frontend needs no configuration for local use. See [frontend/README.md](frontend/README.md) to point it elsewhere.

### 4. Run

```bash
cd backend && source venv/bin/activate && uvicorn app.main:app --reload
```

```bash
cd frontend && npm run dev
```

Open http://localhost:5173. On Windows, `start_dev.ps1` starts both.

### Docker

```bash
docker compose up --build
```

This runs the frontend, backend and Redis. Ollama still runs on the host and the database is still your Supabase project, so complete steps 1 and 3 first.

## Knowledge base

With a Google key set, executives retrieve relevant passages before they speak. Put PDF, Markdown or text files in `rag_training_data/` at the project root, or list web pages in `rag_training_data/urls.txt`, then run:

```bash
cd backend && python scripts/ingest_rag_data.py
```

Documents can also be added through the [knowledge API](docs/API.md#knowledge-base). Only ingest material you have the right to use.

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest
```

```bash
python evals/run_evals.py
```

```bash
cd frontend && npm run lint && npm run build
```

The backend tests use an in-memory database and a stand-in model, so they need no keys or network.
