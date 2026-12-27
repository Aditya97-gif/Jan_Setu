"""Initial schema — all Jan Setu tables

Revision ID: 0001_initial
Revises:
Create Date: 2024-11-01

Matches apps/api/models.py and apps/api/core/audit.py ORM models.
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSON
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Auth & Audit ──────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(256), unique=True, nullable=True),
        sa.Column("phone", sa.String(20), unique=True, nullable=True),
        sa.Column("role", sa.String(32), nullable=False, server_default="citizen"),
        sa.Column("display_name", sa.String(256), nullable=True),
        sa.Column("language", sa.String(8), nullable=False, server_default="en"),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("hashed_pw", sa.String(256), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "device_tokens",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("token_hash", sa.String(64), unique=True, nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("last_seen", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", sa.String, nullable=True),
        sa.Column("action", sa.String, nullable=False),
        sa.Column("resource_type", sa.String, nullable=False),
        sa.Column("resource_id", sa.String, nullable=True),
        sa.Column("detail", sa.String, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "audit_entries",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", sa.String(128), nullable=True),
        sa.Column("action", sa.String(128), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.String(128), nullable=True),
        sa.Column("payload_json", sa.Text, nullable=True),
        sa.Column("prev_hash", sa.String(64), nullable=True),
        sa.Column("this_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # ── PolicyLens ────────────────────────────────────────────────────
    op.create_table(
        "pl_documents",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(512), nullable=True),
        sa.Column("authority", sa.String(256), nullable=True),
        sa.Column("source_url", sa.Text, nullable=True),
        sa.Column("doc_type", sa.String(64), nullable=True),
        sa.Column("language", sa.String(8), nullable=False, server_default="en"),
        sa.Column("version", sa.Integer, server_default="1"),
        sa.Column("effective_date", sa.DateTime, nullable=True),
        sa.Column("file_key", sa.String(512), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued"),
        sa.Column("notification_no", sa.String(128), nullable=True),
        sa.Column("uploader_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "pl_chunks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("doc_id", UUID(as_uuid=True), sa.ForeignKey("pl_documents.id"), nullable=False),
        sa.Column("page", sa.Integer, server_default="0"),
        sa.Column("clause_ref", sa.String(128), nullable=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("char_start", sa.Integer, server_default="0"),
        sa.Column("char_end", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "pl_explainers",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("doc_id", UUID(as_uuid=True), sa.ForeignKey("pl_documents.id"), nullable=False),
        sa.Column("persona", sa.String(32), nullable=False),
        sa.Column("language", sa.String(8), nullable=False),
        sa.Column("content_json", JSON, nullable=True),
        sa.Column("audio_key", sa.String(512), nullable=True),
        sa.Column("quality_score", sa.Float, nullable=True),
        sa.Column("reviewed_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "pl_eligibility_rules",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("doc_id", UUID(as_uuid=True), sa.ForeignKey("pl_documents.id"), nullable=False),
        sa.Column("rule_json", JSON, nullable=False),
    )

    op.create_table(
        "pl_eligibility_sessions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("doc_id", UUID(as_uuid=True), sa.ForeignKey("pl_documents.id"), nullable=False),
        sa.Column("answers_json", JSON, nullable=True),
        sa.Column("result", sa.String(32), nullable=True),
        sa.Column("reasons_json", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "pl_subscriptions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("topics", JSON, nullable=True),
        sa.Column("states", JSON, nullable=True),
        sa.Column("languages", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # ── FixMyCity ─────────────────────────────────────────────────────
    op.create_table(
        "fmc_reports",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("device_id", sa.String(128), nullable=True),
        sa.Column("media_keys", JSON, nullable=True),
        sa.Column("audio_key", sa.String(512), nullable=True),
        sa.Column("transcript", sa.Text, nullable=True),
        sa.Column("lang", sa.String(8), server_default="en"),
        sa.Column("lat", sa.Float, nullable=True),
        sa.Column("lon", sa.Float, nullable=True),
        sa.Column("address", sa.Text, nullable=True),
        sa.Column("ward_id", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "fmc_tickets",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("report_id", UUID(as_uuid=True), sa.ForeignKey("fmc_reports.id"), nullable=False),
        sa.Column("cluster_id", UUID(as_uuid=True), nullable=True),
        sa.Column("category", sa.String(64), nullable=True),
        sa.Column("subcategory", sa.String(64), nullable=True),
        sa.Column("severity_score", sa.Integer, server_default="0"),
        sa.Column("severity_label", sa.String(16), server_default="medium"),
        sa.Column("risk_json", JSON, nullable=True),
        sa.Column("status", sa.String(32), server_default="submitted"),
        sa.Column("authority_id", sa.String(64), nullable=True),
        sa.Column("officer_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("sla_due_at", sa.DateTime, nullable=True),
        sa.Column("resolved_at", sa.DateTime, nullable=True),
        sa.Column("after_media_key", sa.String(512), nullable=True),
        sa.Column("citizen_confirmed", sa.Boolean, server_default="false"),
        sa.Column("votes", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "fmc_ticket_events",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_id", UUID(as_uuid=True), sa.ForeignKey("fmc_tickets.id"), nullable=False),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("actor", sa.String(128), nullable=True),
        sa.Column("payload", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("prev_hash", sa.String(64), nullable=True),
    )

    op.create_table(
        "fmc_authorities",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("dept", sa.String(128), nullable=True),
        sa.Column("contact_json", JSON, nullable=True),
        sa.Column("escalation_to", sa.String(64), nullable=True),
    )

    # ── ServiceBot ────────────────────────────────────────────────────
    op.create_table(
        "sb_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("encrypted_json", sa.Text, nullable=True),
        sa.Column("display_name", sa.String(256), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "sb_document_vault",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("profile_id", UUID(as_uuid=True), sa.ForeignKey("sb_profiles.id"), nullable=False),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("file_key", sa.String(512), nullable=False),
        sa.Column("meta", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "sb_service_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("profile_id", UUID(as_uuid=True), sa.ForeignKey("sb_profiles.id"), nullable=False),
        sa.Column("service_id", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), server_default="queued"),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("finished_at", sa.DateTime, nullable=True),
        sa.Column("receipt_no", sa.String(128), nullable=True),
        sa.Column("receipt_file_key", sa.String(512), nullable=True),
        sa.Column("cost_tokens", sa.Integer, server_default="0"),
        sa.Column("consent_given", sa.Boolean, server_default="false"),
        sa.Column("consent_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "sb_run_steps",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("sb_service_runs.id"), nullable=False),
        sa.Column("idx", sa.Integer, nullable=False),
        sa.Column("action_json", JSON, nullable=False),
        sa.Column("reasoning", sa.Text, nullable=True),
        sa.Column("screenshot_key", sa.String(512), nullable=True),
        sa.Column("outcome", sa.String(32), nullable=True),
        sa.Column("duration_ms", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "sb_human_gates",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("sb_service_runs.id"), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("prompt", sa.Text, nullable=True),
        sa.Column("response", sa.Text, nullable=True),
        sa.Column("resolved_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # ── TruthShield ───────────────────────────────────────────────────
    op.create_table(
        "ts_posts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("platform", sa.String(32), nullable=True),
        sa.Column("external_id", sa.String(256), nullable=True),
        sa.Column("author_id", sa.String(256), nullable=True),
        sa.Column("text", sa.Text, nullable=True),
        sa.Column("lang", sa.String(8), nullable=True),
        sa.Column("url", sa.Text, nullable=True),
        sa.Column("posted_at", sa.DateTime, nullable=True),
        sa.Column("ingested_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("media_ids", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ts_claim_clusters",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("canonical_text", sa.Text, nullable=False),
        sa.Column("post_count", sa.Integer, server_default="1"),
        sa.Column("velocity", sa.Float, server_default="0"),
        sa.Column("harm_score", sa.Float, server_default="0"),
        sa.Column("priority", sa.Float, server_default="0"),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ts_claims",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("cluster_id", UUID(as_uuid=True), sa.ForeignKey("ts_claim_clusters.id"), nullable=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("lang", sa.String(8), nullable=True),
        sa.Column("claim_type", sa.String(32), nullable=True),
        sa.Column("first_seen_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ts_evidence",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("cluster_id", UUID(as_uuid=True), sa.ForeignKey("ts_claim_clusters.id"), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=True),
        sa.Column("source_name", sa.String(256), nullable=True),
        sa.Column("url", sa.Text, nullable=True),
        sa.Column("stance", sa.String(16), nullable=True),
        sa.Column("quote", sa.Text, nullable=True),
        sa.Column("retrieved_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "ts_verdicts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("cluster_id", UUID(as_uuid=True), sa.ForeignKey("ts_claim_clusters.id"), nullable=False),
        sa.Column("verdict", sa.String(32), nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("rationale", sa.Text, nullable=True),
        sa.Column("model_version", sa.String(64), nullable=True),
        sa.Column("reviewed_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ts_media",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("file_key", sa.String(512), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=True),
        sa.Column("phash", sa.String(64), nullable=True),
        sa.Column("kind", sa.String(16), nullable=True),
        sa.Column("c2pa_json", JSON, nullable=True),
        sa.Column("exif_json", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ts_forensic_results",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("media_id", UUID(as_uuid=True), sa.ForeignKey("ts_media.id"), nullable=False),
        sa.Column("detector", sa.String(64), nullable=False),
        sa.Column("version", sa.String(32), nullable=True),
        sa.Column("score", sa.Float, nullable=True),
        sa.Column("evidence_json", JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ts_feedback",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("verdict_id", UUID(as_uuid=True), sa.ForeignKey("ts_verdicts.id"), nullable=False),
        sa.Column("reviewer", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("label", sa.String(32), nullable=False),
        sa.Column("note", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    # ── Indexes ───────────────────────────────────────────────────────
    op.create_index("ix_fmc_tickets_status", "fmc_tickets", ["status"])
    op.create_index("ix_fmc_tickets_severity", "fmc_tickets", ["severity_score"])
    op.create_index("ix_ts_claims_status", "ts_claims", ["status"])
    op.create_index("ix_ts_claim_clusters_priority", "ts_claim_clusters", ["priority"])
    op.create_index("ix_ts_verdicts_verdict", "ts_verdicts", ["verdict"])
    op.create_index("ix_ts_media_sha256", "ts_media", ["sha256"])
    op.create_index("ix_ts_media_phash", "ts_media", ["phash"])
    op.create_index("ix_pl_documents_status", "pl_documents", ["status"])


def downgrade() -> None:
    op.drop_table("ts_feedback")
    op.drop_table("ts_forensic_results")
    op.drop_table("ts_media")
    op.drop_table("ts_verdicts")
    op.drop_table("ts_evidence")
    op.drop_table("ts_claims")
    op.drop_table("ts_claim_clusters")
    op.drop_table("ts_posts")
    op.drop_table("sb_human_gates")
    op.drop_table("sb_run_steps")
    op.drop_table("sb_service_runs")
    op.drop_table("sb_document_vault")
    op.drop_table("sb_profiles")
    op.drop_table("fmc_authorities")
    op.drop_table("fmc_ticket_events")
    op.drop_table("fmc_tickets")
    op.drop_table("fmc_reports")
    op.drop_table("pl_subscriptions")
    op.drop_table("pl_eligibility_sessions")
    op.drop_table("pl_eligibility_rules")
    op.drop_table("pl_explainers")
    op.drop_table("pl_chunks")
    op.drop_table("pl_documents")
    op.drop_table("audit_entries")
    op.drop_table("audit_logs")
    op.drop_table("device_tokens")
    op.drop_table("users")
