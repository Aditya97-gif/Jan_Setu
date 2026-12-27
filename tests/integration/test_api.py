"""Integration tests — API health and module endpoints."""
import pytest
import pytest_asyncio


@pytest.mark.anyio
async def test_health_endpoint(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app"] == "Jan Setu"
    assert "services" in data


@pytest.mark.anyio
async def test_root_endpoint(client):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert resp.json()["app"] == "Jan Setu"


@pytest.mark.anyio
async def test_policylens_index(client):
    resp = await client.get("/api/v1/policylens/search?q=scholarship")
    assert resp.status_code == 200
    data = resp.json()
    assert "results" in data


@pytest.mark.anyio
async def test_fixmycity_dashboard(client):
    resp = await client.get("/api/v1/fixmycity/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "open_tickets" in data
    assert "sla_compliance_pct" in data


@pytest.mark.anyio
async def test_servicebot_catalog(client):
    resp = await client.get("/api/v1/servicebot/catalog")
    assert resp.status_code == 200
    data = resp.json()
    assert "services" in data
    assert len(data["services"]) == 3


@pytest.mark.anyio
async def test_truthshield_feed(client):
    resp = await client.get("/api/v1/truthshield/feed")
    assert resp.status_code == 200
    data = resp.json()
    assert "verified_facts" in data


@pytest.mark.anyio
async def test_eligibility_evaluate(client):
    resp = await client.post(
        "/api/v1/policylens/documents/seed-001/eligibility/evaluate",
        json={"answers": {"income": 600000, "age": 22, "category": "OBC"}}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["result"] == "eligible"


@pytest.mark.anyio
async def test_eligibility_not_eligible(client):
    resp = await client.post(
        "/api/v1/policylens/documents/seed-001/eligibility/evaluate",
        json={"answers": {"income": 1200000, "age": 22, "category": "General"}}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["result"] == "not_eligible"


@pytest.mark.anyio
async def test_servicebot_run_requires_consent(client):
    resp = await client.post(
        "/api/v1/servicebot/runs",
        json={"service_id": "scholarship", "profile_id": "test-profile", "consent_given": False}
    )
    assert resp.status_code == 400


@pytest.mark.anyio
async def test_fixmycity_export_csv(client):
    resp = await client.get("/api/v1/fixmycity/export.csv")
    assert resp.status_code == 200
    assert "ticket_id" in resp.text

