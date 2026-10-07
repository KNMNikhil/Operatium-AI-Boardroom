# Architecture

Operatium is a three-part system: a React single-page app, a FastAPI backend, and a
LangGraph orchestrator that drives the AI executives.

```
React (Vite) ──HTTP/WebSocket──▶ FastAPI ──▶ LangGraph meeting graph ──▶ Ollama / OpenRouter
                                    │                │
                                    │                └──▶ RAG retrieval (pgvector)
                                    └──▶ Supabase (Postgres) · Redis (cache, arq queue)
```

## Frontend (`frontend/`)
- React 19 + TypeScript, bundled by Vite.
- The "office" is a **2D animated SVG** (`src/assets/OFFICE-FINAL.svg`, rendered by
  `src/components/AnimatedOfficeSVG.tsx`). There is no 3D scene.
- `src/services/api.ts` wraps the REST API; meeting progress streams over a WebSocket.
- `src/store` holds client state; `src/pages` contains the new-startup and workspace pages.

## Backend (`backend/app/`)
| Module | Responsibility |
| --- | --- |
| `main.py` | FastAPI app, CORS, request logging, rate limiting, health/metrics |
| `api/routes/startups.py` | Startup CRUD and AI industry classification |
| `api/routes/meetings.py` | Create/resume/end meetings, follow-ups, pivot, report, WebSocket stream |
| `api/routes/knowledge.py` | Manage RAG documents (add, bulk import, delete, reindex) |
| `orchestrator/graph.py` | LangGraph pipeline: analysis → debate → decision → report |
| `orchestrator/state.py` | Typed `MeetingState` shared between graph nodes |
| `agents/` | Base executive plus one module per role (CEO, CTO, PM, ...) |
| `db/vector_store.py` | Chunking, Gemini embeddings, pgvector search, role-aware retrieval |
| `db/models.py` | Pydantic request/response models |
| `cache.py` | Redis read-through cache that degrades gracefully when Redis is down |
| `worker.py` | arq worker that runs long meetings off the request path |

## Meeting flow
1. The client creates a meeting; the API stores it and enqueues work (or runs inline).
2. **Analysis** – each selected executive reads the pitch plus role-specific RAG context.
3. **Debate** – executives respond to one another; Shark Tank, Investor Lens and Red Team
   modes change the system prompts.
4. **Decision** – the CEO synthesises a verdict and score.
5. **Report** – a structured report is generated and can be exported as PDF.
Every token is streamed to the browser over the WebSocket as it is produced.

## LLM routing
Ollama (`qwen2.5:1.5b`) is the primary engine. If it is unavailable or times out, calls
fall back to OpenRouter. See the README for model configuration.
