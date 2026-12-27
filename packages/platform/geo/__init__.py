"""Jan Setu · Geo utilities."""
import math
from typing import Optional


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in metres between two GPS points."""
    R = 6_371_000  # Earth radius in metres
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometres between two GPS points."""
    return haversine_distance_m(lat1, lon1, lat2, lon2) / 1000.0


def is_duplicate(
    lat: float,
    lon: float,
    existing_tickets: list[dict],
    radius_m: float = 50,
) -> tuple[bool, Optional[str]]:
    """
    Check if a report is a duplicate of an existing open ticket within radius_m metres.
    Returns (is_dup, matching_ticket_id or None).
    """
    for ticket in existing_tickets:
        if ticket.get("status") in ("resolved", "closed"):
            continue
        dist = haversine_distance_m(lat, lon, ticket["lat"], ticket["lon"])
        if dist <= radius_m:
            return True, ticket["id"]
    return False, None


def find_duplicates_haversine(
    lat: float,
    lon: float,
    existing_tickets: list[dict],
    radius_km: float = 0.1,
) -> list[dict]:
    """Return all open tickets within radius_km kilometres of (lat, lon)."""
    matches = []
    radius_m = radius_km * 1000.0
    for ticket in existing_tickets:
        if ticket.get("status") in ("resolved", "closed"):
            continue
        dist = haversine_distance_m(lat, lon, ticket["lat"], ticket["lon"])
        if dist <= radius_m:
            matches.append({**ticket, "distance_m": round(dist, 1)})
    return matches
