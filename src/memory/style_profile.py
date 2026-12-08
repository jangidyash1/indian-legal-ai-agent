"""
Local Practitioner Memory & Drafting Style Profile.
Stores lawyer-specific formatting, citation, and chamber preferences locally.
"""

import json
from pathlib import Path
from typing import Dict


DEFAULT_STYLE_PROFILE: Dict[str, str] = {
    "chambers_name": "",
    "enrolment_number": "",
    "preferred_citation_style": "SCC > INSC > AIR > High Court Neutral",
    "date_format": "DD.MM.YYYY",
    "language_variant": "Indian/British English",
    "drafting_tone": "Formal, concise, numbered paragraphs with verifiable citations only",
}


def load_style_profile(path: str = ".legal_agent/style_profile.json") -> Dict[str, str]:
    profile_path = Path(path)
    if not profile_path.exists():
        profile_path.parent.mkdir(parents=True, exist_ok=True)
        profile_path.write_text(json.dumps(DEFAULT_STYLE_PROFILE, indent=2), encoding="utf-8")
        return DEFAULT_STYLE_PROFILE.copy()
    return json.loads(profile_path.read_text(encoding="utf-8"))
