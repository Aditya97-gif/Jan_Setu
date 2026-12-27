# Jan Setu — API Reference

> Auto-generated from OpenAPI. Run: `curl http://localhost:8000/openapi.json`

## Base URL
`http://localhost:8000/api/v1`

## Auth
Bearer JWT token in `Authorization: Bearer <token>` header.
Anonymous access allowed for: GET endpoints, report submission, dashboard, feed.

---

## Health
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Overall service health (DB, Redis, MinIO) |
| GET | `/` | API root / version |

---

## PolicyLens
| Method | Path | Description |
|--------|------|-------------|
| POST | `/policylens/documents` | Upload/ingest document |
| GET | `/policylens/documents/{id}` | Document metadata + status |
| GET | `/policylens/documents/{id}/explainer` | Plain-language explainer |
| GET | `/policylens/documents/{id}/audio` | TTS audio |
| POST | `/policylens/documents/{id}/ask` | RAG Q&A |
| GET | `/policylens/documents/{id}/eligibility/questions` | Eligibility questionnaire |
| POST | `/policylens/documents/{id}/eligibility/evaluate` | Evaluate eligibility |
| GET | `/policylens/documents/{id}/diff` | Change diff vs previous version |
| GET | `/policylens/search` | Full-text search |
| POST | `/policylens/subscriptions` | Subscribe to alerts |

---

## FixMyCity
| Method | Path | Description |
|--------|------|-------------|
| POST | `/fixmycity/reports` | Submit civic issue report |
| GET | `/fixmycity/tickets/{id}` | Get ticket (public, PII removed) |
| GET | `/fixmycity/tickets` | List/filter tickets |
| POST | `/fixmycity/tickets/{id}/vote` | Add "me too" vote |
| POST | `/fixmycity/tickets/{id}/status` | Officer: update status |
| POST | `/fixmycity/tickets/{id}/confirm` | Citizen: confirm/reopen |
| GET | `/fixmycity/officer/queue` | Officer's priority queue |
| GET | `/fixmycity/dashboard/summary` | Public KPIs |
| GET | `/fixmycity/dashboard/leaderboard` | Dept performance |
| GET | `/fixmycity/dashboard/heatmap` | GeoJSON heatmap |
| GET | `/fixmycity/export.csv` | Open data export |

---

## ServiceBot
| Method | Path | Description |
|--------|------|-------------|
| GET | `/servicebot/catalog` | List available services |
| POST | `/servicebot/profile` | Create/update citizen profile |
| POST | `/servicebot/profile/documents` | Upload to vault |
| POST | `/servicebot/runs` | Start a run (requires consent) |
| GET | `/servicebot/runs/{id}` | Run status + steps |
| GET | `/servicebot/runs/{id}/stream` | SSE live feed |
| POST | `/servicebot/runs/{id}/gates/{gate_id}` | Human gate response |
| POST | `/servicebot/runs/{id}/cancel` | Cancel run |
| GET | `/servicebot/runs/{id}/receipt` | Get receipt |
| POST | `/servicebot/runs/{id}/replay` | Dry-run replay |
| GET | `/servicebot/runs/{id}/status-check` | Portal status re-check |

---

## TruthShield
| Method | Path | Description |
|--------|------|-------------|
| POST | `/truthshield/check` | Submit claim/URL/media |
| GET | `/truthshield/check/{id}` | Full check results |
| POST | `/truthshield/media/analyze` | Media forensics |
| GET | `/truthshield/media/{id}/report` | Forensic report |
| POST | `/truthshield/stream/ingest` | Batch post ingest |
| GET | `/truthshield/stream/live` | SSE prioritised feed |
| GET | `/truthshield/claims/{id}/provenance` | Propagation timeline |
| GET | `/truthshield/claims/{id}/graph` | Provenance graph |
| POST | `/truthshield/verdicts/{id}/review` | Moderator review |
| GET | `/truthshield/feed` | Public verified facts |
| GET | `/truthshield/metrics` | Accuracy + throughput |

