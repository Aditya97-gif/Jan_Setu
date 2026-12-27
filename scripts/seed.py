#!/usr/bin/env python3
"""
Jan Setu · Seed Script
─────────────────────────
Loads demo data into the API.
Run inside Docker: docker compose exec api python3 scripts/seed.py
Or locally (needs API running): python3 scripts/seed.py
"""
import asyncio
import json
import os
import sys
from pathlib import Path

BASE = Path(__file__).parent.parent
API = os.environ.get("API_URL", "http://localhost:8000")


def _extract_policy_text(data: dict) -> str:
    text = data.get("content") or data.get("text") or ""
    if text:
        return text
    parts = [
        str(data.get("title", "")),
        str(data.get("issuing_authority", "")),
        str(data.get("summary_plain", "")),
    ]
    for r in data.get("rights", []):
        if isinstance(r, dict) and r.get("text"):
            parts.append(r["text"])
    for b in data.get("benefits", []):
        if isinstance(b, dict) and b.get("text"):
            parts.append(b["text"])
    return "\n\n".join(p for p in parts if p)


async def seed():
    try:
        import httpx
    except ImportError:
        print("httpx not installed — pip install httpx")
        sys.exit(1)

    async with httpx.AsyncClient(base_url=API, timeout=30) as client:
        # 1. Health check
        try:
            r = await client.get("/health")
            print(f"✅ API health: {r.status_code} {r.json().get('status', '')}")
        except Exception as e:
            print(f"❌ API not reachable at {API}: {e}")
            sys.exit(1)

        # 2. Seed PolicyLens documents
        pl_dir = BASE / "data" / "seed" / "policylens"
        if pl_dir.exists():
            for f in sorted(pl_dir.glob("*.json")):
                try:
                    data = json.loads(f.read_text())
                    text = _extract_policy_text(data)
                    if not text.strip():
                        continue
                    r = await client.post(
                        "/api/v1/policylens/documents",
                        data={
                            "text": text[:5000],
                            "language": data.get("language", "en"),
                            "doc_type": data.get("document_type", data.get("doc_type", "scheme")),
                        },
                    )
                    print(f"  📄 PolicyLens: {f.name} → {r.status_code}")
                except Exception as e:
                    print(f"  ⚠️  PolicyLens: {f.name} → {e}")

        # 3. Seed FixMyCity tickets
        fmc_dir = BASE / "data" / "seed" / "fixmycity"
        if fmc_dir.exists():
            for f in sorted(fmc_dir.glob("*.json")):
                try:
                    records = json.loads(f.read_text())
                    if isinstance(records, list):
                        for rec in records[:5]:
                            r = await client.post(
                                "/api/v1/fixmycity/reports",
                                data={
                                    "description": rec.get("description", f"Civic report: {rec.get('category', 'issue')}"),
                                    "category": rec.get("category", "other"),
                                    "lat": str(rec.get("lat", 12.9716)),
                                    "lon": str(rec.get("lon", 77.5946)),
                                },
                            )
                            print(f"  🏙️  FixMyCity: {rec.get('category')} → {r.status_code}")
                except Exception as e:
                    print(f"  ⚠️  FixMyCity: {e}")

        # 4. Seed TruthShield claims
        ts_dir = BASE / "data" / "seed" / "truthshield"
        if ts_dir.exists():
            for f in sorted(ts_dir.glob("*.json")):
                try:
                    claims = json.loads(f.read_text())
                    if isinstance(claims, list):
                        for c in claims[:4]:
                            r = await client.post(
                                "/api/v1/truthshield/verify/text",
                                json={"text": c.get("text", ""), "language": c.get("lang", "en")},
                            )
                            print(f"  🛡️  TruthShield: {c.get('id', 'claim')} → {r.status_code}")
                except Exception as e:
                    print(f"  ⚠️  TruthShield: {e}")

        print("\n✅ Seed complete!")
        print("   Web:    http://localhost:3000")
        print("   API:    http://localhost:8000/api/docs")
        print("   Portal: http://localhost:5050")


if __name__ == "__main__":
    asyncio.run(seed())
