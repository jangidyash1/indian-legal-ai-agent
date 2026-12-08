"""
Local Matter Vaults: Strict per-case directory and index isolation.
Ensures pleadings, orders, and OCR text from one client matter never mix with another.
"""

import json
import re
from pathlib import Path
from typing import Dict, List


class LocalMatterVault:
    def __init__(self, base_dir: str = ".legal_agent/vaults"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _sanitize_matter_id(matter_id: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_-]", "_", matter_id.strip())

    def create_or_open_vault(self, matter_id: str, forum: str, parties: str) -> Path:
        safe_id = self._sanitize_matter_id(matter_id)
        vault_path = self.base_dir / safe_id
        (vault_path / "originals").mkdir(parents=True, exist_ok=True)
        (vault_path / "ocr_text").mkdir(parents=True, exist_ok=True)

        manifest_path = vault_path / "manifest.json"
        if not manifest_path.exists():
            manifest = {
                "matter_id": matter_id,
                "forum": forum,
                "parties": parties,
                "documents": [],
            }
            manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return vault_path

    def list_vaults(self) -> List[Dict]:
        vaults = []
        for manifest in self.base_dir.glob("*/manifest.json"):
            vaults.append(json.loads(manifest.read_text(encoding="utf-8")))
        return vaults
