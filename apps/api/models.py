"""
Jan Setu · Database Models — All Modules
──────────────────────────────────────────
SQLAlchemy 2.0 ORM models for PolicyLens, FixMyCity, ServiceBot, TruthShield.
Import this module once at app startup so create_all() registers all tables.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, Integer,
    String, Text, ForeignKey, JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from apps.api.core.db import Base, TimestampMixin

# ── Shared helpers ─────────────────────────────────────────────────────────────

def _uuid():
    return uuid.uuid4()


# ══════════════════════════════════════════════════════════════════════════════
# AUTH / USERS
# ══════════════════════════════════════════════════════════════════════════════

class User(TimestampMixin, Base):
    __tablename__ = "users"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    email       = Column(String(256), unique=True, nullable=True)
    phone       = Column(String(20),  unique=True, nullable=True)
    role        = Column(String(32),  nullable=False, default="citizen")  # citizen|officer|moderator|admin
    display_name = Column(String(256), nullable=True)
    language    = Column(String(8),   nullable=False, default="en")
    is_active   = Column(Boolean, default=True)
    hashed_pw   = Column(String(256), nullable=True)


class DeviceToken(Base):
    """Anonymous session token for citizens who don't log in."""
    __tablename__ = "device_tokens"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    token_hash = Column(String(64), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen  = Column(DateTime, default=datetime.utcnow)


# ══════════════════════════════════════════════════════════════════════════════
# POLICYLENS
# ══════════════════════════════════════════════════════════════════════════════

class PLDocument(TimestampMixin, Base):
    __tablename__ = "pl_documents"
    id              = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    title           = Column(String(512), nullable=True)
    authority       = Column(String(256), nullable=True)
    source_url      = Column(Text, nullable=True)
    doc_type        = Column(String(64),  nullable=True)   # scheme|regulation|amendment|...
    language        = Column(String(8),   nullable=False, default="en")
    version         = Column(Integer, default=1)
    effective_date  = Column(DateTime, nullable=True)
    file_key        = Column(String(512), nullable=True)   # MinIO object key
    status          = Column(String(32),  nullable=False, default="queued")  # queued|processing|processed|failed
    notification_no = Column(String(128), nullable=True)
    uploader_id     = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    chunks      = relationship("PLChunk", back_populates="document", cascade="all, delete-orphan")
    explainers  = relationship("PLExplainer", back_populates="document", cascade="all, delete-orphan")
    elig_rules  = relationship("PLEligibilityRule", back_populates="document", cascade="all, delete-orphan")


class PLChunk(Base):
    __tablename__ = "pl_chunks"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    doc_id      = Column(UUID(as_uuid=True), ForeignKey("pl_documents.id"), nullable=False)
    page        = Column(Integer, default=0)
    clause_ref  = Column(String(128), nullable=True)
    text        = Column(Text, nullable=False)
    char_start  = Column(Integer, default=0)
    char_end    = Column(Integer, default=0)
    # embedding stored as pgvector: ALTER TABLE after create_all via raw SQL migration
    created_at  = Column(DateTime, default=datetime.utcnow)

    document = relationship("PLDocument", back_populates="chunks")


class PLExplainer(TimestampMixin, Base):
    __tablename__ = "pl_explainers"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    doc_id        = Column(UUID(as_uuid=True), ForeignKey("pl_documents.id"), nullable=False)
    persona       = Column(String(32), nullable=False)   # citizen|small_business
    language      = Column(String(8),  nullable=False)
    content_json  = Column(JSON, nullable=True)
    audio_key     = Column(String(512), nullable=True)
    quality_score = Column(Float, nullable=True)
    reviewed_by   = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    document = relationship("PLDocument", back_populates="explainers")


class PLEligibilityRule(Base):
    __tablename__ = "pl_eligibility_rules"
    id       = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    doc_id   = Column(UUID(as_uuid=True), ForeignKey("pl_documents.id"), nullable=False)
    rule_json = Column(JSON, nullable=False)   # list of {field, operator, value, citation}

    document = relationship("PLDocument", back_populates="elig_rules")


class PLEligibilitySession(TimestampMixin, Base):
    __tablename__ = "pl_eligibility_sessions"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    user_id      = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    doc_id       = Column(UUID(as_uuid=True), ForeignKey("pl_documents.id"), nullable=False)
    answers_json = Column(JSON, nullable=True)
    result       = Column(String(32), nullable=True)   # eligible|not_eligible|likely|unsure
    reasons_json = Column(JSON, nullable=True)


class PLSubscription(TimestampMixin, Base):
    __tablename__ = "pl_subscriptions"
    id        = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    user_id   = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    topics    = Column(JSON, nullable=True)
    states    = Column(JSON, nullable=True)
    languages = Column(JSON, nullable=True)


# ══════════════════════════════════════════════════════════════════════════════
# FIXMYCITY
# ══════════════════════════════════════════════════════════════════════════════

class FMCReport(TimestampMixin, Base):
    __tablename__ = "fmc_reports"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    user_id     = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    device_id   = Column(String(128), nullable=True)
    media_keys  = Column(JSON, nullable=True)       # list of MinIO keys
    audio_key   = Column(String(512), nullable=True)
    transcript  = Column(Text, nullable=True)
    lang        = Column(String(8), default="en")
    lat         = Column(Float, nullable=True)
    lon         = Column(Float, nullable=True)
    address     = Column(Text, nullable=True)
    ward_id     = Column(String(32), nullable=True)

    ticket = relationship("FMCTicket", back_populates="report", uselist=False)


class FMCTicket(TimestampMixin, Base):
    __tablename__ = "fmc_tickets"
    id              = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    report_id       = Column(UUID(as_uuid=True), ForeignKey("fmc_reports.id"), nullable=False)
    cluster_id      = Column(UUID(as_uuid=True), nullable=True)
    category        = Column(String(64),  nullable=True)
    subcategory     = Column(String(64),  nullable=True)
    severity_score  = Column(Integer, default=0)
    severity_label  = Column(String(16), default="medium")
    risk_json       = Column(JSON, nullable=True)
    status          = Column(String(32), default="submitted")
    # submitted|verified|assigned|in_progress|resolved|citizen_confirmed|reopened
    authority_id    = Column(String(64), nullable=True)
    officer_id      = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    sla_due_at      = Column(DateTime, nullable=True)
    resolved_at     = Column(DateTime, nullable=True)
    after_media_key = Column(String(512), nullable=True)
    citizen_confirmed = Column(Boolean, default=False)
    votes           = Column(Integer, default=0)

    report = relationship("FMCReport", back_populates="ticket")
    events = relationship("FMCTicketEvent", back_populates="ticket", cascade="all, delete-orphan")


class FMCTicketEvent(Base):
    __tablename__ = "fmc_ticket_events"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    ticket_id  = Column(UUID(as_uuid=True), ForeignKey("fmc_tickets.id"), nullable=False)
    type       = Column(String(64), nullable=False)
    actor      = Column(String(128), nullable=True)
    payload    = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    prev_hash  = Column(String(64), nullable=True)

    ticket = relationship("FMCTicket", back_populates="events")


class FMCAuthority(Base):
    __tablename__ = "fmc_authorities"
    id           = Column(String(64), primary_key=True)
    name         = Column(String(256), nullable=False)
    dept         = Column(String(128), nullable=True)
    contact_json = Column(JSON, nullable=True)
    escalation_to = Column(String(64), nullable=True)


# ══════════════════════════════════════════════════════════════════════════════
# SERVICEBOT
# ══════════════════════════════════════════════════════════════════════════════

class SBProfile(TimestampMixin, Base):
    __tablename__ = "sb_profiles"
    id             = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    user_id        = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    encrypted_json = Column(Text, nullable=True)   # Fernet-encrypted profile blob
    display_name   = Column(String(256), nullable=True)

    documents = relationship("SBDocumentVault", back_populates="profile", cascade="all, delete-orphan")
    runs      = relationship("SBServiceRun", back_populates="profile")


class SBDocumentVault(TimestampMixin, Base):
    __tablename__ = "sb_document_vault"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("sb_profiles.id"), nullable=False)
    kind       = Column(String(64), nullable=False)   # aadhaar|income_cert|marksheet|passbook|photo
    file_key   = Column(String(512), nullable=False)
    meta       = Column(JSON, nullable=True)

    profile = relationship("SBProfile", back_populates="documents")


class SBServiceRun(TimestampMixin, Base):
    __tablename__ = "sb_service_runs"
    id              = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    profile_id      = Column(UUID(as_uuid=True), ForeignKey("sb_profiles.id"), nullable=False)
    service_id      = Column(String(64), nullable=False)
    status          = Column(String(32), default="queued")
    # queued|planning|running|gate_waiting|completed|failed|cancelled
    started_at      = Column(DateTime, nullable=True)
    finished_at     = Column(DateTime, nullable=True)
    receipt_no      = Column(String(128), nullable=True)
    receipt_file_key = Column(String(512), nullable=True)
    cost_tokens     = Column(Integer, default=0)
    consent_given   = Column(Boolean, default=False)
    consent_at      = Column(DateTime, nullable=True)

    profile = relationship("SBProfile", back_populates="runs")
    steps   = relationship("SBRunStep", back_populates="run", cascade="all, delete-orphan")
    gates   = relationship("SBHumanGate", back_populates="run", cascade="all, delete-orphan")


class SBRunStep(Base):
    __tablename__ = "sb_run_steps"
    id             = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    run_id         = Column(UUID(as_uuid=True), ForeignKey("sb_service_runs.id"), nullable=False)
    idx            = Column(Integer, nullable=False)
    action_json    = Column(JSON, nullable=False)
    reasoning      = Column(Text, nullable=True)
    screenshot_key = Column(String(512), nullable=True)
    outcome        = Column(String(32), nullable=True)   # success|failure|waiting
    duration_ms    = Column(Integer, default=0)
    created_at     = Column(DateTime, default=datetime.utcnow)

    run = relationship("SBServiceRun", back_populates="steps")


class SBHumanGate(TimestampMixin, Base):
    __tablename__ = "sb_human_gates"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    run_id      = Column(UUID(as_uuid=True), ForeignKey("sb_service_runs.id"), nullable=False)
    type        = Column(String(32), nullable=False)   # captcha|otp|confirm|low_confidence
    prompt      = Column(Text, nullable=True)
    response    = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    run = relationship("SBServiceRun", back_populates="gates")


# ══════════════════════════════════════════════════════════════════════════════
# TRUTHSHIELD
# ══════════════════════════════════════════════════════════════════════════════

class TSPost(TimestampMixin, Base):
    __tablename__ = "ts_posts"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    platform    = Column(String(32), nullable=True)
    external_id = Column(String(256), nullable=True)
    author_id   = Column(String(256), nullable=True)
    text        = Column(Text, nullable=True)
    lang        = Column(String(8), nullable=True)
    url         = Column(Text, nullable=True)
    posted_at   = Column(DateTime, nullable=True)
    ingested_at = Column(DateTime, default=datetime.utcnow)
    media_ids   = Column(JSON, nullable=True)


class TSClaimCluster(TimestampMixin, Base):
    __tablename__ = "ts_claim_clusters"
    id             = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    canonical_text = Column(Text, nullable=False)
    post_count     = Column(Integer, default=1)
    velocity       = Column(Float, default=0.0)
    harm_score     = Column(Float, default=0.0)
    priority       = Column(Float, default=0.0)
    status         = Column(String(32), default="pending")

    claims   = relationship("TSClaim", back_populates="cluster")
    verdicts = relationship("TSVerdict", back_populates="cluster")


class TSClaim(TimestampMixin, Base):
    __tablename__ = "ts_claims"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    cluster_id   = Column(UUID(as_uuid=True), ForeignKey("ts_claim_clusters.id"), nullable=True)
    text         = Column(Text, nullable=False)
    lang         = Column(String(8), nullable=True)
    claim_type   = Column(String(32), nullable=True)   # statistical|attribution|event|scheme|health|election|other
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    status       = Column(String(32), default="pending")

    cluster = relationship("TSClaimCluster", back_populates="claims")


class TSEvidence(Base):
    __tablename__ = "ts_evidence"
    id              = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    cluster_id      = Column(UUID(as_uuid=True), ForeignKey("ts_claim_clusters.id"), nullable=False)
    source_type     = Column(String(32), nullable=True)   # official|factcheck|wiki|web
    source_name     = Column(String(256), nullable=True)
    url             = Column(Text, nullable=True)
    stance          = Column(String(16), nullable=True)   # for|against|neutral
    quote           = Column(Text, nullable=True)
    retrieved_at    = Column(DateTime, default=datetime.utcnow)


class TSVerdict(TimestampMixin, Base):
    __tablename__ = "ts_verdicts"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    cluster_id    = Column(UUID(as_uuid=True), ForeignKey("ts_claim_clusters.id"), nullable=False)
    verdict       = Column(String(32), nullable=False)   # supported|refuted|misleading|unverifiable|outdated|satire
    confidence    = Column(Float, nullable=False)
    rationale     = Column(Text, nullable=True)
    model_version = Column(String(64), nullable=True)
    reviewed_by   = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    cluster = relationship("TSClaimCluster", back_populates="verdicts")


class TSMedia(TimestampMixin, Base):
    __tablename__ = "ts_media"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    file_key    = Column(String(512), nullable=False)
    sha256      = Column(String(64),  nullable=True, index=True)
    phash       = Column(String(64),  nullable=True, index=True)
    kind        = Column(String(16),  nullable=True)   # image|video|audio
    c2pa_json   = Column(JSON, nullable=True)
    exif_json   = Column(JSON, nullable=True)

    forensics = relationship("TSForensicResult", back_populates="media", cascade="all, delete-orphan")


class TSForensicResult(TimestampMixin, Base):
    __tablename__ = "ts_forensic_results"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    media_id      = Column(UUID(as_uuid=True), ForeignKey("ts_media.id"), nullable=False)
    detector      = Column(String(64),  nullable=False)   # ela|phash|c2pa|deepfake|audio_spoof
    version       = Column(String(32),  nullable=True)
    score         = Column(Float, nullable=True)
    evidence_json = Column(JSON, nullable=True)

    media = relationship("TSMedia", back_populates="forensics")


class TSFeedback(TimestampMixin, Base):
    __tablename__ = "ts_feedback"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    verdict_id = Column(UUID(as_uuid=True), ForeignKey("ts_verdicts.id"), nullable=False)
    reviewer   = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    label      = Column(String(32), nullable=False)
    note       = Column(Text, nullable=True)

