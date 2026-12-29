"""Commit City: the contribution calendar drawn as a skyline.

Ground plan, in tiles: ``u`` runs along the weeks (oldest at the left), ``v``
runs from Sunday (back) to Saturday (front). Repository towers stand on their
own row behind the weeks, across a street.
"""

from __future__ import annotations

import math
from collections import Counter
from datetime import date, timedelta

import svg
from github_data import ProfileData, RepoCommits

HEIGHT = 400
ORIGIN = (46.0, 304.0)
WEEK = (13.35, -2.5)  # screen offset of one week
DAY = (8.6, 6.4)  # screen offset of one weekday
TOWER_BACK, TOWER_FRONT = -3.6, -1.9
RECENT_DAYS = 30
MAX_BUILDING, MAX_TOWER = 96.0, 78.0

STYLE = (
    ".l{fill:#171c22}.f{fill:#0f1317}.r0{fill:#0e1216;stroke:#262d35;stroke-width:.5}"
    ".r1{fill:#29323a}.r2{fill:#3c4d57}.r3{fill:#5d8a95}.r4{fill:#a9e8f2}"
    ".w{fill:none;stroke-width:1.6}.w1{stroke:#48555f}.w2{stroke:#7893a0}"
    ".w3{stroke:#8fd3df}.w4{stroke:#e2fcff}"
    ".tl{fill:#1b2128}.tf{fill:#12161b}.tr{fill:#2b333b}"
    ".hot .tl{fill:#15282e}.hot .tf{fill:#0e1c21}.hot .tr{fill:#6fd3e3}"
    ".g{stroke:#1a2026;fill:none}.gm{stroke:#38434d;fill:none}"
    ".k{animation:k 5s infinite}.k1{animation-delay:-1.3s}.k2{animation-delay:-2.9s}"
    ".k3{animation-duration:7s;animation-delay:-4s}"
    "@keyframes k{0%,41%,47%,100%{opacity:1}43%,45%{opacity:.12}}"
    ".s{fill:#cfd8de;animation:s 6s ease-in-out infinite}.s1{animation-delay:-2s}"
    ".s2{animation-delay:-4s}@keyframes s{50%{opacity:.2}}"
    ".p{animation:p 3s ease-in-out infinite}@keyframes p{50%{opacity:.35}}"
    ".c{stroke:#6fd3e3;stroke-width:1.3;fill:none;stroke-dasharray:4 58;"
    "animation:c 9s linear infinite}@keyframes c{to{stroke-dashoffset:-620}}"
    ".h{paint-order:stroke;stroke:#0a0c0f;stroke-width:3px;stroke-linejoin:round}"
)


def project(u: float, v: float, z: float = 0) -> tuple[float, float]:
    return (
        ORIGIN[0] + u * WEEK[0] + v * DAY[0],
        ORIGIN[1] + u * WEEK[1] + v * DAY[1] - z,
    )


def polygon(*points: tuple[float, float]) -> str:
    return "M" + "L".join(f"{svg.num(x)} {svg.num(y)}" for x, y in points) + "z"


def building_height(count: int, peak: int) -> float:
    """Zero stays flat; a power scale keeps one busy day from dwarfing the rest."""
    if count <= 0 or peak <= 0:
        return 0.0
    return 7 + (MAX_BUILDING - 7) * math.pow(min(count, peak) / peak, 0.7)


def place_days(data: ProfileData) -> list[tuple[int, int, date, int, int]]:
    """Return (week, weekday, date, count, level), with weeks starting on Sunday."""
    placed = []
    first = date.fromisoformat(data.days[0].date)
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    for day in data.days:
        when = date.fromisoformat(day.date)
        week, weekday = divmod((when - sunday).days, 7)
        placed.append((week, weekday, when, day.count, day.level))
    return placed


def pick_towers(data: ProfileData, exclude: list[str], limit: int) -> list[RepoCommits]:
    """The repositories with most commits, ordered so the latest work is on the right."""
    ranked = sorted(
        (r for r in data.repo_commits if r.repo not in exclude), key=lambda r: (-r.commits, r.repo)
    )
    return sorted(ranked[:limit], key=lambda r: (r.last_commit, r.repo))


def merged_by_date(data: ProfileData) -> Counter[str]:
    return Counter(p.merged_at for p in data.pull_requests if p.status == "merged")


def _box(
    u0: float, u1: float, v0: float, v1: float, h: float, classes: tuple[str, str, str]
) -> str:
    left, front, roof = classes
    a, b, c = project(u0, v0), project(u0, v1), project(u1, v1)
    at, bt, ct, dt = (project(u, v, h) for u, v in ((u0, v0), (u0, v1), (u1, v1), (u1, v0)))
    return (
        f'<path class="{left}" d="{polygon(a, b, bt, at)}"/>'
        f'<path class="{front}" d="{polygon(b, c, ct, bt)}"/>'
        f'<path class="{roof}" d="{polygon(at, bt, ct, dt)}"/>'
    )


def _windows(
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    h: float,
    columns: tuple[int, int],
    lit: float,
    level: int,
    seed: str,
) -> str:
    """Lit windows on both visible walls. A few flicker; which ones is fixed by the seed."""
    steady: list[str] = []
    flicker: list[str] = []
    rows = int((h - 3) // 5)
    for wall, count in enumerate(columns):
        for column in range(count):
            t = (column + 0.5) / count
            u, v = (u0, v0 + (v1 - v0) * t) if wall == 0 else (u0 + (u1 - u0) * t, v1)
            for row in range(rows):
                if svg.noise(seed, wall, column, row) > lit:
                    continue
                x, y = project(u, v, 3 + row * 5)
                path = f"M{svg.num(x)} {svg.num(y)}v-2.6"
                (flicker if svg.noise(seed, "k", wall, column, row) < 0.05 else steady).append(path)
    out = f'<path class="w w{level}" d="{"".join(steady)}"/>' if steady else ""
    if flicker:
        phase = int(svg.noise(seed, "phase") * 4)
        out += f'<path class="w w{level} k k{phase}" d="{"".join(flicker)}"/>'
    return out


def _diamond(x: float, y: float) -> str:
    return f"M{svg.num(x)} {svg.num(y - 4)}l3 4l-3 4l-3-4z"


def _landmark(u: float, v: float, h: float, merges: int) -> str:
    """A mast with one diamond per PR merged that day (at most three are drawn)."""
    x, y = project(u, v, h)
    shown = min(merges, 3)
    top = y - 10 - shown * 9
    diamonds = "".join(_diamond(x, top + 4 + i * 9) for i in range(shown))
    return (
        f'<path stroke="#fff" stroke-width=".8" d="M{svg.num(x)} {svg.num(y)}V{svg.num(top)}"/>'
        f'<path class="p" fill="#fff" d="{diamonds}"/>'
    )


def _sky() -> str:
    out = []
    for i in range(90):
        x = 16 + svg.noise("x", i) * 808
        skyline = project((x - ORIGIN[0]) / WEEK[0], TOWER_BACK)[1] - MAX_TOWER - 34
        y = 12 + svg.noise("y", i) * 210
        if y > skyline or (x < 300 and y < 92) or math.hypot(x - 398, y - 49) < 24:
            continue
        r = 0.5 + svg.noise("r", i) * 0.7
        out.append(f'<circle class="s s{i % 3}" cx="{svg.num(x)}" cy="{svg.num(y)}" r="{r:.1f}"/>')
    out.append('<path fill="#dfe6ea" d="M398 34a15 15 0 1 0 14 21a12.5 12.5 0 0 1-14-21z"/>')
    return "".join(out)


def _ground(placed: list[tuple[int, int, date, int, int]], weeks: int) -> str:
    back, front = project(0, -0.85), project(weeks, -0.85)
    lots = "".join(
        polygon(
            *(
                project(w + a, d + b)
                for a, b in ((0.12, 0.12), (0.12, 0.88), (0.88, 0.88), (0.88, 0.12))
            )
        )
        for w, d, _, count, _ in placed
        if count == 0
    )
    edge = polygon(project(0, 7.25), project(weeks, 7.25))[:-1]
    street = f"M{svg.num(back[0])} {svg.num(back[1])}L{svg.num(front[0])} {svg.num(front[1])}"
    return (
        f'<path class="r0" d="{lots}"/><path class="gm" d="{edge}"/>'
        f'<path class="g" d="{street}"/><path class="c" d="{street}"/>'
    )


def _months(placed: list[tuple[int, int, date, int, int]]) -> str:
    out, last_week = [], -9
    for week, _, when, _, _ in placed:
        if when.day != 1 or week - last_week < 3:
            continue
        last_week = week
        x, y = project(week + 0.1, 7.25)
        label = when.strftime("%b").upper()
        out.append(
            f'<path class="gm" d="M{svg.num(x)} {svg.num(y)}l3.4 2.6"/>'
            + svg.text(x + 4, y + 13, label, "m", 10)
        )
    return "".join(out)


def _towers(data: ProfileData, towers: list[RepoCommits], weeks: int) -> str:
    if not towers:
        return ""
    peak = max(t.commits for t in towers)
    recent = (date.fromisoformat(data.as_of) - timedelta(days=RECENT_DAYS)).isoformat()
    slot = weeks / len(towers)
    out = []
    for i in reversed(range(len(towers))):  # far (right) to near (left)
        tower = towers[i]
        hot = tower.last_commit >= recent
        h = 26 + (MAX_TOWER - 26) * math.sqrt(tower.commits / peak)
        u0 = slot * i + slot / 2 - 1.3
        u1 = u0 + 2.6
        x, y = project((u0 + u1) / 2, (TOWER_BACK + TOWER_FRONT) / 2, h)
        mast = f'<path stroke="#56626c" d="M{svg.num(x)} {svg.num(y)}v-9"/>'
        if hot:
            mast += f'<circle class="p" cx="{svg.num(x)}" cy="{svg.num(y - 10)}" r="1.8" fill="#6fd3e3"/>'
        name = tower.repo.split("/")[1]
        name = name if len(name) <= 13 else name[:12] + "…"
        out.append(
            f'<g class="{"hot" if hot else "cold"}">'
            + _box(u0, u1, TOWER_BACK, TOWER_FRONT, h, ("tl", "tf", "tr"))
            + _windows(u0, u1, TOWER_BACK, TOWER_FRONT, h, (3, 6), 0.5, 3 if hot else 1, tower.repo)
            + mast
            + svg.text(x, y - 16, name, "h a" if hot else "h", 11, "middle")
            + "</g>"
        )
    return "".join(out)


def _buildings(placed: list[tuple[int, int, date, int, int]], merged: Counter[str]) -> str:
    peak = max((count for *_, count, _ in placed), default=0)
    out, landmarks = [], []
    for week, weekday, when, count, level in sorted(placed, key=lambda p: (p[1], -p[0])):
        u0, u1, v0, v1 = week + 0.1, week + 0.9, weekday + 0.12, weekday + 0.88
        h = building_height(count, peak)
        if h:
            out.append(_box(u0, u1, v0, v1, h, ("l", "f", f"r{level}")))
            out.append(_windows(u0, u1, v0, v1, h, (2, 3), 0.72, max(level, 1), when.isoformat()))
        if merged[when.isoformat()]:
            landmarks.append(_landmark(week + 0.5, weekday + 0.5, h, merged[when.isoformat()]))
    return "".join(out + landmarks)  # landmarks last, so no building hides one


def _legend() -> str:
    x, y = 560.0, 316.0
    out = [svg.text(x, y, "contributions / day", "m", 11), svg.text(x + 140, y, "0", "m", 11)]
    for level in range(5):
        out.append(
            f'<rect class="r{level}" x="{svg.num(x + 152 + level * 15)}" y="{y - 9}" width="11" height="11"/>'
        )
    out.append(svg.text(x + 230, y, "more", "m", 11))
    out.append(f'<path fill="#fff" d="{_diamond(x + 4, y + 18)}"/>')
    out.append(svg.text(x + 16, y + 22, "day a pull request was merged", "m", 11))
    out.append(f'<rect x="{svg.num(x)}" y="{y + 35}" width="8" height="11" fill="#2b333b"/>')
    out.append(svg.text(x + 16, y + 44, "repository, taller = more commits", "m", 11))
    out.append(f'<rect x="{svg.num(x)}" y="{y + 57}" width="8" height="11" fill="#6fd3e3"/>')
    out.append(svg.text(x + 16, y + 66, f"committed to in the last {RECENT_DAYS} days", "m", 11))
    return "".join(out)


def human_date(iso: str) -> str:
    when = date.fromisoformat(iso)
    return f"{when.day} {when:%b %Y}"


def render(data: ProfileData, exclude: list[str], tower_limit: int) -> str:
    placed = place_days(data)
    weeks = placed[-1][0] + 1
    total = sum(d.count for d in data.days)
    span = f"{human_date(data.days[0].date)} – {human_date(data.days[-1].date)}"
    towers = pick_towers(data, exclude, tower_limit)
    body = (
        _sky()
        + svg.text(24, 38, "COMMIT CITY", "b", 20)
        + svg.text(24, 60, f"{total:,} contributions", "a", 13)
        + svg.text(24, 78, span, "m", 11)
        + _ground(placed, weeks)
        + _towers(data, towers, weeks)
        + _buildings(placed, merged_by_date(data))
        + _months(placed)
        + _legend()
    )
    desc = (
        f"{total} contributions by {data.login}, {span}, as a night skyline. "
        "Each week is a block and each day a building. Repository towers: "
        + ", ".join(f"{t.repo} ({t.commits} commits)" for t in towers)
        + "."
    )
    return svg.document(HEIGHT, "Commit City", desc, STYLE, body)
