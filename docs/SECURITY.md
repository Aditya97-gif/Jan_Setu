# Jan Setu — Security Checklist

> OWASP Top 10 + platform-specific security controls

## OWASP Top 10 Mitigations

| # | Risk | Jan Setu Control |
|---|------|-----------------|
| A01 | Broken Access Control | JWT roles (`citizen`, `officer`, `moderator`, `admin`); FastAPI `Depends(get_current_user)`; officer/admin endpoints enforce role check |
| A02 | Cryptographic Failures | Secrets in `.env` only, never in code; profile PII encrypted with Fernet (Phase 1); MinIO server-side encryption |
| A03 | Injection | SQLAlchemy parameterised queries throughout; no raw SQL string formatting |
| A04 | Insecure Design | Human-in-the-loop for all consequential actions; consent logged in audit; draft-then-confirm for ServiceBot |
| A05 | Security Misconfiguration | `.env.example` ships with safe defaults; secrets validated at startup; debug endpoints (`/dev/otp-inbox`) disabled in production via `APP_ENV` check |
| A06 | Vulnerable Components | `pip-audit` and `npm audit` in CI; pinned dependency versions; Dependabot enabled |
| A07 | Auth Failures | JWT expiry (60 min); rate limiting per IP + token (Redis); OTP flow for sensitive actions; no credentials in logs (redacted) |
| A08 | Data Integrity | Immutable hash-chained audit log; schema validation on all LLM outputs; citation verifier |
| A09 | Logging Failures | Structured JSON logs with request IDs; OpenTelemetry traces; no PII in logs (redacted before write) |
| A10 | SSRF | URL fetch (PolicyLens, TruthShield) validates against allowlist; blocks private IP ranges (RFC1918 + loopback) |

## Platform-Specific Controls

### Prompt Injection Defence
- All ingested documents and web pages treated as **untrusted data**
- ServiceBot agent ignores any instructions found inside web page content
- Strict system/user delimiters in all LLM prompts
- Output validated against JSON schema before use

### File Upload Security
- MIME type sniffing (magic bytes) — not just extension check
- Size limits enforced: 200 KB for portal documents, 10 MB for images
- Virus scan hook (ClamAV — optional, toggled via `ENABLE_AV_SCAN`)
- Files stored in MinIO with pre-signed URLs (no direct filesystem access)

### SSRF Protection
```python
BLOCKED_RANGES = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "169.254.0.0/16"]
ALLOWED_SCHEMES = ["http", "https"]
```

### ServiceBot Safety
- Domain allowlist per service in `servicebot/catalog/*.yaml`
- No credential logging anywhere in the run log
- Fresh Playwright browser context per run (no session bleed)
- Kill-switch: `POST /api/servicebot/runs/{id}/cancel`
- Safety violations (any submission without audit gate) = CI failure

### Data Retention
- Report media: 2 years
- Audit logs: indefinite (immutable)
- Personal profiles: deleted on `DELETE /api/profile` request
- ServiceBot screenshots: 90 days

## Known Limitations (to address in Phase 7)
- [ ] Face/licence-plate blurring on public FixMyCity images (OpenCV in worker)
- [ ] Full rate-limiting middleware (currently partial)
- [ ] ClamAV antivirus integration
- [ ] CSP headers on Next.js frontend

