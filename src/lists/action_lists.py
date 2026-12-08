"""
Actionable Legal Task & Registry Defect Lists.
Converts court orders, registry defect sheets, or contract reviews into
structured, deadline-tracked action items per matter folder.
"""

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


@dataclass
class LegalActionItem:
    item_id: str
    matter_id: str
    description: str
    due_date: str         # DD.MM.YYYY
    owner: str            # e.g., "Senior Counsel", "Junior", "Clerk"
    source_doc: str       # e.g., "Order dated 04.12.2026, para 6"
    status: str = "OPEN"  # OPEN | DONE


class MatterActionList:
    def __init__(self, storage_path: str = ".legal_agent/action_lists.json"):
        self.path = Path(storage_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def add_item(self, item: LegalActionItem) -> None:
        items = json.loads(self.path.read_text(encoding="utf-8"))
        items.append(asdict(item))
        self.path.write_text(json.dumps(items, indent=2), encoding="utf-8")

    def get_open_items(self, matter_id: str) -> List[dict]:
        items = json.loads(self.path.read_text(encoding="utf-8"))
        return [i for i in items if i["matter_id"] == matter_id and i["status"] == "OPEN"]
