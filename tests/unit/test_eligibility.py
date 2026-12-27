"""
Jan Setu · Unit Tests — PolicyLens Eligibility Engine
======================================================
Run with:
    python3 -m pytest tests/unit/test_eligibility.py -v
No external dependencies required.
"""
import sys
from pathlib import Path

# Ensure project root on path so packages/ is importable
ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

import pytest
from packages.policylens.eligibility import compile_rules, evaluate


# ── Fixtures ──────────────────────────────────────────────────────────────────

SCHOLARSHIP_RULES = [
    {
        "rule_id": "income",
        "name": "Income ≤ ₹8 lakh",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "Income within limit",
        "reason_fail": "Income exceeds ₹8,00,000",
        "conditions": [{"field": "annual_income", "operator": "lte", "value": 800000}],
    },
    {
        "rule_id": "age",
        "name": "Age ≤ 25",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "Age within limit",
        "reason_fail": "Age exceeds 25",
        "conditions": [{"field": "age", "operator": "lte", "value": 25}],
    },
    {
        "rule_id": "category",
        "name": "Reserved Category",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "Valid category",
        "reason_fail": "Must be SC/ST/OBC/EWS",
        "conditions": [
            {"field": "category", "operator": "in", "value": ["SC", "ST", "OBC", "EWS"]}
        ],
    },
]


@pytest.fixture
def rules():
    return compile_rules(SCHOLARSHIP_RULES)


# ── Basic eligibility ──────────────────────────────────────────────────────────

def test_fully_eligible(rules):
    result = evaluate(rules, {"annual_income": 500000, "age": 22, "category": "OBC"})
    assert result.eligible is True
    assert result.score > 0.5


def test_income_too_high(rules):
    result = evaluate(rules, {"annual_income": 1200000, "age": 22, "category": "SC"})
    assert result.eligible is False
    assert any("income" in r.lower() or "8,00,000" in r or "8L" in r.lower()
               for r in result.reasons)


def test_age_too_high(rules):
    result = evaluate(rules, {"annual_income": 500000, "age": 28, "category": "ST"})
    assert result.eligible is False


def test_wrong_category(rules):
    result = evaluate(rules, {"annual_income": 500000, "age": 22, "category": "General"})
    assert result.eligible is False


def test_boundary_income_exactly_at_limit(rules):
    # lte: exactly 800000 should PASS
    result = evaluate(rules, {"annual_income": 800000, "age": 25, "category": "SC"})
    assert result.eligible is True


def test_boundary_income_one_over_limit(rules):
    result = evaluate(rules, {"annual_income": 800001, "age": 25, "category": "SC"})
    assert result.eligible is False


def test_boundary_age_exactly_at_limit(rules):
    result = evaluate(rules, {"annual_income": 500000, "age": 25, "category": "EWS"})
    assert result.eligible is True


def test_multiple_failures(rules):
    result = evaluate(rules, {"annual_income": 1500000, "age": 30, "category": "General"})
    assert result.eligible is False
    assert len(result.failed_rules) >= 2


# ── Missing fields ─────────────────────────────────────────────────────────────

def test_missing_field_returns_incomplete(rules):
    result = evaluate(rules, {"age": 22})   # no income, no category
    assert result.eligible is False
    assert len(result.missing_fields) >= 1


def test_empty_answers(rules):
    result = evaluate(rules, {})
    assert result.eligible is False


# ── Operator coverage ──────────────────────────────────────────────────────────

def test_operator_lt():
    r = compile_rules([{
        "rule_id": "x",
        "name": "x < 10",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "ok",
        "reason_fail": "fail",
        "conditions": [{"field": "x", "operator": "lt", "value": 10}],
    }])
    assert evaluate(r, {"x": 9}).eligible is True
    assert evaluate(r, {"x": 10}).eligible is False


def test_operator_gt():
    r = compile_rules([{
        "rule_id": "x",
        "name": "x > 5",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "ok",
        "reason_fail": "fail",
        "conditions": [{"field": "x", "operator": "gt", "value": 5}],
    }])
    assert evaluate(r, {"x": 6}).eligible is True
    assert evaluate(r, {"x": 5}).eligible is False


def test_operator_between():
    r = compile_rules([{
        "rule_id": "x",
        "name": "18 ≤ x ≤ 60",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "ok",
        "reason_fail": "fail",
        "conditions": [{"field": "x", "operator": "between", "value": [18, 60]}],
    }])
    assert evaluate(r, {"x": 30}).eligible is True
    assert evaluate(r, {"x": 17}).eligible is False
    assert evaluate(r, {"x": 61}).eligible is False
    assert evaluate(r, {"x": 18}).eligible is True   # boundary inclusive
    assert evaluate(r, {"x": 60}).eligible is True


def test_operator_not_in():
    r = compile_rules([{
        "rule_id": "x",
        "name": "x not in banned",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "ok",
        "reason_fail": "fail",
        "conditions": [{"field": "x", "operator": "not_in", "value": ["banned1", "banned2"]}],
    }])
    assert evaluate(r, {"x": "ok"}).eligible is True
    assert evaluate(r, {"x": "banned1"}).eligible is False


def test_operator_exists():
    r = compile_rules([{
        "rule_id": "x",
        "name": "x must exist",
        "logic": "AND",
        "disqualifying": True,
        "reason_pass": "ok",
        "reason_fail": "fail",
        "conditions": [{"field": "x", "operator": "exists", "value": True}],
    }])
    assert evaluate(r, {"x": "anything"}).eligible is True
    assert evaluate(r, {}).eligible is False


# ── compile_rules idempotency ──────────────────────────────────────────────────

def test_compile_rules_returns_list(rules):
    assert isinstance(rules, list)
    assert len(rules) == 3


def test_empty_rules():
    r = compile_rules([])
    result = evaluate(r, {"foo": "bar"})
    # With no rules, should be trivially eligible
    assert result.eligible is True
