import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from github_data import Commit, Day, ProfileData, PullRequest, Repo, RepoCommits

AS_OF = date(2026, 6, 30)


def make_days(counts: dict[str, int], length: int = 365) -> list[Day]:
    dates = [(AS_OF - timedelta(days=i)).isoformat() for i in reversed(range(length))]
    return [Day(d, counts.get(d, 0), min(4, counts.get(d, 0))) for d in dates]


def make_pr(
    repo: str, number: int, status: str, merged_at: str = "", title: str = "Fix"
) -> PullRequest:
    url = f"https://github.com/{repo}/pull/{number}"
    return PullRequest(repo, number, title, url, status, "2026-06-01", merged_at)


@pytest.fixture
def data() -> ProfileData:
    return ProfileData(
        login="octo",
        as_of=AS_OF.isoformat(),
        days=make_days({"2026-06-30": 2, "2026-06-29": 9, "2026-03-10": 4, "2025-12-25": 1}),
        repo_commits=[
            RepoCommits("octo/alpha", 30, "2026-06-29"),
            RepoCommits("octo/old<&>", 12, "2025-12-25"),
            RepoCommits("octo/tiny", 1, "2026-03-10"),
            RepoCommits("octo/octo", 99, "2026-06-30"),
        ],
        repos=[
            Repo(
                "alpha",
                "octo/alpha",
                "https://github.com/octo/alpha",
                "",
                False,
                3,
                "2026-06-29",
                {"Python": 750, "C": 250},
            ),
            Repo(
                "fork",
                "octo/fork",
                "https://github.com/octo/fork",
                "",
                True,
                50,
                "2026-06-30",
                {"Go": 10_000},
            ),
            Repo("empty", "octo/empty", "https://github.com/octo/empty", "", False, 0, ""),
        ],
        pull_requests=[
            make_pr("up/lib", 1, "merged", "2026-03-10"),
            make_pr("up/lib", 2, "open", title="Add | pipe @someone"),
            make_pr("up/lib", 3, "draft"),
            make_pr("up/lib", 4, "closed"),
            make_pr("other/x", 5, "open"),
        ],
        commits=[
            Commit("octo/alpha", "feat: x", "https://github.com/octo/alpha/commit/1", "2026-06-29")
        ],
    )
