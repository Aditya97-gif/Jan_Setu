"""
Jan Setu · ServiceBot — Profile Vault
──────────────────────────────────────
Encrypts and stores citizen profiles, maps fields to portal forms.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

# Fernet encryption (optional — graceful fallback if cryptography not installed)
try:
    from cryptography.fernet import Fernet
    _FERNET_AVAILABLE = True
except ImportError:
    _FERNET_AVAILABLE = False


class ProfileVault:
    """
    Encrypts citizen profiles at rest using Fernet symmetric encryption.
    Falls back to base64 encoding in environments without cryptography package.
    """

    def __init__(self, key: Optional[bytes] = None):
        if _FERNET_AVAILABLE:
            self._fernet = Fernet(key or Fernet.generate_key())
        else:
            self._fernet = None

    def encrypt(self, profile: Dict[str, Any]) -> bytes:
        data = json.dumps(profile, default=str).encode()
        if self._fernet:
            return self._fernet.encrypt(data)
        import base64
        return base64.b64encode(data)

    def decrypt(self, ciphertext: bytes) -> Dict[str, Any]:
        if self._fernet:
            data = self._fernet.decrypt(ciphertext)
        else:
            import base64
            data = base64.b64decode(ciphertext)
        return json.loads(data)


def map_fields(
    profile: Dict[str, Any],
    portal_fields: List[Dict[str, Any]],
) -> Dict[str, str]:
    """
    Map citizen profile fields to portal form fields using fuzzy name matching.
    portal_fields: list of {field: str, portal_label: str, type: str}
    Returns: {portal_field_name: value}
    """
    mapping: Dict[str, str] = {}
    profile_lower = {k.lower().replace(" ", "_"): v for k, v in profile.items()}

    for pf in portal_fields:
        field_name = pf.get("field", "")
        field_lower = field_name.lower().replace(" ", "_")

        # Exact match first
        if field_lower in profile_lower:
            mapping[field_name] = str(profile_lower[field_lower])
            continue

        # Fuzzy: try common aliases
        aliases = {
            "full_name": ["name", "citizen_name", "applicant_name", "holder_name"],
            "dob": ["date_of_birth", "birth_date", "birthdate"],
            "mobile": ["phone", "phone_number", "contact", "contact_number"],
            "bank_account": ["account_number", "bank_account_number"],
            "ifsc_code": ["ifsc", "bank_ifsc"],
            "annual_income": ["income", "yearly_income", "family_income"],
            "marks_percent": ["percentage", "marks", "score"],
            "land_area_acres": ["land_area", "area", "farm_area"],
            "farmer_name": ["name", "full_name", "applicant_name"],
            "licence_number": ["dl_number", "licence", "license_number"],
        }
        found = False
        for alias in aliases.get(field_lower, []):
            if alias in profile_lower:
                mapping[field_name] = str(profile_lower[alias])
                found = True
                break

        if not found and field_name in profile:
            mapping[field_name] = str(profile[field_name])

    return mapping

