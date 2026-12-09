from __future__ import annotations

import json
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen


USERNAME = "raviprasadchowdhary"
CONTRIBUTIONS_URL = (
    f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last"
)
CELL_SIZE = 10
GAP = 3
STEP = CELL_SIZE + GAP
LEFT = 18
TOP = 40

PALETTES = {
    "light": {
        "cells": ("#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"),
        "text": "#57606a",
        "signal": "#6d28d9",
    },
    "dark": {
        "cells": ("#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"),
        "text": "#8b949e",
        "signal": "#84cc16",
    },
}


def fetch_contributions() -> tuple[dict[date, tuple[int, int]], int]:
    request = Request(
        CONTRIBUTIONS_URL,
        headers={"User-Agent": "contribution-activity-generator"},
    )
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)

    contributions = {
        date.fromisoformat(item["date"]): (int(item["level"]), int(item["count"]))
        for item in payload["contributions"]
    }
    if not contributions:
        raise ValueError("The contribution API returned no daily data.")

    return contributions, int(payload["total"]["lastYear"])


def render_svg(
    contributions: dict[date, tuple[int, int]],
    total: int,
    theme: str,
) -> str:
    first_day = min(contributions)
    last_day = max(contributions)
    week_start = first_day - timedelta(days=(first_day.weekday() + 1) % 7)
    week_end = last_day + timedelta(days=(5 - last_day.weekday()) % 7)
    day_count = (week_end - week_start).days + 1
    columns = day_count // 7
    width = LEFT * 2 + columns * STEP - GAP
    height = TOP + 7 * STEP - GAP + 28
    palette = PALETTES[theme]
    cells = palette["cells"]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        "<title>Animated pulses highlighting active GitHub contribution days</title>",
        f'<text x="{LEFT}" y="14" fill="{palette["text"]}" font-family="sans-serif" font-size="10">CONTRIBUTIONS / LAST YEAR</text>',
        f'<text x="{width - LEFT}" y="14" fill="{palette["text"]}" font-family="sans-serif" font-size="10" text-anchor="end">{total:,} contributions</text>',
    ]

    days = [week_start + timedelta(days=offset) for offset in range(day_count)]
    for day in days:
        if day.day == 1:
            column = (day - week_start).days // 7
            x = LEFT + column * STEP
            parts.append(
                f'<text x="{x}" y="{TOP - 6}" fill="{palette["text"]}" font-family="sans-serif" font-size="9">{escape(day.strftime("%b"))}</text>'
            )

    for offset, day in enumerate(days):
        column, row = divmod(offset, 7)
        level, count = contributions.get(day, (0, 0))
        if not 0 <= level < len(cells):
            raise ValueError(f"Unexpected contribution level {level} on {day}.")
        x = LEFT + column * STEP
        y = TOP + row * STEP
        parts.append(
            f'<rect x="{x}" y="{y}" width="{CELL_SIZE}" height="{CELL_SIZE}" rx="2" fill="{cells[level]}">'
            f"<title>{day.isoformat()}: {count} contributions</title></rect>"
        )

    active_days = sorted(
        (
            (count, day)
            for day, (_, count) in contributions.items()
            if count > 0
        ),
        reverse=True,
    )[:3]
    for index, (_, day) in enumerate(active_days):
        offset = (day - week_start).days
        column, row = divmod(offset, 7)
        cx = LEFT + column * STEP + CELL_SIZE / 2
        cy = TOP + row * STEP + CELL_SIZE / 2
        delay = index * 0.65
        parts.extend(
            [
                f'<circle cx="{cx}" cy="{cy}" r="3" fill="none" stroke="{palette["signal"]}" stroke-width="1.5">',
                f'<animate attributeName="r" values="3;12" dur="2.6s" begin="{delay}s" repeatCount="indefinite"/>',
                f'<animate attributeName="opacity" values="0.95;0" dur="2.6s" begin="{delay}s" repeatCount="indefinite"/>',
                "</circle>",
                f'<circle cx="{cx}" cy="{cy}" r="2" fill="{palette["signal"]}" opacity="0.95"/>',
            ]
        )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    contributions, total = fetch_contributions()
    assets = Path(__file__).resolve().parents[1] / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for theme in PALETTES:
        output = assets / f"activity-signal-{theme}.svg"
        output.write_text(
            render_svg(contributions, total, theme),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
