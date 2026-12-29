import re
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

import generate_profile as profile
import svg

ROOT = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")
OPEN_SOURCE = {
    "owners": {"up": "Upstream"},
    "pr": [{"ref": "up/lib#1", "featured": True, "note": "Note.", "reverted_by": "https://x/2"}],
}


def test_open_source_statuses(data):
    out = profile.render_open_source(data, OPEN_SOURCE)
    assert out.startswith("**1** merged (1 later reverted) · **1** open · **1** draft.")
    assert "● merged, later [reverted](https://x/2) | Note. |" in out
    assert "up/lib/pull/4" not in out  # closed without merging
    assert "other/x" not in out
    assert "2 more pull requests" in out


def test_github_text_cannot_inject_markdown():
    assert profile.md("a | [x](y) <b> `c` @me\nz") == (
        r"a \| \[x\](y) &lt;b&gt; \`c\` @<!-- -->me z"
    )


def test_activity_is_left_alone_when_commits_are_unavailable(data):
    assert profile.render_activity(replace(data, commits=None), set()) is None
    readme = "<!-- open-source:start -->\n<!-- open-source:end -->\n<!-- activity:start -->\nold\n<!-- activity:end -->"
    built = profile.build(replace(data, commits=None), CONFIG, readme)["README.md"]
    assert "<!-- activity:start -->\nold\n<!-- activity:end -->" in built


def test_activity_table_is_rectangular_and_marks_reverts(data):
    out = profile.render_activity(data, {"up/lib#1"})
    rows = [line for line in out.splitlines() if line.startswith("|")]
    assert {len(re.findall(r"(?<!\\)\|", row)) for row in rows} == {4}
    assert "(later reverted)" in out


def test_build_is_idempotent(data):
    first = profile.build(data, CONFIG, README)
    assert profile.build(data, CONFIG, first["README.md"]) == first


@pytest.mark.parametrize("readme", ["", "<!-- x:end --><!-- x:start -->", "<!-- x:start -->" * 2])
def test_broken_markers_are_rejected(readme):
    with pytest.raises(ValueError):
        profile.replace_section(readme, "x", "new")


def test_failed_fetch_writes_nothing(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.setattr("sys.argv", ["generate_profile.py"])
    monkeypatch.setattr(Path, "write_text", lambda *_a, **_k: pytest.fail("wrote a file"))
    assert profile.main() == 1


def test_readme_images_exist_and_have_alt_text():
    images = re.findall(r"<img [^>]+>", README)
    assert images
    for tag in images:
        assert re.search(r'alt="[^"]{10,}"', tag), tag
        source = re.search(r'src="([^"]+)"', tag).group(1)
        svg.validate((ROOT / source).read_text(encoding="utf-8"), source)


@pytest.mark.parametrize(
    "bad",
    [
        "<svg",
        "<html/>",
        '<svg xmlns="http://www.w3.org/2000/svg"/>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script/></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1" onload="x"/>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><a href="https://x"/></svg>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">ghp_' + "a" * 36 + "</svg>",
    ],
)
def test_validator_rejects_unsafe_svg(bad):
    with pytest.raises(svg.SvgError):
        svg.validate(bad)
