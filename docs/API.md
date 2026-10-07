# API reference

Base URL: `http://localhost:8000`. Interactive docs are served at `/docs` (Swagger) and
`/redoc`. Write endpoints are rate limited (20/min).

## Service
| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | Welcome message |
| GET | `/api/health` | Health check for load balancers |
| GET | `/api/metrics` | Basic runtime metrics |

## Startups — `/api/startups`
| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/startups` | Create a startup (`name`, `description`, `industry`, `executives`) |
| POST | `/api/startups/classify` | Predict primary/secondary/tertiary industry from a description |
| GET | `/api/startups` | List startups (`page`, `limit`; cached 60 s) |
| GET | `/api/startups/{id}` | Get one startup |
| PATCH | `/api/startups/{id}/stage` | Set stage via `?stage=` (idea, research, validation, mvp, testing, launch, scaling) |
| DELETE | `/api/startups/{id}` | Delete a startup |

## Meetings — `/api/meetings`
| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/meetings` | Start a meeting for a startup |
| GET | `/api/meetings/{id}` | Fetch a meeting with its messages |
| POST | `/api/meetings/{id}/followup` | Ask the board a follow-up question |
| POST | `/api/meetings/{id}/report` | Generate the final report |
| POST | `/api/meetings/{id}/end` | End the meeting |
| POST | `/api/meetings/{id}/pivot` | Run the pivot protocol |
| WS | `/api/meetings/ws/{id}` | Stream executive messages in real time |

## Knowledge base — `/api/knowledge`
| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/knowledge/roles` | Executive roles that can be targeted |
| GET | `/api/knowledge/sources` | Indexed sources with chunk counts |
| POST | `/api/knowledge/add` | Add documents (text or PDF) |
| POST | `/api/knowledge/bulk-import` | Import many documents at once |
| DELETE | `/api/knowledge/delete/{source}` | Remove a source |
| POST | `/api/knowledge/reindex/{source}` | Re-embed a source |

## Example
```bash
curl -X POST http://localhost:8000/api/startups/classify \
  -H 'Content-Type: application/json' \
  -d '{"description": "AI budgeting app for teenagers with gamification"}'
```
