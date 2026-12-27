"""
Jan Setu · FixMyCity Pipeline
──────────────────────────────
Photo/audio civic issue reports, AI triage, routing, SLA management.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from packages.platform.vision import VisionAdapter
    from packages.platform.llm.gateway import LLMGateway
    from packages.platform.geo import haversine_km
    from packages.platform.notify import NotifyAdapter
except ImportError:
    import sys
    root = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root))
    from packages.platform.vision import VisionAdapter
    from packages.platform.llm.gateway import LLMGateway
    from packages.platform.geo import haversine_km
    from packages.platform.notify import NotifyAdapter


# Authority routing table (supplemented by data/routing/authority_map.json)
CATEGORY_AUTHORITY = {
    "pothole":        {"authority": "PWD",      "sla_hours": 72,  "priority_base": 60},
    "garbage":        {"authority": "BBMP",     "sla_hours": 24,  "priority_base": 50},
    "streetlight":    {"authority": "BESCOM",   "sla_hours": 48,  "priority_base": 40},
    "water_leakage":  {"authority": "BWSSB",    "sla_hours": 24,  "priority_base": 70},
    "encroachment":   {"authority": "BMP",      "sla_hours": 168, "priority_base": 30},
    "stray_animals":  {"authority": "BBMP",     "sla_hours": 48,  "priority_base": 35},
    "open_drain":     {"authority": "BBMP",     "sla_hours": 48,  "priority_base": 65},
    "noise":          {"authority": "Police",   "sla_hours": 12,  "priority_base": 45},
    "tree_hazard":    {"authority": "BBMP",     "sla_hours": 24,  "priority_base": 75},
    "other":          {"authority": "Municipal","sla_hours": 96,  "priority_base": 25},
}

# Deduplication radius in km
DEDUP_RADIUS_KM = 0.1  # 100 m


_llm: Optional[LLMGateway] = None
_vision: Optional[VisionAdapter] = None
_notify: Optional[NotifyAdapter] = None


def _get_llm() -> LLMGateway:
    global _llm
    if _llm is None:
        _llm = LLMGateway()
    return _llm


def _get_vision() -> VisionAdapter:
    global _vision
    if _vision is None:
        _vision = VisionAdapter()
    return _vision


def _get_notify() -> NotifyAdapter:
    global _notify
    if _notify is None:
        _notify = NotifyAdapter()
    return _notify


# ── Vision Classification ─────────────────────────────────────────────

async def classify_image(image_bytes: bytes) -> Dict[str, Any]:
    """
    Use vision model to classify the civic issue in an image.
    Returns: {category, confidence, description, severity_visual}
    """
    vision = _get_vision()
    return await vision.classify(image_bytes, task="civic_issue")


# ── Severity formula ──────────────────────────────────────────────────

def compute_severity(
    base_priority: int,
    visual_severity: float,          # 0–1 from vision model
    proximity_risk: float = 0.0,     # 0–1 (hospital, school nearby?)
    recurrence_count: int = 0,       # how many prior reports at same spot
    upvotes: int = 0,
) -> int:
    """
    Severity score 0–100 combining multiple signals.

    Formula:
        S = clamp(base + 20*visual + 15*proximity + 5*log2(1+recurrence) + 3*log2(1+upvotes), 0, 100)
    """
    s = (
        base_priority
        + 20 * visual_severity
        + 15 * proximity_risk
        + 5 * math.log2(1 + recurrence_count)
        + 3 * math.log2(1 + upvotes)
    )
    return max(0, min(100, round(s)))


# ── Routing ───────────────────────────────────────────────────────────

def route_ticket(
    category: str,
    lat: float,
    lon: float,
    ward_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Map issue category + location to the responsible authority.
    Returns: {authority, sla_hours, sla_deadline, ward_id}
    """
    routing = CATEGORY_AUTHORITY.get(category.lower(), CATEGORY_AUTHORITY["other"])
    sla_deadline = datetime.utcnow() + timedelta(hours=routing["sla_hours"])

    # Try to load ward from routing data
    resolved_ward = ward_id or _resolve_ward(lat, lon)

    return {
        "authority": routing["authority"],
        "sla_hours": routing["sla_hours"],
        "sla_deadline": sla_deadline.isoformat(),
        "ward_id": resolved_ward,
        "priority_base": routing["priority_base"],
    }


def _resolve_ward(lat: float, lon: float) -> Optional[str]:
    """Resolve ward ID from coordinates using the ward boundaries file."""
    boundaries_path = Path(__file__).parent.parent.parent / "data" / "routing" / "ward_boundaries.geojson"
    if not boundaries_path.exists():
        return "W01"
    try:
        with open(boundaries_path) as f:
            geo = json.load(f)
        for feature in geo.get("features", []):
            props = feature.get("properties", {})
            bbox = feature.get("bbox")
            if not bbox:
                coords = feature.get("geometry", {}).get("coordinates", [])
                if coords and isinstance(coords[0], list) and coords[0]:
                    ring = coords[0]
                    lons = [pt[0] for pt in ring if isinstance(pt, (list, tuple)) and len(pt) >= 2]
                    lats = [pt[1] for pt in ring if isinstance(pt, (list, tuple)) and len(pt) >= 2]
                    if lons and lats:
                        bbox = [min(lons), min(lats), max(lons), max(lats)]
            if bbox:
                min_lon, min_lat, max_lon, max_lat = bbox
                if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
                    return str(props.get("ward_id") or props.get("id"))
    except Exception:
        pass
    return "W01"


# ── Deduplication ─────────────────────────────────────────────────────

def check_duplicate(
    lat: float,
    lon: float,
    category: str,
    existing_reports: List[Dict[str, Any]],
) -> Optional[str]:
    """
    Check if a new report at (lat, lon) of given category is a duplicate.
    existing_reports: list of dicts with keys: id, lat, lon, category.
    Returns the ID of the duplicate report if found, else None.
    """
    for report in existing_reports:
        if report.get("category", "").lower() != category.lower():
            continue
        dist = haversine_km(lat, lon, report["lat"], report["lon"])
        if dist <= DEDUP_RADIUS_KM:
            return str(report["id"])
    return None


# ── Notification ──────────────────────────────────────────────────────

async def notify_reporter(
    reporter_id: str,
    ticket_id: str,
    status: str,
    channel: str = "push",
) -> bool:
    """Send status notification to the reporter."""
    notify = _get_notify()
    return await notify.send(
        recipient_id=reporter_id,
        subject=f"Ticket #{ticket_id[:8]} — {status}",
        body=f"Your civic report status has been updated to: {status}",
        channel=channel,
    )


# ── Main process_report ───────────────────────────────────────────────

async def process_report(
    report_id: str,
    lat: float,
    lon: float,
    description: str,
    category: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    lang: str = "en",
    existing_reports: Optional[List[Dict[str, Any]]] = None,
    reporter_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Full FixMyCity report processing pipeline:
    1. Vision classify (if image provided)
    2. Determine category
    3. Compute severity
    4. Check duplicates
    5. Route to authority
    6. Notify reporter
    Returns enriched report dict.
    """
    # 1. Vision classification
    vision_result: Dict[str, Any] = {}
    if image_bytes:
        try:
            vision_result = await classify_image(image_bytes)
        except Exception:
            vision_result = {"category": "other", "confidence": 0.0, "severity_visual": 0.5}

    # 2. Determine category
    if not category:
        category = vision_result.get("category", "other")

    visual_severity = vision_result.get("severity_visual", 0.5)

    # 3. Route
    routing = route_ticket(category, lat, lon)

    # 4. Severity score
    recurrence = 0
    duplicate_id = None
    if existing_reports:
        duplicate_id = check_duplicate(lat, lon, category, existing_reports)
        # Count recurrences nearby
        for r in existing_reports:
            if r.get("category", "").lower() == category.lower():
                dist = haversine_km(lat, lon, r["lat"], r["lon"])
                if dist <= 0.5:  # 500 m radius for recurrence count
                    recurrence += 1

    severity = compute_severity(
        base_priority=routing["priority_base"],
        visual_severity=visual_severity,
        recurrence_count=recurrence,
    )

    result = {
        "report_id": report_id,
        "category": category,
        "severity": severity,
        "lat": lat,
        "lon": lon,
        "routing": routing,
        "duplicate_of": duplicate_id,
        "vision_confidence": vision_result.get("confidence", 0.0),
        "vision_description": vision_result.get("description", ""),
        "processed_at": datetime.utcnow().isoformat(),
    }

    # 5. Notify
    if reporter_id and not duplicate_id:
        try:
            await notify_reporter(reporter_id, report_id, "Received", channel="push")
        except Exception:
            pass

    return result


# ── SLA Escalation (Celery beat task) ────────────────────────────────

async def check_sla_escalations(db_session=None) -> Dict[str, Any]:
    """
    Check all open tickets for SLA breach and escalate.
    Called by Celery beat every 5 minutes.
    When db_session is None, runs in mock mode.
    """
    if db_session is None:
        return {"checked": 0, "escalated": 0, "mock": True}

    notify = _get_notify()
    now = datetime.utcnow()
    escalated = 0

    try:
        from sqlalchemy import select
        from apps.api.models import FMCTicket

        result = await db_session.execute(
            select(FMCTicket).where(
                FMCTicket.status.in_(["submitted", "verified", "assigned", "in_progress"]),
                FMCTicket.sla_due_at < now,
            )
        )
        tickets = result.scalars().all()

        for ticket in tickets:
            ticket.status = "reopened"
            escalated += 1
            await notify.send(
                recipient_id=str(ticket.officer_id or "admin"),
                subject=f"SLA BREACH: Ticket #{str(ticket.id)[:8]}",
                body=f"Ticket {ticket.id} has breached its SLA deadline.",
                channel="email",
            )
        await db_session.commit()

    except Exception as e:
        return {"checked": 0, "escalated": 0, "error": str(e)}

    return {"checked": len(tickets), "escalated": escalated}

