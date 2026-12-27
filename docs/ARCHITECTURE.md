# Jan Setu — Architecture

## Overview

Jan Setu is a four-module civic platform bridging citizens and government using AI, multimodal processing, and browser automation.

```
                     ┌──────────────────────────────────────────┐
                     │  Web PWA  (Next.js 14, App Router, i18n)  │
                     │  citizen | officer | public | admin views  │
                     └─────────────────┬────────────────────────┘
                                       │ REST + SSE
                     ┌─────────────────▼────────────────────────┐
                     │    API Gateway  (FastAPI 0.115, Python 3.11) │
                     │    /api/v1/{policylens,fixmycity,         │
                     │             servicebot,truthshield}       │
                     │    auth · rate-limit · audit-log · i18n  │
                     └──┬────────┬──────────┬────────┬──────────┘
                        │        │          │        │
             ┌──────────▼─┐ ┌───▼─────┐ ┌─▼───────┐ ┌▼──────────┐
             │ PolicyLens │ │FixMyCity│ │ServiceBot│ │TruthShield│
             │  pipeline  │ │pipeline │ │ browser  │ │ forensics │
             └─────┬──────┘ └────┬────┘ └────┬─────┘ └─────┬─────┘
                   │             │            │              │
      ┌────────────▼─────────────▼────────────▼──────────────▼──────────┐
      │              Shared Platform (packages/platform/)                │
      │  LLMGateway · RAG+Citations · Translation · STT/TTS · OCR      │
      │  Vision · Geo · Notify · Audit                                  │
      └──────────┬───────────────┬──────────────┬─────────────┬─────────┘
                 │               │              │             │
          PostgreSQL 16      Redis 7         MinIO        Playwright
          + PostGIS           (queue,       (media,       workers
          + pgvector          streams,      PDFs,        (browser
                              cache)        audio)       sandbox)
```

## Module Summary

| Module | Port | Purpose |
|--------|------|---------|
| FastAPI (api) | 8000 | Central gateway for all modules |
| Next.js (web) | 3000 | PWA frontend |
| Mock Portal | 8080 | Legacy government portal simulator |
| PostgreSQL | 5432 | Primary DB with PostGIS + pgvector |
| Redis | 6379 | Task queue, cache, streams |
| MinIO | 9000/9001 | S3-compatible media/document storage |

## Key Design Principles

1. **Mock-first**: every external dependency has a mock adapter; real providers activated via `.env`
2. **Human-in-the-loop**: ServiceBot never submits without user confirmation; TruthShield never labels without evidence
3. **Citation-grounded**: every LLM claim must reference a verifiable source chunk or be flagged `unverified`
4. **Immutable audit**: SHA-256 hash-chained audit log for all state changes
5. **Privacy by design**: PII minimised, encrypted at rest (Fernet), face blurring on public images
6. **Offline-capable**: Next.js PWA with background sync for FixMyCity reports

## Data Flow: PolicyLens

```
Upload PDF/URL/Text
       ↓
 OCR (Tesseract / LLM-vision)
       ↓
 Clause-aware chunker → pgvector embeddings
       ↓
 LLM structured extraction (JSON schema)
       ↓
 Citation verifier (every claim checked against source)
       ↓
 Persona rewrite (citizen / small_business)
       ↓
 Translation (13 languages) with glossary + back-check
       ↓
 TTS audio generation → MinIO
       ↓
 Eligibility rule compilation → interactive Q&A
```

## Data Flow: ServiceBot

```
User selects service → consent captured
       ↓
 Profile Vault maps user data → portal fields
       ↓
 Playwright browser opens portal
       ↓
 LLM perceives DOM (accessibility tree + screenshot)
       ↓
 Action loop: goto / click / type / select / upload
       ↓
 Obstacle handler: CAPTCHA → human gate (SSE)
       ↓
 Review screen → user confirms (audit logged)
       ↓
 Submit → receipt extracted → stored in MinIO
```

