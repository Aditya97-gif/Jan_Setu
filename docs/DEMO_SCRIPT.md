# Jan Setu — Demo Script (~7 minutes)

> Run `make dev-all` first. Open http://localhost:3000 in your browser.

---

## Scene 1: PolicyLens — Asha's Voice Story (2 min)

**Persona:** Asha (rural, Bengali, family income ₹3.5L)

1. Open **http://localhost:3000/policylens**
2. Show the language switcher — select **বাংলা (Bengali)**
3. Upload `data/seed/policylens/scheme_scholarship_2026.json` (or paste the text)
4. Watch the explainer card appear:
   - Summary in Bengali
   - Rights section with "view source clause" button (shows highlighted PDF page)
   - Press 🎙️ **Listen** — audio plays with word highlighting
5. Click **Check Eligibility** → answer 3 voice questions:
   - Income: ₹3.5 lakh → **"আপনি এই যোজনার জন্য যোগ্য"** (Eligible!)
6. Point out the citation: *"Section 3(a) — verified"*
7. Click **Apply with ServiceBot →**

---

## Scene 2: ServiceBot — Agent Fills the Form (2 min)

**Persona:** Asha continues

1. ServiceBot screen opens at **http://localhost:3000/services**
2. Profile pre-filled from Asha's vault — show mapping
3. Press **Start Agent** — live view opens (SSE stream of steps)
4. Watch the agent:
   - Navigate to mock portal → fill personal details
   - Handle dependent dropdown (state → district → block)
   - **CAPTCHA appears** → agent pauses → shows human gate dialog
   - Demonstrate: type the CAPTCHA in the gate box → agent continues
5. Review screen appears — show every field filled with screenshots
6. User clicks **Confirm & Submit** → receipt `SCH-2026-XXXXXXXX` returned
7. Highlight: audit log shows `consent_confirmed` event

---

## Scene 3: FixMyCity — Meera's Water Leak (1.5 min)

**Persona:** Meera (ward resident)

1. Open **http://localhost:3000/report**
2. Upload a sample photo (any JPEG)
3. GPS auto-detected (mock: Ward 5 coordinates)
4. Submit → within **<5 seconds** ticket appears:
   - Category: **Water Leak** · Severity: **Critical (91/100)**
   - Risk factors: near school, standing water
   - Routed to: Water Board · SLA: **12 hours**
5. Open **http://localhost:3000/dashboard** (public, no login)
   - Show the heatmap updating
   - Show Water Board on the leaderboard
6. Time-accelerate SLA: `SLA_ACCELERATION=10` in `.env` → **auto-escalation fires on leaderboard**

---

## Scene 4: TruthShield — Viral Claim Debunked (1.5 min)

**Persona:** Priya (journalist)

1. Open **http://localhost:3000/verify**
2. Paste claim: *"The PM Scholarship Scheme has been cancelled effective October 2026"*
3. Click **Verify** → verdict card appears:
   - 🔴 **Refuted** — Confidence 94%
   - Evidence 1: PolicyLens/seed-001 — *"Scheme valid until March 2028"*
   - Evidence 2: PIB Fact Check — *"Claim rated FALSE"*
4. Upload the doctored screenshot from `data/seed/truthshield/`
   - Forensics: 🟡 **Likely Manipulated** (ELA: 82%, pHash reverse match: flood photo from 2024)
   - Heatmap overlay shows manipulation regions
5. Show propagation graph: 12,400 shares, origin Oct 14
6. Click **Share Correction Card** — generates Bengali correction card

---

## Scene 5: Metrics Close (30 sec)

Open **http://localhost:3000/admin** →

- Audit log: all 4 actions logged with hash chain
- LLM quality: all citations verified, 0 unverified claims
- Agent success rate: 3/3 services, 0 safety violations
- TruthShield throughput: 52 posts/sec
- `make eval-policylens` → prints EVALS.md report

---

## Useful URLs

| URL | What it shows |
|-----|--------------|
| http://localhost:3000 | Jan Setu home |
| http://localhost:3000/policylens | PolicyLens upload + explainer |
| http://localhost:3000/report | FixMyCity 3-tap report |
| http://localhost:3000/services | ServiceBot service picker |
| http://localhost:3000/verify | TruthShield check |
| http://localhost:3000/dashboard | Public accountability dashboard |
| http://localhost:3000/queue | Officer queue (requires login) |
| http://localhost:8000/docs | FastAPI Swagger UI |
| http://localhost:8000/health | Health check |
| http://localhost:8080 | Mock Legacy Portal |
| http://localhost:8080/dev/otp-inbox | Dev OTP inbox |
| http://localhost:9001 | MinIO console |

