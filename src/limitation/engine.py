"""
Deterministic limitation and deadline calculator.

Computes the last day of a limitation period by rule, not by a language model, and
explains every step so a lawyer can check it.

Rules applied:
- The day from which the period is reckoned is excluded (s. 12(1), Limitation Act, 1963).
  Counting from the next day means a period ends on the corresponding date: 3 months from
  10 January ends on 10 April; 30 days from 1 March ends on 31 March.
- Months and years are calendar months and years (s. 3(35), General Clauses Act, 1897,
  British calendar). If the corresponding date does not exist (31 January + 1 month), the
  last day of that month is used, and the result is flagged for checking.
- Time the user marks as excludable (for example, time taken to obtain a certified copy,
  s. 12(2)-(4)) is added day for day.
- If the court is closed on the last day, the filing may be made on the day it reopens
  (s. 4, Limitation Act). The closed days must be supplied by the user from the court's
  own calendar; the tool does not guess holidays.

Usage:
    python -m src.limitation.engine --preset ARB_34_3 --start 2026-01-10
    python -m src.limitation.engine --start 2026-01-10 --days 90 --closed 2026-04-10
"""

from __future__ import annotations

import argparse
import calendar
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "data" / "limitation_periods.json"


@dataclass
class Period:
    years: int = 0
    months: int = 0
    days: int = 0

    def describe(self) -> str:
        parts = []
        for value, unit in ((self.years, "year"), (self.months, "month"), (self.days, "day")):
            if value:
                parts.append(f"{value} {unit}{'s' if value != 1 else ''}")
        return ", ".join(parts) or "0 days"


@dataclass
class DeadlineResult:
    start: date
    period: Period
    period_end: date
    excluded_days: int
    last_day: date
    steps: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    source: Optional[str] = None
    verification_status: Optional[str] = None


def add_calendar_months(d: date, months: int) -> Tuple[date, bool]:
    """Adds calendar months; returns (date, clamped) where clamped means the day was adjusted."""
    total = d.month - 1 + months
    year, month = d.year + total // 12, total % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last)), d.day > last


def compute_deadline(
    start: date,
    period: Period,
    excluded_ranges: Iterable[Tuple[date, date]] = (),
    closed_days: Iterable[date] = (),
    source: Optional[str] = None,
    verification_status: Optional[str] = None,
) -> DeadlineResult:
    steps: List[str] = []
    warnings: List[str] = []

    steps.append(
        f"Start date {start.isoformat()} is excluded (s. 12(1), Limitation Act); "
        f"the period of {period.describe()} runs from {(start + timedelta(days=1)).isoformat()}."
    )

    end, clamped = add_calendar_months(start, period.years * 12 + period.months)
    if clamped:
        warnings.append(
            f"The corresponding date does not exist in that month; the last day of the month "
            f"({end.isoformat()}) was used. Check the case law on month-end computation."
        )
    end = end + timedelta(days=period.days)
    steps.append(f"Period expires on {end.isoformat()}.")

    excluded = 0
    for a, b in excluded_ranges:
        if b < a:
            raise ValueError(f"Excluded range ends before it starts: {a} to {b}")
        days = (b - a).days + 1
        excluded += days
        steps.append(f"Excluded {days} day(s) from {a.isoformat()} to {b.isoformat()} (both inclusive).")
    if excluded:
        end = end + timedelta(days=excluded)
        steps.append(f"Period end after exclusions: {end.isoformat()}.")

    period_end = end
    closed = set(closed_days)
    last_day = end
    while last_day in closed:
        last_day += timedelta(days=1)
    if last_day != end:
        steps.append(
            f"Court closed on {end.isoformat()}; filing may be made on the reopening day "
            f"{last_day.isoformat()} (s. 4, Limitation Act)."
        )
    if not closed:
        warnings.append(
            "No court closures were supplied. If the court is closed on the last day, s. 4 of the "
            "Limitation Act may extend it; check the court's calendar."
        )

    return DeadlineResult(
        start=start,
        period=period,
        period_end=period_end,
        excluded_days=excluded,
        last_day=last_day,
        steps=steps,
        warnings=warnings,
        source=source,
        verification_status=verification_status,
    )


def load_presets(dataset_path: Optional[str] = None) -> dict:
    path = Path(dataset_path) if dataset_path else DEFAULT_DATASET
    data = json.loads(path.read_text(encoding="utf-8"))
    return {p["id"]: p for p in data["periods"]}


def compute_from_preset(
    preset_id: str,
    start: date,
    excluded_ranges: Iterable[Tuple[date, date]] = (),
    closed_days: Iterable[date] = (),
    dataset_path: Optional[str] = None,
) -> DeadlineResult:
    preset = load_presets(dataset_path)[preset_id]
    result = compute_deadline(
        start,
        Period(**preset["period"]),
        excluded_ranges,
        closed_days,
        source=preset["source"],
        verification_status=preset["verification_status"],
    )
    result.steps.insert(0, f"{preset['description']} ({preset['source']}); runs from: {preset['starts_from']}.")
    if preset.get("condonable_extension"):
        result.warnings.append(f"Extension: {preset['condonable_extension']}.")
    if preset.get("extension"):
        outer = result.period_end + timedelta(**preset["extension"])
        result.warnings.append(f"Outer limit with the extension: {outer.isoformat()} (no s. 4 adjustment applied).")
    return result


def _parse_range(value: str) -> Tuple[date, date]:
    a, b = value.split(":")
    return date.fromisoformat(a), date.fromisoformat(b)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the last day of a limitation period")
    parser.add_argument("--start", required=True, help="Date from which the period is reckoned (YYYY-MM-DD)")
    parser.add_argument("--preset", help="Preset id from data/limitation_periods.json")
    parser.add_argument("--years", type=int, default=0)
    parser.add_argument("--months", type=int, default=0)
    parser.add_argument("--days", type=int, default=0)
    parser.add_argument("--exclude", action="append", default=[], help="Excluded range START:END (inclusive)")
    parser.add_argument("--closed", action="append", default=[], help="Court closed date (repeatable)")
    parser.add_argument("--list", action="store_true", help="List presets and exit")
    args = parser.parse_args()

    if args.list:
        for pid, p in load_presets().items():
            print(f"{pid}: {p['description']} [{p['source']}] ({p['verification_status']})")
        return

    start = date.fromisoformat(args.start)
    excluded = [_parse_range(r) for r in args.exclude]
    closed = [date.fromisoformat(c) for c in args.closed]
    if args.preset:
        result = compute_from_preset(args.preset, start, excluded, closed)
    else:
        result = compute_deadline(start, Period(args.years, args.months, args.days), excluded, closed)

    for s in result.steps:
        print(f"- {s}")
    print(f"\nLAST DAY: {result.last_day.isoformat()}")
    if result.verification_status:
        print(f"Preset status: {result.verification_status}")
    for w in result.warnings:
        print(f"! {w}")
    print("\nThis is a calculation aid. Check the period, its starting point and the court calendar.")


if __name__ == "__main__":
    main()
