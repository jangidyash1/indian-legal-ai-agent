"""
Matter folders: one isolated local folder per case.

Keeps pleadings, orders and OCR text from one client matter separate from every other
matter, with a small manifest describing the matter.
"""

import json
import re
from pathlib import Path
from typing import Dict, List


class LocalMatterFolder:
    def __init__(self, base_dir: str = ".legal_agent/matters"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_id(matter_id: str) -> str:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "_", matter_id.strip())
        if not safe.strip("_"):
            raise ValueError("matter_id must contain letters or digits")
        return safe

    def create_or_open(self, matter_id: str, forum: str = "", parties: str = "") -> Path:
        path = self.base_dir / self._safe_id(matter_id)
        (path / "originals").mkdir(parents=True, exist_ok=True)
        (path / "ocr_text").mkdir(parents=True, exist_ok=True)
        manifest = path / "manifest.json"
        if not manifest.exists():
            manifest.write_text(
                json.dumps({"matter_id": matter_id, "forum": forum, "parties": parties, "documents": []}, indent=2),
                encoding="utf-8",
            )
        return path

    def list_matters(self) -> List[Dict]:
        return [json.loads(m.read_text(encoding="utf-8")) for m in sorted(self.base_dir.glob("*/manifest.json"))]
