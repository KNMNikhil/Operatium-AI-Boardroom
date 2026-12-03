# API reference

Base URL: `http://localhost:8000`. Interactive docs are served at `/docs` and `/redoc`.

Endpoints are rate limited per client address. Errors use `{"detail": "..."}`, with 503 when a required setting is missing.

## Service

| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | Welcome message |
| GET | `/api/health` | Status, version and whether Redis is connected |

## Startups

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/startups` | Create a startup (`name`, `description`, `industry`, `executives`) |
| POST | `/api/startups/classify` | Suggest up to three industries for a `description`. Returns 503 if the model cannot |
| GET | `/api/startups` | List startups, newest first (`page`, `limit` up to 100) |
| GET | `/api/startups/{id}` | A startup with its `meetings`, `decisions` and `reports` |
| PATCH | `/api/startups/{id}/stage` | Set `?stage=` to idea, research, validation, mvp, testing, launch or scaling |
| DELETE | `/api/startups/{id}` | Delete a startup, its meetings, reports and stored memory |

## Meetings

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/meetings` | Create a meeting (`startup_id`, `meeting_type`, `executives`, optional `updates`) |
| GET | `/api/meetings/{id}` | A meeting with its `startup`, `messages` and latest `report` |
| POST | `/api/meetings/{id}/report` | Return the report, writing a new one if the discussion has moved on. 409 if nothing was said |
| POST | `/api/meetings/{id}/end` | Mark the meeting completed |
| POST | `/api/meetings/{id}/pivot` | Rework the idea. Returns the new `startup_id`, `meeting_id` and `name` |
| WS | `/api/meetings/ws/{id}` | Run a meeting or ask a follow-up |

`meeting_type` is `full_board`, or a comma separated list of `shark_tank` and `investor_lens`. `updates` is appended to the startup description.

## Meeting WebSocket

Open one socket per exchange and send a single JSON message:

| Message | Effect |
| --- | --- |
| `{}` | Start the meeting, or resume an interrupted one |
| `{"followup_question": "..."}` | Ask a question (up to 3,000 characters) |

The server streams events and then closes the socket:

| Event | Fields |
| --- | --- |
| `stage_change` | `stage`: analysis, debate or followup |
| `speaking` | `executive`, `stage` |
| `token` | `executive`, `stage`, `token` |
| `message_complete` | `executive`, `stage` |
| `meeting_complete` | none |
| `error` | `data`: a message that can be shown to the user |

Earlier messages are not replayed. Read them with `GET /api/meetings/{id}`.

## Knowledge base

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/knowledge/roles` | Roles a document can target |
| GET | `/api/knowledge/sources` | Indexed sources with chunk counts |
| POST | `/api/knowledge/add` | Index `texts` for a `role` (`source`, `tags`, `doc_type`, `startup_id` optional) |
| POST | `/api/knowledge/bulk-import` | Upload a PDF, Markdown or text file up to 10 MB |
| DELETE | `/api/knowledge/delete/{source}` | Remove a source |
| POST | `/api/knowledge/reindex/{source}` | Replace a source with new `texts` |

## Example

```bash
curl -X POST http://localhost:8000/api/startups/classify -H 'Content-Type: application/json' -d '{"description": "AI budgeting app for teenagers with gamification"}'
```
