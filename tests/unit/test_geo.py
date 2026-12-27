"""Unit tests — Geo utilities."""
import pytest
from packages.platform.geo import haversine_distance_m, is_duplicate


def test_haversine_same_point():
    dist = haversine_distance_m(28.614, 77.209, 28.614, 77.209)
    assert dist == pytest.approx(0.0, abs=0.01)


def test_haversine_known_distance():
    # Delhi to Mumbai ~1150 km
    dist = haversine_distance_m(28.614, 77.209, 19.076, 72.877)
    assert 1_100_000 < dist < 1_200_000


def test_duplicate_detection():
    tickets = [
        {"id": "TKT-001", "lat": 28.614, "lon": 77.209, "status": "open"},
    ]
    is_dup, match = is_duplicate(28.6140, 77.2090, tickets, radius_m=50)
    assert is_dup
    assert match == "TKT-001"


def test_no_duplicate_far():
    tickets = [
        {"id": "TKT-001", "lat": 28.614, "lon": 77.209, "status": "open"},
    ]
    is_dup, match = is_duplicate(28.700, 77.300, tickets, radius_m=50)
    assert not is_dup
    assert match is None


def test_no_duplicate_resolved():
    tickets = [
        {"id": "TKT-001", "lat": 28.614, "lon": 77.209, "status": "resolved"},
    ]
    is_dup, match = is_duplicate(28.6140, 77.2090, tickets, radius_m=50)
    assert not is_dup  # resolved tickets don't count

