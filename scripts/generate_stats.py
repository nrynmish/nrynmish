"""The stats card. Every figure is labelled with the time range it covers."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

import svg
from github_data import Day, ProfileData

HEIGHT = 330
SPARK_DAYS = 30


@dataclass(frozen=True)
class Streaks:
    current: int
    longest: int


def streaks(days: list[Day]) -> Streaks:
    """Runs of consecutive active days. A still-empty today does not break the run."""
    longest = run = 0
    previous: date | None = None
    for day in days:
        when = date.fromisoformat(day.date)
        contiguous = previous is not None and when - previous == timedelta(days=1)
        run = (run + 1 if contiguous else 1) if day.count else 0
        longest = max(longest, run)
        previous = when
    current = 0
    for day in reversed(days[:-1] if days and not days[-1].count else days):
        if not day.count:
            break
        current += 1
    return Streaks(current, longest)


def language_shares(data: ProfileData, limit: int = 6) -> list[tuple[str, float]]:
    """Share of code bytes across original public repositories, with the tail as Other."""
    sizes: Counter[str] = Counter()
    for repo in data.repos:
        if not repo.is_fork:
            sizes.update(repo.languages)
    total = sum(sizes.values())
    if not total:
        return []
    ranked = sorted(sizes.items(), key=lambda item: (-item[1], item[0]))
    shares = [(name, size / total) for name, size in ranked[:limit]]
    rest = sum(size for _, size in ranked[limit:])
    return shares + ([("Other", rest / total)] if rest else [])


def _tile(x: float, label: str, value: int, detail: str, span: str) -> str:
    return (
        svg.text(x, 42, label, "m", 12)
        + svg.text(x, 78, f"{value:,}", "b", 32)
        + svg.text(x, 100, detail, "", 12)
        + svg.text(x, 118, span, "m", 11)
    )


def _languages(data: ProfileData) -> str:
    originals = sum(not r.is_fork for r in data.repos)
    out = [
        svg.text(24, 170, "languages", "", 13),
        svg.text(24, 187, f"share of bytes, {originals} original public repos, now", "m", 11),
    ]
    shares = language_shares(data)
    peak = max((share for _, share in shares), default=1)
    for i, (name, share) in enumerate(shares):
        y = 210 + i * 16
        width = max(2.0, 190 * share / peak)
        out.append(
            svg.text(24, y, name, "m" if name == "Other" else "", 11)
            + f'<rect x="124" y="{y - 8}" width="{svg.num(width)}" height="8" rx="2" '
            f'fill="{"#3c4d57" if name == "Other" else svg.ACCENT}"/>'
            + svg.text(132 + width, y, f"{share:.1%}", "m", 11)
        )
    return "".join(out)


def _recent(data: ProfileData) -> str:
    days = data.days[-SPARK_DAYS:]
    total = sum(d.count for d in days)
    peak = max((d.count for d in days), default=0)
    left, base, step = 444, 296, 372 / SPARK_DAYS
    out = [
        svg.text(left, 170, "recent activity", "", 13),
        svg.text(left, 187, f"{total} contributions, last {len(days)} days", "m", 11),
        f'<path stroke="{svg.LINE}" d="M{left} {base + 0.5}H816"/>',
    ]
    peak_labelled = False
    for i, day in enumerate(days):
        if not day.count:
            continue
        x, h = left + i * step, 80 * day.count / peak
        out.append(
            f'<rect x="{svg.num(x)}" y="{svg.num(base - h)}" width="{svg.num(step - 2)}" '
            f'height="{svg.num(h)}" rx="2" fill="{svg.ACCENT}"/>'
        )
        if day.count == peak and not peak_labelled:
            peak_labelled = True
            out.append(svg.text(x + step / 2 - 1, base - h - 5, peak, "", 11, "middle"))
    for day, x, anchor in ((days[0], left, ""), (days[-1], 816, "end")):
        when = date.fromisoformat(day.date)
        out.append(svg.text(x, base + 16, f"{when.day} {when:%b}", "m", 11, anchor))
    return "".join(out)


def render(data: ProfileData) -> str:
    run = streaks(data.days)
    status = Counter(p.status for p in data.pull_requests)
    forks = sum(r.is_fork for r in data.repos)
    stars = sum(r.stars for r in data.repos if not r.is_fork)
    year = f"past {len(data.days)} days"
    total = sum(d.count for d in data.days)
    active = sum(d.count > 0 for d in data.days)
    in_review = status["open"] + status["draft"]
    tiles = [
        ("contributions", total, f"{active} active days", year),
        ("current streak", run.current, f"days, longest {run.longest}", year),
        (
            "pull requests",
            len(data.pull_requests),
            f"{status['merged']} merged, {in_review} open",
            "public, all time",
        ),
        (
            "public repos",
            len(data.repos),
            f"{len(data.repos) - forks} original, {forks} forks",
            "now",
        ),
        ("stars", stars, "on original repos", "now"),
    ]
    body = "".join(_tile(24 + i * 163, *tile) for i, tile in enumerate(tiles))
    body += f'<path stroke="{svg.LINE}" d="M24 142.5H816M420.5 160V312"/>'
    body += _languages(data) + _recent(data)
    desc = "; ".join(f"{label}: {value}, {detail} ({span})" for label, value, detail, span in tiles)
    return svg.document(HEIGHT, "GitHub stats", desc, "", body)
