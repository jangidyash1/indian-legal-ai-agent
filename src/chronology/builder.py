"""
Automated Facts & List of Dates (Chronology) Builder for Indian Pleadings.
Extracts dated events from local OCR pages and formats them into a court-ready
List of Dates with verified annexure page citations.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class ChronologyEvent:
    date: str                 # ISO or DD.MM.YYYY (standard Indian court format)
    event_description: str
    source_reference: str     # e.g., "Annexure P-3, p. 28"
    verified: bool = False


def format_list_of_dates(events: List[ChronologyEvent]) -> str:
    """
    Renders a Markdown List of Dates table ready for insertion into an
    Indian High Court Writ Petition or Supreme Court SLP Synopsis.
    """
    sorted_events = sorted(events, key=lambda e: e.date)
    lines = [
        "| Date | Event | Annexure / Page | Status |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for ev in sorted_events:
        status = "Verified" if ev.verified else "Check Source"
        lines.append(
            f"| {ev.date} | {ev.event_description.strip()} | {ev.source_reference} | {status} |"
        )
    return "\n".join(lines)
