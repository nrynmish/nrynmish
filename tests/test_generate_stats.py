from dataclasses import replace

import pytest

import generate_stats as stats
import svg
from conftest import make_days
from github_data import Day


def days(*counts: int) -> list[Day]:
    return [Day(f"2026-06-{i + 1:02}", n, 0) for i, n in enumerate(counts)]


@pytest.mark.parametrize(
    ("counts", "current", "longest"),
    [
        ((), 0, 0),
        ((0, 0), 0, 0),
        ((1, 1, 0, 1), 1, 2),
        ((0, 1, 1, 0), 2, 2),  # today is not over yet
        ((1, 1, 0, 0), 0, 2),
        ((1, 1, 1), 3, 3),
    ],
)
def test_streaks(counts, current, longest):
    assert stats.streaks(days(*counts)) == stats.Streaks(current, longest)


def test_language_shares_ignore_forks_and_sum_to_one(data):
    assert stats.language_shares(data) == [("Python", 0.75), ("C", 0.25)]
    assert stats.language_shares(data, limit=1) == [("Python", 0.75), ("Other", 0.25)]
    assert stats.language_shares(replace(data, repos=[])) == []


def test_figures_and_their_time_ranges(data):
    out = stats.render(data)
    svg.validate(out)
    assert "contributions: 16, 4 active days (past 365 days)" in out
    assert "pull requests: 5, 1 merged, 3 open (public, all time)" in out
    assert "public repos: 3, 2 original, 1 forks (now)" in out
    assert "stars: 3," in out  # the fork's 50 stars are not counted
    assert "11 contributions, last 30 days" in out


def test_empty_account_renders(data):
    svg.validate(stats.render(replace(data, days=make_days({}), repos=[], pull_requests=[])))
