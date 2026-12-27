# Jan Setu — Architecture Decisions Log

> One line per decision. Date | Decision | Rationale

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-11-02 | App name "Jan Setu" ("People's Bridge" in Hindi) instead of "Civic Pulse" | More resonant, bilingual-friendly brand for an Indian civic platform |
| 2026-11-02 | LLM provider defaults to `mock` | Zero-API-key demo requirement from spec §0 |
| 2026-11-02 | Using `pgvector/pgvector:pg16` Docker image (includes PostGIS via init SQL) | Combines pgvector + PostGIS in one image; init.sql adds postgis separately |
| 2026-11-02 | Celery with Redis broker for async tasks (not ARQ) | More mature, wider ecosystem; spec allowed either |
| 2026-11-02 | Mock portal built with Flask (not FastAPI) | Gives a distinct "old-fashioned portal" feel; server-rendered HTML, sessions, no JSON API |
| 2026-11-02 | Profiles are stored with Pydantic, encrypted-at-rest flag deferred to Phase 1 | Scope: Phase 0 scaffold. Fernet encryption wired in Phase 1 |
| 2026-11-02 | Audit log uses SHA-256 hash-chaining (not full blockchain) | Simple, auditable, fast; meets spec requirement for tamper evidence |
| 2026-11-02 | Translation back-check returns 0.92 in mock mode (always passes) | Deterministic tests; real check wired when real provider is configured |
| 2026-11-02 | ServiceBot consent gate enforced at API level (not just UI) | Safety requirement §0 rule 5: no submission without human-in-the-loop event in audit log |
| 2026-11-02 | Haversine distance used for duplicate detection (not PostGIS ST_DWithin) | Works in unit tests without DB; PostGIS version wired in Phase 3 integration |
| 2026-11-02 | TruthShield: never labels media as "fake" alone; ensemble label is bucketed | Spec §10.3B: uncertainty must always be shown; hard "fake" label is prohibited |
| 2026-11-02 | E2E tests deferred to Phase 6 (integration) | Playwright needs running services; unit + integration cover Phase 0 exit criteria |

| 2026-12-27 | Use the Next.js same-origin /backend proxy and bundle the font and illustration locally | Browsers can reach the API through the website without a second host or external fonts |
| 2026-12-27 | Use PostgreSQL for the public report list, counts, officer queue and export | Reports and status updates survive container restarts |
| 2026-12-27 | Run make test in a separate Compose project with temporary PostgreSQL and Redis | Test submissions stay out of the local dashboard |
| 2026-12-27 | Keep the existing demo providers and label simulated results | No real government application or payment occurs |
