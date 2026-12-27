#!/usr/bin/env python3
"""
Jan Setu · PolicyLens Eligibility Eval Runner
─────────────────────────────────────────────
Runs all eligibility_cases.json test cases against the engine.
Outputs pass/fail per case and updates docs/EVALS.md.

The seed cases file uses a compact format (no inline rules — the
eval runner applies a shared rule-set that mirrors seed-001):

    {
      "id": "ec-001",
      "doc_id": "seed-001",
      "answers": {"income": 350000, "age": 20, "category": "OBC", "state": "Maharashtra"},
      "expected_result": "eligible",
      "reason": "..."
    }

Usage:
    python3 evals/policylens/run_eval.py
    docker compose exec api python3 evals/policylens/run_eval.py
"""
import json
import sys
from datetime import datetime
from pathlib import Path

# Ensure packages on path
ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

from packages.policylens.eligibility import compile_rules, evaluate

# ── Shared rule-set for seed-001 (Post-Matric Scholarship) ────────────────────
SEED_001_RULES = [
    {
        "rule_id": "income_limit",
        "name": "Annual Family Income ≤ ₹8 lakh",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "Income within limit",
        "reason_fail": "Annual family income exceeds ₹8,00,000",
        "conditions": [
            {"field": "income", "operator": "lte", "value": 800000}
        ],
    },
    {
        "rule_id": "age_limit",
        "name": "Age ≤ 25 years",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "Age within limit",
        "reason_fail": "Applicant must be 25 years old or younger",
        "conditions": [
            {"field": "age", "operator": "lte", "value": 25}
        ],
    },
    {
        "rule_id": "category",
        "name": "Reserved Category",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "Eligible category",
        "reason_fail": "Must belong to SC / ST / OBC / EWS category",
        "conditions": [
            {"field": "category", "operator": "in", "value": ["SC", "ST", "OBC", "EWS"]}
        ],
    },
]

# Map doc_id → rules (extend as more seed docs are added)
DOC_RULES = {
    "seed-001": SEED_001_RULES,
}


def run_evals():
    cases_path = ROOT / "evals" / "policylens" / "eligibility_cases.json"
    if not cases_path.exists():
        print(f"❌ Cases file not found: {cases_path}")
        sys.exit(1)

    cases = json.loads(cases_path.read_text())
    passed = 0
    failed = 0
    results = []

    print(f"\n{'='*60}")
    print("Jan Setu · PolicyLens Eligibility Eval Suite")
    print(f"Cases: {len(cases)}")
    print("=" * 60)

    for case in cases:
        # Support both inline rules and doc_id-based lookup
        raw_rules = case.get("rules") or DOC_RULES.get(case.get("doc_id", ""), [])
        if not raw_rules:
            print(f"\n⚠️  [{case['id']}] No rules found — skipping")
            continue

        compiled = compile_rules(raw_rules)
        result = evaluate(compiled, case["answers"])

        # expected_result: "eligible" | "not_eligible"
        # expected_eligible: True | False
        raw_expected = case.get("expected_result") or ("eligible" if case.get("expected_eligible") else "not_eligible")
        expected_bool = raw_expected == "eligible"
        ok = result.eligible == expected_bool
        status = "PASS" if ok else "FAIL"
        emoji = "✅" if ok else "❌"

        label = case.get("name") or case.get("id", "?")
        print(f"\n{emoji} [{status}] {label}")
        print(f"   Eligible: {result.eligible}  (expected: {expected_bool})  Score: {result.score:.2f}")
        if case.get("reason"):
            print(f"   Case note: {case['reason']}")
        if result.reasons:
            print(f"   Reasons: {'; '.join(result.reasons[:2])}")
        if result.missing_fields:
            print(f"   Missing fields: {result.missing_fields}")

        if ok:
            passed += 1
        else:
            failed += 1
            print(f"   ⚠️  MISMATCH — expected {expected_bool}, got {result.eligible}")
            print(f"   Failed rules: {result.failed_rules}")

        results.append({
            "id": case.get("id", label),
            "name": label,
            "status": status,
            "eligible": result.eligible,
            "expected": expected_bool,
            "score": result.score,
            "reasons": result.reasons,
        })

    print(f"\n{'='*60}")
    print(f"Results: {passed}/{len(cases)} passed, {failed} failed")
    print("=" * 60)

    _write_evals_doc(results, passed, len(cases))

    return 0 if failed == 0 else 1


def _write_evals_doc(results, passed, total):
    evals_path = ROOT / "docs" / "EVALS.md"
    evals_path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    rows = "\n".join(
        f"| {r['id']} | {r['name']} | {r['status']} | {r['eligible']} | {r['expected']} | {r['score']:.2f} |"
        for r in results
    )

    md = f"""# Jan Setu · Evaluation Report

**Generated:** {now}  
**PolicyLens Eligibility Eval:** {passed}/{total} passed

## Eligibility Engine Cases

| ID | Test Case | Status | Got | Expected | Score |
|----|-----------|--------|-----|----------|-------|
{rows}

## Summary

- **Pass rate:** {passed/max(total, 1)*100:.0f}%
- **Engine:** `packages/policylens/eligibility.py`
- **Cases file:** `evals/policylens/eligibility_cases.json`

> All cases must pass for CI green status.
"""
    evals_path.write_text(md)
    print(f"\n📝 EVALS.md updated: {evals_path}")


if __name__ == "__main__":
    sys.exit(run_evals())
