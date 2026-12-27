"""
Jan Setu · ServiceBot — Service Catalog
─────────────────────────────────────────
YAML-based service catalog definitions.
"""
import yaml
from pathlib import Path
from typing import Dict, Any

CATALOG_DIR = Path(__file__).parent / "catalog"


def load_service(service_id: str) -> Dict[str, Any]:
    """Load service definition from YAML catalog."""
    path = CATALOG_DIR / f"{service_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Service catalog not found: {service_id}")
    with open(path) as f:
        return yaml.safe_load(f)


def list_services() -> list:
    """List all available services."""
    if not CATALOG_DIR.exists():
        return []
    services = []
    for yaml_file in CATALOG_DIR.glob("*.yaml"):
        try:
            data = load_service(yaml_file.stem)
            services.append({
                "service_id": yaml_file.stem,
                "name": data.get("name", yaml_file.stem),
                "description": data.get("description", ""),
                "category": data.get("category", "general"),
                "portal_url": data.get("portal_url", ""),
                "estimated_minutes": data.get("estimated_minutes", 10),
            })
        except Exception:
            pass
    return services

