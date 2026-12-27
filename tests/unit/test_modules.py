"""
Jan Setu · Unit Tests — FixMyCity, ServiceBot, TruthShield
===========================================================
Run with:
    python3 -m pytest tests/unit/test_modules.py -v
"""
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

from packages.fixmycity.pipeline import compute_severity, route_ticket, check_duplicate
from packages.servicebot.catalog import list_services, load_service
from packages.servicebot.profile_vault import ProfileVault, map_fields
from packages.servicebot.agent import ServiceBotAgent, _check_domain, _mask_sensitive
from packages.truthshield.claim_pipeline import detect_language, compute_priority, process_text
from packages.truthshield.media_forensics import build_ensemble
from packages.truthshield.provenance import build_propagation_graph


# ── FixMyCity ─────────────────────────────────────────────────────────────────

def test_fixmycity_severity_bounds():
    low = compute_severity(base_priority=10, visual_severity=0.0)
    high = compute_severity(base_priority=90, visual_severity=1.0, proximity_risk=1.0, recurrence_count=20, upvotes=50)
    assert 0 <= low <= 100
    assert high == 100


def test_fixmycity_routing_and_ward():
    route = route_ticket("pothole", 28.615, 77.205)
    assert route["authority"] == "PWD"
    assert route["sla_hours"] == 72
    assert route["ward_id"] == "W01"


def test_fixmycity_duplicate_check():
    existing = [{"id": "t-1", "lat": 12.9716, "lon": 77.5946, "category": "pothole"}]
    dup = check_duplicate(12.9717, 77.5946, "pothole", existing)
    assert dup == "t-1"
    no_dup = check_duplicate(13.1000, 77.8000, "pothole", existing)
    assert no_dup is None


# ── ServiceBot ────────────────────────────────────────────────────────────────

def test_servicebot_catalog():
    services = list_services()
    ids = {s["service_id"] for s in services}
    assert {"scholarship", "licence_renewal", "farm_subsidy"} <= ids
    sch = load_service("scholarship")
    assert sch["steps"][-1]["action"] == "extract_receipt"


def test_servicebot_domain_allowlist():
    assert _check_domain("http://mock_portal:5050/scholarship")
    assert _check_domain("http://localhost:5050/licence")
    assert not _check_domain("https://services.india.gov.in/real")


def test_servicebot_mask_sensitive():
    masked = _mask_sensitive({"full_name": "Asha", "aadhaar": "123456789012", "password": "secret"})
    assert masked["full_name"] == "Asha"
    assert masked["aadhaar"] == "***"
    assert masked["password"] == "***"


def test_servicebot_vault_and_mapping():
    vault = ProfileVault()
    token = vault.encrypt({"name": "Asha", "income": 320000})
    assert vault.decrypt(token)["name"] == "Asha"
    mapped = map_fields({"name": "Asha", "income": 320000}, [{"field": "full_name"}, {"field": "annual_income"}])
    assert mapped["full_name"] == "Asha"
    assert mapped["annual_income"] == "320000"


def test_servicebot_agent_human_gate_and_resume():
    async def _run():
        agent = ServiceBotAgent("scholarship", {"full_name": "Asha"}, mock=True)
        paused = False
        async for step in agent.run():
            if step.status == "waiting_human":
                paused = True
                break
        assert paused is True
        async for _ in agent.resume(confirmed=True):
            pass
        assert agent.ref_number is not None
    asyncio.run(_run())


# ── TruthShield ───────────────────────────────────────────────────────────────

def test_truthshield_language_detection():
    assert detect_language("Government scheme is active") == "en"
    assert detect_language("यह सरकारी योजना चालू है") == "hi"


def test_truthshield_priority():
    p = compute_priority(velocity=1.0, harm_score=1.0, confidence=1.0)
    assert p == 1.0


def test_truthshield_text_and_media_mock():
    async def _run():
        text_res = await process_text("PM Garib Kalyan Anna Yojana provides free foodgrain.")
        assert text_res["claims_found"] >= 1
        verdict = text_res["verdicts"][0]
        assert len(verdict["limitations"]) >= 1

        ensemble = build_ensemble(mock=True)
        media_res = await ensemble.analyze(b"fake-image-bytes", "image")
        assert media_res.label in ("authentic", "likely_authentic", "uncertain", "likely_manipulated", "highly_suspicious")
        assert "fake" not in media_res.label

        graph = await build_propagation_graph("claim-test")
        assert graph.earliest_appearance is not None
    asyncio.run(_run())
