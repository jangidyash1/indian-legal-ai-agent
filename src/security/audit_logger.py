"""
Local Append-Only Audit Logger for Privileged Legal Work.
Records model routing, strict-local enforcement, and citation verification results
without logging confidential client document text.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


class LegalAuditLogger:
    def __init__(self, log_path: str = ".legal_agent/audit_log.jsonl"):
        self.path = Path(log_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(self, event_type: str, metadata: Dict[str, Any]) -> None:
        record = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "metadata": metadata,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
