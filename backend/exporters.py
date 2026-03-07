from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path
from typing import List, Dict, Any

from .kids_content_strategy import CalendarOption, KidsCenterProfile


def export_calendar_to_csv(
    *,
    profile: KidsCenterProfile,
    calendar: CalendarOption,
    path: str | Path,
) -> Path:
    """
    Export a single 30-day calendar to CSV.

    Each row corresponds to one day/slot, with columns that are easy to filter in Excel.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames: List[str] = [
        "center_location",
        "center_sub_niche",
        "calendar_id",
        "calendar_label",
        "frequency_level",
        "day",
        "content_type",
        "pillar",
        "objective",
        "idea",
    ]

    profile_dict = asdict(profile)

    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for day in calendar["days"]:
            row: Dict[str, Any] = {
                "center_location": profile_dict.get("location", ""),
                "center_sub_niche": profile_dict.get("sub_niche", ""),
                "calendar_id": calendar.get("id", ""),
                "calendar_label": calendar.get("label", ""),
                "frequency_level": calendar.get("frequency_level", ""),
                "day": day.get("day", ""),
                "content_type": day.get("content_type", ""),
                "pillar": day.get("pillar", ""),
                "objective": day.get("objective", ""),
                "idea": day.get("idea", ""),
            }
            writer.writerow(row)

    return path
