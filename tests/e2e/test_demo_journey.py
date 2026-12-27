"""
Jan Setu · End-to-End Tests — All 4 Module Demo Journeys
─────────────────────────────────────────────────────────
Run inside Docker: docker compose exec api pytest tests/e2e/ -v
"""
import pytest
import httpx

BASE = "http://localhost:8000"


@pytest.fixture(scope="module")
def client():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        yield c


# ── Health ────────────────────────────────────────────────────────────

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") in ("ok", "healthy", "degraded")


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data.get("app") == "Jan Setu"


# ── PolicyLens ────────────────────────────────────────────────────────

def test_policylens_upload_text(client):
    """Upload text → get doc_id back."""
    r = client.post(
        "/api/v1/policylens/documents",
        data={
            "text": "The State Scholarship Scheme 2026 provides up to ₹50,000 to eligible students.",
            "language": "en",
            "doc_type": "scheme",
        },
    )
    assert r.status_code in (200, 201), r.text
    data = r.json()
    assert "id" in data
    assert data["status"] in ("queued", "processed")


def test_policylens_get_explainer(client):
    """Upload then get explainer."""
    upload = client.post(
        "/api/v1/policylens/documents",
        data={"text": "Test policy content for eligibility", "language": "en", "doc_type": "scheme"},
    )
    doc_id = upload.json()["id"]
    r = client.get(f"/api/v1/policylens/documents/{doc_id}/explainer?lang=en")
    assert r.status_code == 200
    data = r.json()
    assert "content" in data
    assert "doc_id" in data


def test_policylens_eligibility(client):
    """Check eligibility evaluation."""
    upload = client.post(
        "/api/v1/policylens/documents",
        data={"text": "Scholarship for students", "language": "en", "doc_type": "scheme"},
    )
    doc_id = upload.json()["id"]
    r = client.post(
        f"/api/v1/policylens/documents/{doc_id}/eligibility/evaluate",
        json={"answers": {"annual_income": 500000, "age": 22, "category": "OBC"}},
    )
    assert r.status_code == 200
    data = r.json()
    assert "eligible" in data
    assert "score" in data
    assert isinstance(data["eligible"], bool)


def test_policylens_qa(client):
    """Test RAG Q&A endpoint."""
    upload = client.post(
        "/api/v1/policylens/documents",
        data={"text": "Income limit is 8 lakh for scholarship", "language": "en", "doc_type": "scheme"},
    )
    doc_id = upload.json()["id"]
    r = client.post(
        f"/api/v1/policylens/documents/{doc_id}/qa",
        json={"question": "What is the income limit?", "lang": "en"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "answer" in data or "question" in data


# ── FixMyCity ─────────────────────────────────────────────────────────

def test_fixmycity_create_report(client):
    """Submit a civic report."""
    r = client.post(
        "/api/v1/fixmycity/reports",
        data={
            "description": "Pothole on MG Road near bus stop",
            "category": "pothole",
            "lat": "12.9716",
            "lon": "77.5946",
            "language": "en",
        },
    )
    assert r.status_code in (200, 201), r.text
    data = r.json()
    assert "id" in data
    assert "severity" in data


def test_fixmycity_list_tickets(client):
    """List tickets — should return dict with tickets list."""
    r = client.get("/api/v1/fixmycity/tickets")
    assert r.status_code == 200
    data = r.json()
    assert "tickets" in data
    assert isinstance(data["tickets"], list)


def test_fixmycity_stats(client):
    """Public stats endpoint."""
    r = client.get("/api/v1/fixmycity/stats")
    assert r.status_code == 200
    data = r.json()
    assert "total_reports" in data


# ── ServiceBot ────────────────────────────────────────────────────────

def test_servicebot_list_services(client):
    """List available services."""
    r = client.get("/api/v1/servicebot/services")
    assert r.status_code == 200
    data = r.json()
    assert "services" in data
    assert len(data["services"]) >= 1


def test_servicebot_get_service(client):
    """Get specific service details."""
    r = client.get("/api/v1/servicebot/services/scholarship")
    assert r.status_code == 200


def test_servicebot_requires_consent(client):
    """Create run without consent → should fail."""
    r = client.post(
        "/api/v1/servicebot/runs",
        json={"service_id": "scholarship", "profile": {}, "consent_given": False},
    )
    assert r.status_code in (400, 403)


def test_servicebot_create_run_with_consent(client):
    """Create run with consent → should succeed."""
    r = client.post(
        "/api/v1/servicebot/runs",
        json={
            "service_id": "scholarship",
            "profile": {"full_name": "Test User", "dob": "2000-01-01",
                        "category": "OBC", "annual_income": "300000",
                        "marks_percent": "75", "bank_account": "123456789",
                        "ifsc_code": "SBIN0001234", "mobile": "9876543210"},
            "consent_given": True,
            "mock": True,
        },
    )
    assert r.status_code in (200, 201), r.text
    data = r.json()
    assert "run_id" in data


# ── TruthShield ───────────────────────────────────────────────────────

def test_truthshield_verify_text(client):
    """Verify a text claim."""
    r = client.post(
        "/api/v1/truthshield/verify/text",
        json={"text": "The government announced free rice for all BPL families."},
    )
    assert r.status_code in (200, 201), r.text
    data = r.json()
    assert "verdicts" in data or "claims_found" in data


def test_truthshield_verdict_has_limitations(client):
    """Every verdict must include limitations."""
    r = client.post(
        "/api/v1/truthshield/verify/text",
        json={"text": "PM announced 100% free electricity for farmers."},
    )
    assert r.status_code in (200, 201)
    data = r.json()
    if "verdicts" in data and data["verdicts"]:
        v = data["verdicts"][0]
        assert "limitations" in v
        assert len(v["limitations"]) >= 1


def test_truthshield_stream_ingest(client):
    """Ingest into firehose stream."""
    r = client.post(
        "/api/v1/truthshield/stream/ingest",
        json={"text": "Test claim", "platform": "Twitter",
              "author": "test_user", "velocity": 0.1},
    )
    assert r.status_code in (200, 201)
    data = r.json()
    assert "cluster_id" in data


# ── Cross-module ──────────────────────────────────────────────────────

def test_cross_module_policylens_to_servicebot(client):
    """Eligible citizen can be handed off to ServiceBot."""
    upload = client.post(
        "/api/v1/policylens/documents",
        data={"text": "Scholarship scheme", "language": "en", "doc_type": "scheme"},
    )
    doc_id = upload.json()["id"]

    elig = client.post(
        f"/api/v1/policylens/documents/{doc_id}/eligibility/evaluate",
        json={"answers": {"annual_income": 300000, "age": 20, "category": "SC"}},
    )
    elig_data = elig.json()

    if elig_data.get("eligible"):
        assert elig_data.get("handoff_available") or elig_data.get("handoff_url")


def test_dashboard_matches_created_ticket(client):
    base = "/api/v1/fixmycity"
    before = client.get(f"{base}/stats").json()
    created = client.post(f"{base}/reports", data={"description": "Streetlight test", "category": "streetlight"})
    assert created.status_code == 201
    ticket = created.json()
    after = client.get(f"{base}/stats").json()
    assert after["total_reports"] == before["total_reports"] + 1
    assert after["open"] == before["open"] + 1
    opened = client.get(f"{base}/tickets?status=open&limit=1").json()
    assert opened["total"] == after["open"]
    assert opened["tickets"][0]["id"] == ticket["id"]
    assert ticket["id"] in client.get(f"{base}/export.csv").text
    assert client.get(f"{base}/tickets/unknown").status_code == 404
    assert client.post(f"{base}/reports", data={"lat": 91}).status_code == 422


def test_citizen_session_and_officer_permissions(client):
    import uuid
    address = f"{uuid.uuid4()}@example.invalid"
    password = str(uuid.uuid4())
    auth = "/api/auth"
    registered = client.post(f"{auth}/register", json={"email": address, "password": password})
    assert registered.status_code == 201
    login = client.post(f"{auth}/token", data={"username": address, "password": password})
    assert login.status_code == 200
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert client.get(f"{auth}/me", headers=headers).json()["email"] == address
    assert client.get(f"{auth}/me", headers={"Authorization": "Bearer " + login.json()["refresh_token"]}).status_code == 401
    base = "/api/v1/fixmycity"
    ticket = client.post(f"{base}/reports", data={"description": "Example report"}, headers=headers).json()
    status = f"{base}/tickets/{ticket['id']}/status"
    assert client.post(status, data={"status": "resolved"}, headers=headers).status_code == 403
    assert client.post(status, data={"status": "resolved"}).status_code == 401


def test_servicebot_review_once(client):
    base = "/api/v1/servicebot/runs"
    for service in ("scholarship", "licence_renewal", "farm_subsidy"):
        run = client.post(base, json={"service_id": service, "profile": {}, "consent_given": True, "mock": True})
        assert run.status_code == 201
        assert run.json()["status"] == "paused_waiting_human"
        review = f"{base}/{run.json()['run_id']}/human-confirm"
        result = client.post(review, json={"confirmed": True})
        assert result.json()["status"] == "complete"
        assert result.json()["ref_number"]
        assert client.post(review, json={"confirmed": True}).status_code == 409
