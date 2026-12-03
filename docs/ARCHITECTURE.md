# Architecture

A React single-page app talks to a FastAPI backend, which runs meetings as a LangGraph graph.

```
React (Vite) ──HTTP / WebSocket──▶ FastAPI ──▶ meeting graph ──▶ Ollama ──(fallback)──▶ OpenRouter
                                     │              │
                                     │              ├──▶ retrieval: Gemini embeddings + pgvector
                                     │              └──▶ DuckDuckGo (Growth & Marketing)
                                     ├──▶ Supabase (Postgres)
                                     └──▶ Redis (optional cache)
```

## Frontend (`frontend/src/`)

The URL carries only a meeting id. Everything shown on screen is loaded from the server, so reloading or sharing the address on the same machine opens the same meeting.

| Path | Responsibility |
| --- | --- |
| `pages/` | Boardroom, new startup form, workspace, report |
| `hooks/useBoardMeeting.ts` | Loads a meeting, runs it if unfinished, sends follow-ups |
| `store/useMeetingStore.ts` | Timeline, live message, phase and report |
| `services/` | REST client and one-socket-per-exchange WebSocket |
| `components/AnimatedOfficeSVG.tsx` | The 2D office artwork and its animations |
| `components/report/` | Report layout and rich text |

## Backend (`backend/app/`)

| Module | Responsibility |
| --- | --- |
| `main.py` | App setup, CORS, request logging, error responses, health check |
| `api/routes/` | Startups, meetings and knowledge endpoints |
| `orchestrator/graph.py` | Analysis and debate stages, follow-ups, meeting memory |
| `orchestrator/report.py` | Report prompt, generation and persistence |
| `orchestrator/report_parser.py` | Turns the model's Markdown report into structured fields |
| `agents/` | Shared executive behaviour and one prompt per role |
| `llm.py` | Ollama with the optional OpenRouter fallback |
| `db/queries.py` | Small shared database helpers |
| `db/vector_store.py` | Chunking, embeddings and role-aware retrieval |
| `cache.py` | Redis read-through cache, skipped when `REDIS_URL` is empty |
| `tasks.py` | Keeps references to background tasks and logs their failures |

## Meeting flow

1. The client creates a meeting and opens its WebSocket.
2. **Analysis.** Each selected executive reads the pitch plus retrieved context.
3. **Debate.** The CEO, CTO, Product Manager and Investor respond to the others, and the CEO closes.
4. The meeting is marked completed. Meeting memory is stored and a report is drafted in the background.
5. **Follow-ups.** The CEO answers questions using the recent history.
6. **Report.** Asking for it returns the draft, or writes a new one if messages were added since.

Every message is saved as soon as it is spoken. If the connection drops, the next run skips the executives who already spoke.

## Database

`backend/schema.sql` creates `startups`, `meetings`, `meeting_messages`, `decisions`, `reports` and `knowledge_base`, plus the vector search function. Row level security is enabled with no public policies, so only the server's `service_role` key can read or write.
