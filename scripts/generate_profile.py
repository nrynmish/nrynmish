"""Regenerate every generated part of the profile.

    GITHUB_TOKEN=$(gh auth token) python scripts/generate_profile.py

Everything is rendered and validated in memory first, so a failure part-way
leaves the committed assets as they were. Files are written only if they changed.
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import generate_city
import generate_stats
import svg
from github_data import GitHubError, ProfileData, PullRequest, fetch, token_from_env

ROOT = Path(__file__).resolve().parent.parent
STATUS = {"merged": "● merged", "open": "○ open", "draft": "◌ draft"}
CHAR = 0.6  # advance width of a monospace glyph, in ems


# --- SVG panels ------------------------------------------------------------------


def _title_bar(title: str) -> str:
    dots = "".join(f'<circle cx="{20 + i * 16}" cy="17" r="4.5" fill="#2b333b"/>' for i in range(3))
    return (
        dots
        + svg.text(420, 21, title, "m", 11, "middle")
        + f'<path stroke="{svg.LINE}" d="M0 34.5H840"/>'
    )


def render_hero(identity: dict[str, Any]) -> str:
    """Name, handle and a typing line whose cursor uncovers one phrase at a time."""
    phrases: list[str] = identity["typing"]
    size, left, top = 17, 46, 158
    seconds = 4 * len(phrases)
    share = 100 / len(phrases)
    style = (
        ".q{opacity:0}.q:first-of-type{opacity:1}"
        f".q{{animation:q {seconds}s infinite}}"
        f"@keyframes q{{0%,{share - 0.01:.2f}%{{opacity:1}}{share:.2f}%,100%{{opacity:0}}}}"
        f".v{{transform:translateX(var(--w));animation:v {seconds}s infinite}}"
        f"@keyframes v{{0%{{transform:none}}{share * 0.4:.2f}%,{share * 0.85:.2f}%"
        f"{{transform:translateX(var(--w))}}{share:.2f}%,100%{{transform:none}}}}"
        ".u{animation:u 1s steps(1) infinite}@keyframes u{50%{opacity:0}}"
    )
    typing = ""
    for i, phrase in enumerate(phrases):
        width = round(len(phrase) * size * CHAR, 1)
        # A negative delay starts every phrase mid-cycle, so only one is ever visible.
        delay = f"animation-delay:{i * 4 - seconds}s"
        typing += (
            f'<g class="q" style="{delay}">'
            f'<text x="{left}" y="{top}" font-size="{size}" textLength="{width}">{svg.esc(phrase)}</text>'
            f'<g class="v" style="--w:{width}px;{delay};animation-timing-function:steps({len(phrase)})">'
            f'<rect x="{left}" y="{top - 18}" width="{width + 14}" height="26" fill="{svg.BG}"/>'
            f'<rect class="u" x="{left + 2}" y="{top - 14}" width="9" height="18" fill="{svg.ACCENT}"/>'
            "</g></g>"
        )
    body = (
        _title_bar(f"{identity['login']}@github: ~")
        + svg.text(24, 92, identity["name"], "b", 42)
        + svg.text(816, 92, f"@{identity['login']}", "a", 17, "end")
        + svg.text(24, 124, identity["intro"], "", 15)
        + svg.text(24, top, ">", "a", size)
        + f'<clipPath id="c"><rect x="{left}" y="{top - 20}" width="770" height="30"/></clipPath>'
        + f'<g clip-path="url(#c)">{typing}</g>'
        + svg.text(24, 190, "  /  ".join(identity["areas"]), "m", 13)
    )
    desc = f"{identity['intro']} {'; '.join(phrases)}."
    return svg.document(210, f"{identity['name']} (@{identity['login']})", desc, style, body)


def _rover() -> str:
    """Line drawing of a ground vehicle with a sweeping lidar."""
    arcs = "".join(
        f'<path class="z z{i}" d="M{200 + r * 0.8:.1f} {118 - r * 0.6:.1f}a{r} {r} 0 0 1 0 {r * 1.2:.1f}"/>'
        for i, r in enumerate((22, 36, 50))
    )
    wheels = "".join(
        f'<circle cx="{x}" cy="222" r="21"/><circle cx="{x}" cy="222" r="7"/>'
        f'<path class="o" style="transform-origin:{x}px 222px" d="M{x} 201v8M{x} 235v8M{x - 21} 222h8M{x + 13} 222h8"/>'
        for x in (82, 146, 210)
    )
    return (
        f'<g fill="none" stroke="{svg.MUTED}" stroke-width="1.5" stroke-linejoin="round">'
        f'<path stroke="{svg.LINE}" d="M24 243.5H280"/>'
        '<path d="M56 196l10-34h150l22 20v14z"/><path d="M78 162v-20h72v20M88 152h30M166 172h40M66 180h84"/>'
        '<path d="M184 162v-34M176 128h16v-18h-16zM176 119h16"/><path d="M98 142v-42m0 0l12 5l-12 5"/>'
        f'{wheels}<g stroke="{svg.ACCENT}">{arcs}</g></g>'
        f'<circle cx="184" cy="119" r="2.5" fill="{svg.ACCENT}"/>'
    )


def render_terminal(identity: dict[str, Any], info: dict[str, Any]) -> str:
    rows = [
        ("name", identity["name"]),
        ("handle", identity["login"]),
        ("university", info["university"]),
        ("discipline", info["discipline"]),
        ("team", info["team"]),
        ("focus", ""),
    ]
    left, y, step = 330, 88, 20
    head = f"{identity['login']}@github"
    lines = [
        svg.text(left, 62, head, "a b", 14) + f'<path stroke="{svg.LINE}" d="M{left} 70.5H816"/>'
    ]
    for key, value in rows:
        lines.append(svg.text(left, y, f"{key}:", "a", 14) + svg.text(left + 118, y, value, "", 14))
        y += step
    for item in info["focus"]:
        lines.append(svg.text(left + 18, y, "-", "m", 14) + svg.text(left + 36, y, item, "", 14))
        y += step
    style = (
        ".i{animation:i .35s ease-out backwards}@keyframes i{from{opacity:0;transform:translateX(-6px)}}"
        ".z{opacity:.8;animation:z 2.4s infinite}.z1{animation-delay:.3s}.z2{animation-delay:.6s}"
        "@keyframes z{0%,70%,100%{opacity:.15}25%{opacity:1}}"
        ".o{animation:o 6s linear infinite}@keyframes o{to{transform:rotate(360deg)}}"
    )
    body = _title_bar("neofetch") + _rover()
    body += "".join(
        f'<g class="i" style="animation-delay:{0.2 + i * 0.13:.2f}s">{line}</g>'
        for i, line in enumerate(lines)
    )
    desc = "; ".join(f"{k}: {v}" for k, v in rows if v) + "; focus: " + ", ".join(info["focus"])
    return svg.document(int(y + 8), f"About {identity['name']}", desc, style, body)


def render_stack(stack: dict[str, list[str]]) -> str:
    body, y = "", 36.0
    for category, items in stack.items():
        body += svg.text(24, y, category.lower(), "a", 13)
        x = 170.0
        for item in items:
            body += (
                f'<rect x="{svg.num(x)}" y="{svg.num(y - 8)}" width="6" height="6" fill="#56626c"/>'
                + svg.text(x + 13, y, item, "", 13)
            )
            x += 13 + len(item) * 13 * CHAR + 24
        y += 28
    desc = "; ".join(f"{k}: {', '.join(v)}" for k, v in stack.items())
    return svg.document(int(y - 8), "Technology stack", desc, "", body)


# --- README sections -------------------------------------------------------------


def md(value: str) -> str:
    """Escape text from GitHub so that it cannot add markup, links or mentions."""
    value = " ".join(svg.esc(value).split())
    value = re.sub(r"([\\`*_\[\]|~#])", r"\\\1", value)
    return value.replace("@", "@<!-- -->")


def shorten(value: str, limit: int) -> str:
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def _pr_row(pr: PullRequest, entry: dict[str, Any], owners: dict[str, str]) -> str:
    status = STATUS[pr.status]
    if pr.status == "merged" and entry.get("reverted_by"):
        status += f", later [reverted]({entry['reverted_by']})"
    owner, repo = pr.repo.split("/")
    repo = repo.replace("-", "\u2011")  # non-breaking hyphen, so narrow columns do not split it
    return (
        f"| **{md(owners[owner])}**<br>`{repo}` | [{md(pr.title)}]({pr.url}) `#{pr.number}` "
        f"| {status} | {entry.get('note', '')} |"
    )


def render_open_source(data: ProfileData, config: dict[str, Any]) -> str:
    owners: dict[str, str] = config["owners"]
    entries = {entry["ref"]: entry for entry in config.get("pr", [])}
    order = {ref: i for i, ref in enumerate(entries)}
    pulls = [p for p in data.pull_requests if p.repo.split("/")[0] in owners and p.status in STATUS]
    featured = sorted(
        (p for p in pulls if entries.get(p.ref, {}).get("featured")), key=lambda p: order[p.ref]
    )
    others = sorted(
        (p for p in pulls if p not in featured), key=lambda p: (p.created_at, p.ref), reverse=True
    )
    counts = []
    for status in STATUS:
        number = sum(p.status == status for p in pulls)
        reverted = sum(
            p.status == status == "merged" and "reverted_by" in entries.get(p.ref, {})
            for p in pulls
        )
        if number:
            counts.append(
                f"**{number}** {status}" + (f" ({reverted} later reverted)" if reverted else "")
            )
    header = "| Project | Pull request | Status | Problem it solves |\n|:--|:--|:--|:--|"

    def table(rows: list[PullRequest]) -> str:
        return "\n".join([header, *(_pr_row(p, entries.get(p.ref, {}), owners) for p in rows)])

    parts = [" · ".join(counts) + ". Open means under review, not accepted."]
    if featured:
        parts.append(table(featured))
    if others:
        label = "pull request" if len(others) == 1 else "pull requests"
        parts.append(
            f"<details>\n<summary>{len(others)} more {label}</summary>\n\n{table(others)}\n\n</details>"
        )
    return "\n\n".join(parts)


def render_activity(data: ProfileData, reverted: set[str]) -> str | None:
    """Four short lists, or None when the optional commit search was unavailable."""
    if data.commits is None:
        return None
    own = f"{data.login}/{data.login}"
    commits = [c for c in data.commits if c.repo != own]
    repos = [r for r in data.repos if not r.is_fork and r.full_name != own]
    repos.sort(key=lambda r: (r.pushed_at, r.name), reverse=True)
    pulls = sorted(data.pull_requests, key=lambda p: (p.created_at, p.ref), reverse=True)
    merged = sorted(
        (p for p in pulls if p.status == "merged"), key=lambda p: (p.merged_at, p.ref), reverse=True
    )
    columns = {
        "Recent commits": [
            f"`{c.date[5:]}` [{md(shorten(c.message, 44))}]({c.url})<br>{md(c.repo.split('/')[1])}"
            for c in commits[:4]
        ],
        "Recently updated repos": [
            f"`{r.pushed_at[5:]}` [{md(r.name)}]({r.url})<br>"
            + (md(next(iter(r.languages))) if r.languages else "no code yet")
            for r in repos[:4]
        ],
        "Recently merged PRs": [
            f"`{p.merged_at[5:]}` [{md(shorten(p.title, 44))}]({p.url})<br>{md(p.repo)}"
            + (" (later reverted)" if p.ref in reverted else "")
            for p in merged[:4]
        ],
    }
    events = [
        (c.date, 0, f"committed [{md(shorten(c.message, 60))}]({c.url}) to {md(c.repo)}")
        for c in commits[:1]
    ]
    events += [
        (p.created_at, 1, f"opened [{md(p.title)}]({p.url}) in {md(p.repo)}") for p in pulls[:1]
    ]
    events += [
        (p.merged_at, 2, f"had [{md(p.title)}]({p.url}) merged into {md(p.repo)}")
        for p in merged[:1]
    ]
    lines = []
    if events:
        when, _, what = max(events)
        lines.append(f"**Latest:** {what}, {when} UTC.\n")
    lines.append("| " + " | ".join(columns) + " |")
    lines.append("|" + ":--|" * len(columns))
    for i in range(max(map(len, columns.values()))):
        lines.append("| " + " | ".join(c[i] if i < len(c) else "" for c in columns.values()) + " |")
    return "\n".join(lines)


def replace_section(readme: str, name: str, content: str) -> str:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    if (
        readme.count(start) != 1
        or readme.count(end) != 1
        or readme.index(start) > readme.index(end)
    ):
        raise ValueError(f"README.md needs exactly one {start} … {end} pair")
    before, rest = readme.split(start)
    after = rest.split(end)[1]
    return f"{before}{start}\n{content}\n{end}{after}"


# --- Entry point -----------------------------------------------------------------


def build(data: ProfileData, config: dict[str, Any], readme: str) -> dict[str, str]:
    """Return path -> content for every generated file, already validated."""
    city = config["city"]
    files = {
        "assets/hero.svg": render_hero(config["identity"]),
        "assets/terminal.svg": render_terminal(config["identity"], config["terminal"]),
        "assets/stack.svg": render_stack(config["stack"]),
        "assets/commit-city.svg": generate_city.render(data, city["exclude"], city["towers"]),
        "assets/stats.svg": generate_stats.render(data),
    }
    for path, content in files.items():
        svg.validate(content, path)
    readme = replace_section(readme, "open-source", render_open_source(data, config["open_source"]))
    reverted = {e["ref"] for e in config["open_source"].get("pr", []) if "reverted_by" in e}
    activity = render_activity(data, reverted)
    if activity is not None:
        readme = replace_section(readme, "activity", activity)
    files["README.md"] = readme
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, help="render from this JSON instead of calling GitHub")
    parser.add_argument("--save-data", type=Path, help="also save the fetched data as JSON")
    args = parser.parse_args()
    try:
        config = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
        if args.data:
            data = ProfileData.from_json(args.data.read_text(encoding="utf-8"))
        else:
            data = fetch(config["identity"]["login"], token_from_env())
        if args.save_data:
            args.save_data.write_text(data.to_json(), encoding="utf-8")
        files = build(data, config, (ROOT / "README.md").read_text(encoding="utf-8"))
    except (GitHubError, OSError, ValueError, KeyError) as exc:
        print(f"error: {exc!r}; nothing was written", file=sys.stderr)
        return 1
    for name, content in files.items():
        path = ROOT / name
        if path.exists() and path.read_text(encoding="utf-8") == content:
            print(f"unchanged  {name}")
            continue
        path.parent.mkdir(exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"updated    {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
