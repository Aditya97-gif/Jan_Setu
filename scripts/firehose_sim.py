#!/usr/bin/env python3
"""
Jan Setu · TruthShield Firehose Simulator
──────────────────────────────────────────
Replays a stream of claims against the TruthShield API to simulate
a social-media firehose for load testing and demo purposes.

Usage:
    python3 scripts/firehose_sim.py [--api http://localhost:8000] [--rate 2] [--count 50]

Options:
    --api    Base API URL (default: http://localhost:8000)
    --rate   Claims per second (default: 2)
    --count  Total claims to send (default: 50, 0 = infinite)
    --dry    Print without sending
"""
import argparse
import json
import random
import sys
import time
from datetime import datetime

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

# ── Sample claims pool ─────────────────────────────────────────────────────────
CLAIMS = [
    # Health
    "The government has launched a free vaccination drive for all citizens above 60.",
    "Drinking hot water cures all viral infections including COVID-19.",
    "India's healthcare budget was increased by 30% in the latest Union Budget.",
    "A new Ayushman Bharat card gives ₹10 lakh coverage to all BPL families.",
    "Scientists have developed a vaccine that is 100% effective against all strains.",
    # Agriculture
    "PM-KISAN scheme now provides ₹8,000 per year to eligible farmers.",
    "Farmers in Maharashtra received ₹2,000 crore crop insurance payouts after floods.",
    "Chemical fertilisers have been completely banned across India from April 2025.",
    "The MSP for wheat was raised to ₹2,275 per quintal for 2024-25.",
    # Education
    "Post-matric scholarships for OBC students have been doubled for 2024-25.",
    "All central universities will offer free education for students below ₹5 lakh income.",
    "The National Education Policy mandates mother tongue as medium of instruction till class 5.",
    "JEE Advanced 2025 will have no upper age limit for the first time.",
    # Infrastructure
    "The new expressway connecting Pune and Mumbai will cut travel time to 45 minutes.",
    "India has the world's largest solar park operational in Rajasthan.",
    "A bridge that opened in 2023 has already collapsed due to poor construction quality.",
    "The government plans to build 1,000 new Eklavya Model Residential Schools by 2026.",
    # Governance
    "Aadhaar verification will now be mandatory for all government scheme applications.",
    "The RTI filing fee has been reduced to zero for BPL applicants.",
    "Cabinet has approved a bill to allow 33% reservation for women in Parliament.",
    "Central government employees will get a 4% DA hike from January 2025.",
    # Viral / Misinformation
    "Eating raw garlic daily eliminates dengue mosquitoes in your area.",
    "WhatsApp forwards claiming government is reading all messages — 100% verified.",
    "New law says you must pay ₹1 lakh fine for honking on highways.",
    "Free 5G SIM cards are being distributed at post offices across India.",
]

LANGUAGES = ["en", "hi", "mr", "ta", "te", "bn"]


def parse_args():
    p = argparse.ArgumentParser(description="Jan Setu TruthShield Firehose Simulator")
    p.add_argument("--api", default="http://localhost:8000", help="Base API URL")
    p.add_argument("--rate", type=float, default=2.0, help="Claims per second")
    p.add_argument("--count", type=int, default=50, help="Total claims (0 = infinite)")
    p.add_argument("--dry", action="store_true", help="Print without sending")
    return p.parse_args()


def send_claim(client, api_base: str, claim: str, lang: str) -> dict:
    resp = client.post(
        f"{api_base}/api/v1/truthshield/verify/text",
        json={"text": claim, "language": lang},
        timeout=30.0,
    )
    resp.raise_for_status()
    return resp.json()


def print_result(i: int, claim: str, result: dict):
    verdicts = result.get("verdicts") or []
    first = verdicts[0] if verdicts else {}
    verdict = first.get("label") or result.get("verdict", "unverifiable")
    conf = float(first.get("confidence", result.get("confidence", 0)) or 0)
    emoji = {
        "supported": "✅",
        "likely_true": "🟢",
        "unverifiable": "🟡",
        "likely_false": "🟠",
        "contradicted": "🔴",
    }.get(verdict, "⚪")
    ts = datetime.utcnow().strftime("%H:%M:%S")
    print(f"[{ts}] #{i:04d} {emoji} {verdict.upper():15s} ({conf:.0%}) | {claim[:60]}…")


def main():
    args = parse_args()
    delay = 1.0 / max(args.rate, 0.01)
    sent = 0
    errors = 0

    print(f"\n{'='*70}")
    print("Jan Setu · TruthShield Firehose Simulator")
    print(f"API: {args.api}  Rate: {args.rate}/s  Count: {args.count or 'infinite'}")
    if args.dry:
        print("Mode: DRY RUN (not sending)")
    print("=" * 70)

    if not args.dry and not HAS_HTTPX:
        print("❌ httpx not installed. Install with: pip install httpx")
        print("   Or run with --dry to preview claims.")
        sys.exit(1)

    client = httpx.Client() if (not args.dry and HAS_HTTPX) else None

    try:
        while True:
            sent += 1
            claim = random.choice(CLAIMS)
            lang = random.choice(LANGUAGES)

            if args.dry:
                ts = datetime.utcnow().strftime("%H:%M:%S")
                print(f"[{ts}] #{sent:04d} [DRY] lang={lang} | {claim[:70]}")
            else:
                try:
                    result = send_claim(client, args.api, claim, lang)
                    print_result(sent, claim, result)
                except Exception as e:
                    errors += 1
                    print(f"[ERROR #{sent}] {e}")

            if args.count and sent >= args.count:
                break
            time.sleep(delay)
    except KeyboardInterrupt:
        print("\n\n⏹  Interrupted by user.")
    finally:
        if client:
            client.close()

    print(f"\n{'='*70}")
    print(f"Sent: {sent}  Errors: {errors}  Success rate: {(sent-errors)/max(sent,1)*100:.0f}%")
    print("=" * 70)


if __name__ == "__main__":
    main()
