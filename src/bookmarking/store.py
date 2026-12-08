"""
Local Matter & Precedent Bookmarking Store.
Pins verified citations, statutory provisions, and annexure page references per case.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


class MatterBookmarkStore:
    def __init__(self, storage_path: str = ".legal_agent/bookmarks.json"):
        self.path = Path(storage_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write([])

    def _read(self) -> List[Dict]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, records: List[Dict]) -> None:
        self.path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")

    def add_bookmark(
        self,
        matter_id: str,
        title: str,
        category: str,  # e.g., "JUDGMENT", "STATUTE", "ANNEXURE"
        reference: str,  # e.g., "(1978) 1 SCC 248" or "Annexure P-4, p. 42"
        quote_or_note: str,
        verified: bool = False,
        tags: Optional[List[str]] = None,
    ) -> Dict:
        records = self._read()
        entry = {
            "id": f"BM-{len(records) + 1:04d}",
            "matter_id": matter_id,
            "title": title,
            "category": category.upper(),
            "reference": reference,
            "quote_or_note": quote_or_note,
            "verified": verified,
            "tags": tags or [],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        records.append(entry)
        self._write(records)
        return entry

    def list_by_matter(self, matter_id: str, verified_only: bool = False) -> List[Dict]:
        records = self._read()
        return [
            r for r in records
            if r["matter_id"] == matter_id and (not verified_only or r["verified"])
        ]
