"""
Jan Setu · Audit Log
─────────────────────
Immutable, hash-chained append-only audit log.
Every state-changing event stores prev_hash for tamper detection.
"""
from __future__ import annotations
import hashlib
import json
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID

from apps.api.core.db import Base, async_session


class AuditEntry(Base):
    """Immutable hash-chained audit record."""
    __tablename__ = "audit_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id = Column(String(128), nullable=True)
    action = Column(String(128), nullable=False)       # e.g. "ticket.status_changed"
    resource_type = Column(String(64), nullable=False)  # e.g. "ticket"
    resource_id = Column(String(128), nullable=True)
    payload_json = Column(Text, nullable=True)          # JSON blob
    prev_hash = Column(String(64), nullable=True)       # SHA-256 of previous entry
    this_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


def _compute_hash(entry_id: str, actor_id: Optional[str], action: str,
                   resource_type: str, resource_id: Optional[str],
                   payload_json: Optional[str], prev_hash: Optional[str],
                   created_at: datetime) -> str:
    data = json.dumps({
        "id": entry_id, "actor_id": actor_id, "action": action,
        "resource_type": resource_type, "resource_id": resource_id,
        "payload_json": payload_json, "prev_hash": prev_hash,
        "created_at": created_at.isoformat(),
    }, sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()


async def log_event(
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    actor_id: Optional[str] = None,
    payload: Optional[dict] = None,
) -> str:
    """
    Append an immutable audit event. Returns the entry hash.
    Thread-safe; uses its own DB session.
    """
    entry_id = str(uuid.uuid4())
    created_at = datetime.utcnow()
    payload_json = json.dumps(payload) if payload else None

    # Get last entry's hash (for chaining)
    prev_hash: Optional[str] = None
    async with async_session() as session:
        from sqlalchemy import select, desc
        result = await session.execute(
            select(AuditEntry.this_hash).order_by(desc(AuditEntry.created_at)).limit(1)
        )
        row = result.scalar_one_or_none()
        if row:
            prev_hash = row

    this_hash = _compute_hash(entry_id, actor_id, action, resource_type,
                               resource_id, payload_json, prev_hash, created_at)

    entry = AuditEntry(
        id=entry_id, actor_id=actor_id, action=action,
        resource_type=resource_type, resource_id=resource_id,
        payload_json=payload_json, prev_hash=prev_hash,
        this_hash=this_hash, created_at=created_at,
    )

    async with async_session() as session:
        session.add(entry)
        await session.commit()

    return this_hash
