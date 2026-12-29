from collections import Counter
from dataclasses import replace

import pytest

import generate_city as city
import svg
from conftest import make_days, make_pr


def test_height_is_zero_only_without_contributions_and_grows_with_count():
    heights = [city.building_height(n, 20) for n in range(21)]
    assert heights[0] == 0
    assert heights[1] > 0
    assert heights == sorted(set(heights))
    assert heights[-1] == pytest.approx(city.MAX_BUILDING)
    assert city.building_height(0, 0) == 0


def test_weeks_start_on_sunday_and_keep_every_day(data):
    placed = city.place_days(data)
    assert len(placed) == len(data.days)
    assert len({(w, d) for w, d, *_ in placed}) == len(placed)
    assert all((when.weekday() + 1) % 7 == weekday for _, weekday, when, *_ in placed)
    assert placed[0][0] == 0 and placed[-1][0] in (52, 53)


def test_gap_in_the_calendar_does_not_shift_later_days(data):
    gappy = replace(data, days=data.days[:100] + data.days[110:])
    full = {when: (w, d) for w, d, when, *_ in city.place_days(data)}
    assert all(full[when] == (w, d) for w, d, when, *_ in city.place_days(gappy))


def test_towers_are_top_repositories_ordered_by_recency(data):
    towers = city.pick_towers(data, ["octo/octo"], 2)
    assert [t.repo for t in towers] == ["octo/old<&>", "octo/alpha"]


def test_only_merged_pull_requests_become_landmarks(data):
    assert city.merged_by_date(data) == Counter({"2026-03-10": 1})
    before = city.render(data, [], 8).count("#fff")
    more = replace(
        data, pull_requests=[*data.pull_requests, make_pr("up/lib", 9, "merged", "2026-05-01")]
    )
    assert city.render(more, [], 8).count("#fff") > before


def test_one_building_per_active_day(data):
    active = sum(d.count > 0 for d in data.days)
    assert city.render(data, [], 0).count('<path class="l"') == active


def test_only_recent_towers_are_highlighted(data):
    out = city.render(data, ["octo/octo"], 8)
    assert out.count('<g class="hot">') == 1
    assert out.count('<g class="cold">') == 2


def test_render_is_valid_deterministic_and_escaped(data):
    out = city.render(data, [], 8)
    svg.validate(out)
    assert out == city.render(data, [], 8)
    assert "old&lt;&amp;&gt;" in out
    assert "16 contributions" in out


def test_quiet_year_and_no_repositories_still_render(data):
    quiet = replace(data, days=make_days({}), repo_commits=[], pull_requests=[])
    svg.validate(city.render(quiet, [], 8))


def test_everything_stays_on_the_canvas():
    for week in (0, 53):  # 365 days touch at most 54 week columns, numbered from 0
        for weekday, height in ((city.TOWER_BACK, city.MAX_TOWER + 30), (7, city.MAX_BUILDING)):
            x, y = city.project(week, weekday, height)
            assert 0 <= x <= svg.WIDTH and 0 <= y <= city.HEIGHT, (week, weekday)
