"""
Jan Setu · PolicyLens — Eligibility Engine
────────────────────────────────────────────
Compiles JSON eligibility rules and evaluates citizen answers.

Supported operators: eq, ne, lt, lte, gt, gte, in, not_in, exists, regex
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class RuleCondition:
    field: str
    operator: str
    value: Any
    label: Optional[str] = None  # human-readable field name


@dataclass
class EligibilityRule:
    rule_id: str
    name: str
    conditions: List[RuleCondition]
    logic: str = "AND"           # "AND" | "OR"
    disqualifying: bool = False  # If True, matching this rule = ineligible
    reason_pass: str = ""
    reason_fail: str = ""


@dataclass
class EvaluationResult:
    eligible: bool
    score: float                   # 0.0 – 1.0
    reasons: List[str] = field(default_factory=list)
    failed_rules: List[str] = field(default_factory=list)
    passed_rules: List[str] = field(default_factory=list)
    missing_fields: List[str] = field(default_factory=list)
    handoff_available: bool = False
    handoff_service: Optional[str] = None


# ── Operators ─────────────────────────────────────────────────────────

def _coerce(val: Any, reference: Any) -> Any:
    """Try to coerce val to the same type as reference."""
    try:
        if isinstance(reference, (int, float)):
            return type(reference)(val)
        if isinstance(reference, bool):
            if isinstance(val, str):
                return val.lower() in ("true", "yes", "1")
            return bool(val)
        return val
    except (ValueError, TypeError):
        return val


_OPS = {
    "eq":      lambda a, b: a == _coerce(b, a),
    "ne":      lambda a, b: a != _coerce(b, a),
    "lt":      lambda a, b: float(a) < float(b),
    "lte":     lambda a, b: float(a) <= float(b),
    "gt":      lambda a, b: float(a) > float(b),
    "gte":     lambda a, b: float(a) >= float(b),
    "in":      lambda a, b: a in (b if isinstance(b, (list, tuple, set)) else [b]),
    "not_in":  lambda a, b: a not in (b if isinstance(b, (list, tuple, set)) else [b]),
    "exists":  lambda a, b: (a is not None and a != "") == bool(b),
    "regex":   lambda a, b: bool(re.search(str(b), str(a))),
    "between": lambda a, b: float(b[0]) <= float(a) <= float(b[1]),
}


_FIELD_ALIASES = {
    "annual_income": ("income", "yearly_income", "family_income"),
    "income": ("annual_income", "yearly_income", "family_income"),
}


def _eval_condition(cond: RuleCondition, answers: Dict[str, Any]) -> tuple[bool, bool]:
    """
    Returns (result: bool, field_missing: bool).
    field_missing=True when the answer field isn't present (can't evaluate).
    """
    value = answers.get(cond.field)
    if value is None:
        for alias in _FIELD_ALIASES.get(cond.field, ()):
            if alias in answers and answers[alias] is not None:
                value = answers[alias]
                break
    if value is None and cond.operator != "exists":
        return False, True
    op_fn = _OPS.get(cond.operator)
    if op_fn is None:
        return False, False
    try:
        return op_fn(value, cond.value), False
    except Exception:
        return False, False


# ── Compiler ──────────────────────────────────────────────────────────

def compile_rules(rules_json: list) -> List[EligibilityRule]:
    """
    Compile raw JSON rule definitions into EligibilityRule objects.

    JSON schema per rule::

        {
            "rule_id": "age_limit",
            "name": "Age limit",
            "logic": "AND",
            "disqualifying": false,
            "reason_pass": "Age is within range",
            "reason_fail": "Must be between 18 and 60",
            "conditions": [
                {"field": "age", "operator": "gte", "value": 18, "label": "Age"},
                {"field": "age", "operator": "lte", "value": 60}
            ]
        }
    """
    compiled: List[EligibilityRule] = []
    for raw in rules_json:
        conditions = [
            RuleCondition(
                field=c["field"],
                operator=c["operator"],
                value=c["value"],
                label=c.get("label"),
            )
            for c in raw.get("conditions", [])
        ]
        compiled.append(
            EligibilityRule(
                rule_id=raw.get("rule_id", "unknown"),
                name=raw.get("name", ""),
                conditions=conditions,
                logic=raw.get("logic", "AND").upper(),
                disqualifying=raw.get("disqualifying", False),
                reason_pass=raw.get("reason_pass", ""),
                reason_fail=raw.get("reason_fail", ""),
            )
        )
    return compiled


# ── Evaluator ─────────────────────────────────────────────────────────

def evaluate(
    rules: List[EligibilityRule],
    answers: Dict[str, Any],
    handoff_service: Optional[str] = None,
) -> EvaluationResult:
    """
    Evaluate compiled rules against citizen-provided answers.

    Returns a structured result with eligible flag, score, reasons.
    """
    if not rules:
        return EvaluationResult(
            eligible=True,
            score=1.0,
            reasons=["No eligibility restrictions specified"],
            failed_rules=[],
            passed_rules=[],
            missing_fields=[],
            handoff_available=handoff_service is not None,
            handoff_service=handoff_service,
        )

    passed: List[str] = []
    failed: List[str] = []
    reasons: List[str] = []
    missing: List[str] = []
    total_weight = max(len(rules), 1)
    disqualified = False

    for rule in rules:
        condition_results = []
        rule_missing: List[str] = []

        for cond in rule.conditions:
            result, is_missing = _eval_condition(cond, answers)
            if is_missing:
                rule_missing.append(cond.label or cond.field)
            condition_results.append(result)

        missing.extend(rule_missing)

        if rule.logic == "OR":
            rule_pass = any(condition_results) if condition_results else False
        else:  # AND (default)
            rule_pass = all(condition_results) if condition_results else False

        if rule.disqualifying:
            # disqualifying=True means this is a hard requirement.
            # If the rule FAILS → applicant is disqualified.
            if rule_pass:
                passed.append(rule.rule_id)
                if rule.reason_pass:
                    reasons.append(rule.reason_pass)
            else:
                disqualified = True
                failed.append(rule.rule_id)
                if rule.reason_fail:
                    reasons.append(rule.reason_fail)
        else:
            if rule_pass:
                passed.append(rule.rule_id)
                if rule.reason_pass:
                    reasons.append(rule.reason_pass)
            else:
                failed.append(rule.rule_id)
                if rule.reason_fail:
                    reasons.append(rule.reason_fail)

    score = len(passed) / total_weight if not disqualified else 0.0
    eligible = not disqualified and len(failed) == 0 and score >= 1.0

    return EvaluationResult(
        eligible=eligible,
        score=round(score, 3),
        reasons=reasons,
        failed_rules=failed,
        passed_rules=passed,
        missing_fields=list(set(missing)),
        handoff_available=eligible and handoff_service is not None,
        handoff_service=handoff_service if eligible else None,
    )

