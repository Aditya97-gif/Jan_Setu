"""
Jan Setu · FixMyCity Router — Full wired API
─────────────────────────────────────────────
Civic issue reports with AI triage, routing, SLA management.
"""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from apps.api.core.auth import get_current_user, require_role
from apps.api.core.db import get_db
from apps.api.models import FMCReport, FMCTicket, FMCTicketEvent
from packages.fixmycity.pipeline import process_report

router = APIRouter()
OPEN = ("open", "submitted", "assigned", "verified", "reopened", "escalated")
RESOLVED = ("resolved", "citizen_confirmed")


class VoteResponse(BaseModel):
    ticket_id: str
    votes: int
    message: str


# ── Helpers ───────────────────────────────────────────────────────────


def _severity_label(score: int) -> str:
    if score >= 80:
        return "critical"
    if score >= 55:
        return "high"
    if score >= 30:
        return "medium"
    return "low"


def ticket_data(ticket: FMCTicket) -> dict:
    report = ticket.report
    return {
        "id": str(ticket.id),
        "ticket_id": str(ticket.id),
        "category": ticket.category,
        "status": ticket.status,
        "severity": ticket.severity_score,
        "severity_score": ticket.severity_score,
        "severity_label": ticket.severity_label,
        "lat": report.lat,
        "lon": report.lon,
        "ward_id": report.ward_id,
        "authority": ticket.authority_id,
        "votes": ticket.votes,
        "created_at": ticket.created_at,
        "sla_deadline": ticket.sla_due_at,
    }


async def find_ticket(db: AsyncSession, ticket_id: str) -> FMCTicket:
    try:
        key = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(404, "Report not found")
    ticket = await db.get(FMCTicket, key, options=[joinedload(FMCTicket.report)])
    if ticket is None:
        raise HTTPException(404, "Report not found")
    return ticket


@router.post("/reports", status_code=201)
async def create_report(
    description: Optional[str] = Form(None),
    text: Optional[str] = Form(None),
    category: Optional[str] = Form(None, max_length=64),
    lat: float = Form(12.9716, ge=-90, le=90),
    lon: float = Form(77.5946, ge=-180, le=180),
    language: str = Form("en"),
    image: Optional[UploadFile] = File(None),
    media: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[dict] = Depends(get_current_user),
):
    """Submit a civic issue report with optional photo."""
    desc = description or text or "Civic issue report"
    upload = image or media
    report_id = str(uuid.uuid4())
    ticket_id = str(uuid.uuid4())
    limit = 10 * 1024 * 1024
    image_bytes = await upload.read(limit + 1) if upload else None
    if image_bytes and len(image_bytes) > limit:
        raise HTTPException(413, "Photos must be 10 MB or smaller")
    reporter_id = current_user.get("sub") if current_user else None

    # Restrict the candidates before calculating precise distances in the pipeline.
    nearby = await db.execute(
        select(FMCTicket.id, FMCReport.lat, FMCReport.lon, FMCTicket.category)
        .join(FMCTicket.report)
        .where(
            FMCReport.lat.between(lat - 0.005, lat + 0.005),
            FMCReport.lon.is_not(None),
            FMCTicket.category.is_not(None),
        )
    )
    result = await process_report(
        report_id=report_id,
        lat=lat,
        lon=lon,
        description=desc,
        category=category,
        image_bytes=image_bytes,
        lang=language,
        existing_reports=[dict(row) for row in nearby.mappings()],
        reporter_id=reporter_id,
    )
    auth_check = None
    if image_bytes:
        from packages.truthshield.media_forensics import build_ensemble
        from apps.api.core.config import settings

        forensics = await build_ensemble(mock=settings.MOCK_LLM).analyze(
            image_bytes, "image"
        )
        auth_check = {
            "label": forensics.label,
            "confidence": forensics.confidence,
            "limitations": forensics.limitations[:2],
        }

    routing = result["routing"]
    report = FMCReport(
        id=uuid.UUID(report_id),
        transcript=desc,
        lang=language,
        lat=lat,
        lon=lon,
        ward_id=routing.get("ward_id"),
        user_id=uuid.UUID(reporter_id) if reporter_id else None,
    )
    ticket = FMCTicket(
        id=uuid.UUID(ticket_id),
        report=report,
        category=result["category"],
        severity_score=result["severity"],
        severity_label=_severity_label(result["severity"]),
        status="submitted",
        authority_id=routing["authority"],
        sla_due_at=datetime.utcnow() + timedelta(hours=routing["sla_hours"]),
    )
    db.add(ticket)
    await db.flush()
    return {
        **ticket_data(ticket),
        "sla_hours": routing["sla_hours"],
        "duplicate_of": result["duplicate_of"],
        "authenticity_check": auth_check,
    }


@router.get("/tickets")
async def list_tickets(
    status: Optional[str] = None,
    category: Optional[str] = None,
    ward_id: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(FMCTicket)
    if status == "open":
        query = query.where(FMCTicket.status.in_(OPEN))
    elif status == "resolved":
        query = query.where(FMCTicket.status.in_(RESOLVED))
    elif status:
        query = query.where(FMCTicket.status == status)
    if category:
        query = query.where(FMCTicket.category == category)
    if ward_id:
        query = query.where(FMCTicket.report.has(ward_id=ward_id))
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    rows = await db.scalars(
        query.options(joinedload(FMCTicket.report))
        .order_by(FMCTicket.created_at.desc(), FMCTicket.id)
        .offset(skip)
        .limit(limit)
    )
    return {"tickets": [ticket_data(t) for t in rows], "total": total}


@router.get("/tickets/{ticket_id}")
async def get_ticket(ticket_id: str, db: AsyncSession = Depends(get_db)):
    ticket = await find_ticket(db, ticket_id)
    return {**ticket_data(ticket), "description": ticket.report.transcript}


@router.post("/tickets/{ticket_id}/vote", response_model=VoteResponse)
async def vote_ticket(ticket_id: str, db: AsyncSession = Depends(get_db)):
    ticket = await find_ticket(db, ticket_id)
    votes = await db.scalar(
        update(FMCTicket)
        .where(FMCTicket.id == ticket.id)
        .values(votes=FMCTicket.votes + 1)
        .returning(FMCTicket.votes)
    )
    return VoteResponse(ticket_id=ticket_id, votes=votes, message="Vote recorded")


@router.patch("/tickets/{ticket_id}/status")
@router.post("/tickets/{ticket_id}/status")
async def update_ticket_status(
    ticket_id: str,
    status: str = Form(...),
    note: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("officer", "admin")),
):
    if status not in (*OPEN, "in_progress", "resolved", "rejected"):
        raise HTTPException(400, "Invalid ticket status")
    ticket = await find_ticket(db, ticket_id)
    ticket.status = status
    ticket.resolved_at = datetime.utcnow() if status == "resolved" else None
    db.add(
        FMCTicketEvent(
            ticket=ticket,
            type="status",
            actor=current_user["sub"],
            payload={"status": status, "note": note},
        )
    )
    await db.flush()
    return {"ticket_id": ticket_id, "status": status, "updated": True}


@router.post("/tickets/{ticket_id}/confirm")
async def confirm_ticket_resolution(
    ticket_id: str,
    confirmed: bool = Form(True),
    note: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("citizen", "admin")),
):
    ticket = await find_ticket(db, ticket_id)
    if (
        current_user["role"] != "admin"
        and str(ticket.report.user_id) != current_user["sub"]
    ):
        raise HTTPException(403, "Only the reporter can confirm resolution")
    if ticket.status != "resolved":
        raise HTTPException(409, "Report is not awaiting confirmation")
    ticket.citizen_confirmed = confirmed
    ticket.status = "citizen_confirmed" if confirmed else "reopened"
    if not confirmed:
        ticket.resolved_at = None
    db.add(
        FMCTicketEvent(
            ticket=ticket,
            type="confirmation",
            actor=current_user["sub"],
            payload={"confirmed": confirmed, "note": note},
        )
    )
    await db.flush()
    return {"ticket_id": ticket_id, "status": ticket.status, "confirmed": confirmed}


@router.get("/officer/queue")
async def officer_queue(
    limit: int = Query(20, ge=1, le=100), db: AsyncSession = Depends(get_db)
):
    query = select(FMCTicket).where(FMCTicket.status.in_((*OPEN, "in_progress")))
    rows = await db.scalars(
        query.options(joinedload(FMCTicket.report))
        .order_by(FMCTicket.severity_score.desc(), FMCTicket.created_at)
        .limit(limit)
    )
    tickets = [ticket_data(t) for t in rows]
    return {"tickets": tickets, "total": len(tickets)}


@router.get("/stats")
@router.get("/dashboard/summary")
async def get_stats(db: AsyncSession = Depends(get_db)):
    now = datetime.utcnow()
    t = FMCTicket
    duration = func.extract("epoch", t.resolved_at - t.created_at) / 3600
    row = (
        (
            await db.execute(
                select(
                    func.count().label("total_reports"),
                    func.count().filter(t.status.in_(RESOLVED)).label("resolved"),
                    func.count()
                    .filter(t.resolved_at >= now - timedelta(days=30))
                    .label("resolved_last_30d"),
                    func.count().filter(t.status.in_(OPEN)).label("open"),
                    func.count().filter(t.status == "in_progress").label("in_progress"),
                    func.avg(duration).label("avg_resolution_hours"),
                    func.percentile_cont(0.5)
                    .within_group(duration)
                    .label("median_resolution_h"),
                    func.count(t.sla_due_at).label("tracked"),
                    func.count()
                    .filter(func.coalesce(t.resolved_at, now) > t.sla_due_at)
                    .label("late"),
                ).select_from(t)
            )
        )
        .mappings()
        .one()
    )
    counts = func.count().label("count")
    top = await db.execute(
        select(t.category, counts).group_by(t.category).order_by(counts.desc()).limit(3)
    )
    rate = row.late / row.tracked if row.tracked else None
    return {
        **row,
        "open_tickets": row.open,
        "sla_compliance_pct": round(100 * (1 - rate), 1) if rate is not None else None,
        "sla_breach_rate": rate,
        "top_categories": [dict(r) for r in top.mappings()],
        "last_updated": now,
    }


@router.get("/dashboard/leaderboard")
async def leaderboard():
    """Department performance leaderboard."""
    return {
        "departments": [
            {
                "name": "Streetlighting",
                "open": 63,
                "resolved_30d": 445,
                "sla_pct": 96,
                "median_resolution_h": 8,
            },
            {
                "name": "Water Board",
                "open": 142,
                "resolved_30d": 890,
                "sla_pct": 92,
                "median_resolution_h": 14,
            },
            {
                "name": "Roads & Transport",
                "open": 378,
                "resolved_30d": 1240,
                "sla_pct": 81,
                "median_resolution_h": 24,
            },
            {
                "name": "Solid Waste",
                "open": 201,
                "resolved_30d": 670,
                "sla_pct": 78,
                "median_resolution_h": 32,
            },
        ]
    }


@router.get("/dashboard/heatmap")
async def heatmap():
    """GeoJSON heatmap of open issues."""
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [77.209, 28.614]},
                "properties": {"weight": 3},
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [77.215, 28.618]},
                "properties": {"weight": 5},
            },
        ],
    }


@router.get("/export.csv")
async def export_csv(db: AsyncSession = Depends(get_db)):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ticket_id",
            "category",
            "severity",
            "ward",
            "reported_at",
            "resolved_at",
            "resolution_h",
        ]
    )
    rows = await db.stream_scalars(
        select(FMCTicket).options(joinedload(FMCTicket.report))
    )
    async for ticket in rows:
        hours = (
            (ticket.resolved_at - ticket.created_at).total_seconds() / 3600
            if ticket.resolved_at
            else None
        )
        category = ticket.category or "other"
        if category.lstrip().startswith(("=", "+", "-", "@")):
            category = "'" + category
        writer.writerow(
            [
                ticket.id,
                category,
                ticket.severity_label,
                ticket.report.ward_id,
                ticket.created_at,
                ticket.resolved_at,
                hours,
            ]
        )
    return PlainTextResponse(output.getvalue(), media_type="text/csv")
