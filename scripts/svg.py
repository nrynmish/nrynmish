"""Shared SVG theme, helpers and validation.

Run directly to validate files: ``python scripts/svg.py assets/*.svg``
"""

from __future__ import annotations

import hashlib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

WIDTH = 840
MAX_BYTES = 200_000

BG = "#0a0c0f"
PANEL = "#0f1216"
LINE = "#20262d"
TEXT = "#e8eaed"
MUTED = "#8b949e"
ACCENT = "#6fd3e3"

FONT = (
    "ui-monospace,SFMono-Regular,'JetBrains Mono',Menlo,Consolas,"
    "'Liberation Mono','DejaVu Sans Mono',monospace"
)

_FORBIDDEN_TAGS = {"script", "foreignObject", "iframe", "image"}
_TOKEN = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")
# Control characters that XML 1.0 does not allow even when escaped.
_ILLEGAL_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


class SvgError(ValueError):
    """The SVG is malformed or contains something GitHub would not render."""


def esc(value: object) -> str:
    text = _ILLEGAL_XML.sub("", str(value))
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def num(value: float) -> str:
    """Shortest one-decimal form, to keep path data small."""
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def noise(*key: object) -> float:
    """Stable pseudo-random value in [0, 1): the same data gives the same picture."""
    digest = hashlib.blake2b("|".join(map(str, key)).encode(), digest_size=4).digest()
    return int.from_bytes(digest, "big") / 2**32


def text(
    x: float, y: float, value: object, cls: str = "", size: float = 13, anchor: str = ""
) -> str:
    attrs = f' class="{cls}"' if cls else ""
    attrs += f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{num(x)}" y="{num(y)}" font-size="{num(size)}"{attrs}>{esc(value)}</text>'


def document(height: int, title: str, desc: str, style: str, body: str) -> str:
    """Wrap ``body`` in the frame that every card on the profile shares."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" aria-labelledby="t d">'
        f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
        f"<style>text{{font-family:{FONT};fill:{TEXT};white-space:pre}}"
        f".m{{fill:{MUTED}}}.a{{fill:{ACCENT}}}.b{{font-weight:700}}{style}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="8" '
        f'fill="{BG}" stroke="{LINE}"/>{body}</svg>\n'
    )


def validate(source: str, name: str = "svg") -> None:
    """Raise SvgError unless ``source`` is safe to commit and embed in a README."""
    if len(source.encode()) > MAX_BYTES:
        raise SvgError(f"{name}: larger than {MAX_BYTES} bytes")
    if _TOKEN.search(source):
        raise SvgError(f"{name}: contains something that looks like a GitHub token")
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise SvgError(f"{name}: not well-formed XML ({exc})") from exc
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise SvgError(f"{name}: root element is not <svg>")
    if len(root.get("viewBox", "").split()) != 4:
        raise SvgError(f"{name}: missing viewBox")
    for element in root.iter():
        tag = str(element.tag).rpartition("}")[2]
        if tag in _FORBIDDEN_TAGS:
            raise SvgError(f"{name}: <{tag}> is not allowed")
        for key, value in element.attrib.items():
            attr = key.rpartition("}")[2]
            if attr.startswith("on"):
                raise SvgError(f"{name}: event handler {attr!r} is not allowed")
            if attr == "href" and not value.startswith("#"):
                raise SvgError(f"{name}: external reference {value!r}")
            if "NaN" in value or "Infinity" in value:
                raise SvgError(f"{name}: invalid number in {attr!r}")


def main(paths: list[str]) -> int:
    if not paths:
        print("usage: svg.py FILE...", file=sys.stderr)
        return 2
    failed = False
    for path in paths:
        try:
            source = Path(path).read_text(encoding="utf-8")
            validate(source, path)
            print(f"ok    {path} ({len(source.encode()) / 1024:.1f} KB)")
        except (OSError, SvgError) as exc:
            failed = True
            print(f"FAIL  {exc}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
