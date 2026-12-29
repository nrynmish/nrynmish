"""Fetch and normalise the public GitHub data behind the profile.

Private repositories are dropped here, before anything reaches a renderer. That
matters for local runs, where a personal token can see more than Actions can.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

API = "https://api.github.com"
ATTEMPTS = 4
MAX_WAIT = 90  # seconds; a longer rate-limit reset is left to the next scheduled run
WINDOW_DAYS = 365
LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

CONTRIBUTIONS_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
      commitContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner isPrivate }
        contributions(first: 1, orderBy: {field: OCCURRED_AT, direction: DESC}) {
          totalCount
          nodes { occurredAt }
        }
      }
    }
  }
}"""

REPOSITORIES_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, privacy: PUBLIC, ownerAffiliations: OWNER,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name nameWithOwner url description isFork isPrivate stargazerCount pushedAt
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}"""

PULL_REQUESTS_QUERY = """
query($search: String!, $cursor: String) {
  search(query: $search, type: ISSUE, first: 100, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes {
      ... on PullRequest {
        number title url state isDraft createdAt mergedAt
        repository { nameWithOwner isPrivate }
      }
    }
  }
}"""


class GitHubError(RuntimeError):
    """GitHub could not be reached or returned something unusable."""


@dataclass(frozen=True)
class Day:
    date: str
    count: int
    level: int


@dataclass(frozen=True)
class RepoCommits:
    """Commits by the profile owner to one repository within the window."""

    repo: str
    commits: int
    last_commit: str


@dataclass(frozen=True)
class Repo:
    name: str
    full_name: str
    url: str
    description: str
    is_fork: bool
    stars: int
    pushed_at: str
    languages: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class PullRequest:
    repo: str
    number: int
    title: str
    url: str
    status: str  # merged | open | draft | closed
    created_at: str
    merged_at: str = ""

    @property
    def ref(self) -> str:
        return f"{self.repo}#{self.number}"


@dataclass(frozen=True)
class Commit:
    repo: str
    message: str
    url: str
    date: str


@dataclass(frozen=True)
class ProfileData:
    login: str
    as_of: str
    days: list[Day]
    repo_commits: list[RepoCommits]
    repos: list[Repo]
    pull_requests: list[PullRequest]
    commits: list[Commit] | None  # None: the optional commit search was unavailable

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1, ensure_ascii=False)

    @classmethod
    def from_json(cls, source: str) -> ProfileData:
        raw = json.loads(source)
        commits = raw["commits"]
        return cls(
            login=raw["login"],
            as_of=raw["as_of"],
            days=[Day(**d) for d in raw["days"]],
            repo_commits=[RepoCommits(**r) for r in raw["repo_commits"]],
            repos=[Repo(**r) for r in raw["repos"]],
            pull_requests=[PullRequest(**p) for p in raw["pull_requests"]],
            commits=None if commits is None else [Commit(**c) for c in commits],
        )


class Client:
    def __init__(self, token: str) -> None:
        self._token = token

    def request(self, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send one request, retrying transient failures and short rate limits."""
        payload = None if body is None else json.dumps(body).encode()
        problem = "no attempt made"
        for attempt in range(ATTEMPTS):
            wait = 2.0**attempt
            request = urllib.request.Request(
                API + path,
                data=payload,
                headers={
                    "Accept": "application/vnd.github+json",
                    "Authorization": f"Bearer {self._token}",
                    "Content-Type": "application/json",
                    "User-Agent": "profile-readme-generator",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    result = json.load(response)
                if not isinstance(result, dict):
                    raise GitHubError(f"unexpected {type(result).__name__} response")
                errors = result.get("errors")
                if not errors:
                    return result
                problem = "; ".join(str(e.get("message", e)) for e in errors)
                if not any(e.get("type") == "RATE_LIMITED" for e in errors):
                    raise GitHubError(f"GraphQL error: {problem}")
            except urllib.error.HTTPError as exc:
                problem = f"HTTP {exc.code}"
                limited = exc.code == 429 or (exc.code == 403 and _is_rate_limited(exc.headers))
                if limited:
                    wait = max(wait, _reset_delay(exc.headers))
                elif exc.code < 500:
                    raise GitHubError(f"{problem} from {path.split('?')[0]}") from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                problem = f"{type(exc).__name__}: {exc}"
            if wait > MAX_WAIT:
                raise GitHubError(f"rate limited for another {wait:.0f}s")
            if attempt < ATTEMPTS - 1:
                time.sleep(wait)
        raise GitHubError(f"gave up after {ATTEMPTS} attempts: {problem}")

    def graphql(self, query: str, **variables: Any) -> dict[str, Any]:
        data = self.request("/graphql", {"query": query, "variables": variables}).get("data")
        if not isinstance(data, dict):
            raise GitHubError("GraphQL response has no data")
        return data


def _is_rate_limited(headers: Any) -> bool:
    return headers.get("Retry-After") is not None or headers.get("X-RateLimit-Remaining") == "0"


def _reset_delay(headers: Any) -> float:
    try:
        if headers.get("Retry-After"):
            return float(headers["Retry-After"])
        return max(0.0, float(headers.get("X-RateLimit-Reset", 0)) - time.time()) + 1
    except ValueError:
        return 0.0


def utc_day(timestamp: str | None) -> str:
    """Convert an API timestamp in any offset to a UTC calendar date."""
    if not timestamp:
        return ""
    parsed = datetime.fromisoformat(timestamp)
    return parsed.astimezone(UTC).date().isoformat()


def parse_contributions(user: dict[str, Any]) -> tuple[list[Day], list[RepoCommits]]:
    collection = user["contributionsCollection"]
    days = [
        Day(d["date"], int(d["contributionCount"]), LEVELS.get(d["contributionLevel"], 0))
        for week in collection["contributionCalendar"]["weeks"]
        for d in week["contributionDays"]
    ]
    if not days:
        raise GitHubError("contribution calendar is empty")
    repos = []
    for entry in collection["commitContributionsByRepository"]:
        repo, contributions = entry["repository"], entry["contributions"]
        if repo["isPrivate"] or not contributions["nodes"]:
            continue
        repos.append(
            RepoCommits(
                repo["nameWithOwner"],
                contributions["totalCount"],
                utc_day(contributions["nodes"][0]["occurredAt"]),
            )
        )
    return sorted(days, key=lambda d: d.date), repos


def parse_repo(node: dict[str, Any]) -> Repo:
    languages = (node.get("languages") or {}).get("edges") or []
    return Repo(
        name=node["name"],
        full_name=node["nameWithOwner"],
        url=node["url"],
        description=node.get("description") or "",
        is_fork=node["isFork"],
        stars=node.get("stargazerCount") or 0,
        pushed_at=utc_day(node.get("pushedAt")),
        languages={edge["node"]["name"]: edge["size"] for edge in languages},
    )


def parse_pull_request(node: dict[str, Any]) -> PullRequest:
    status = node["state"].lower()
    if status == "open" and node["isDraft"]:
        status = "draft"
    return PullRequest(
        repo=node["repository"]["nameWithOwner"],
        number=node["number"],
        title=node["title"],
        url=node["url"],
        status=status,
        created_at=utc_day(node["createdAt"]),
        merged_at=utc_day(node.get("mergedAt")),
    )


def parse_commit(item: dict[str, Any]) -> Commit:
    return Commit(
        repo=item["repository"]["full_name"],
        message=item["commit"]["message"].split("\n", 1)[0],
        url=item["html_url"],
        date=utc_day(item["commit"]["author"]["date"]),
    )


def _paginate(
    client: Client, query: str, path: list[str], **variables: Any
) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    cursor: str | None = None
    while True:
        page: Any = client.graphql(query, cursor=cursor, **variables)
        for key in path:
            page = page.get(key) if isinstance(page, dict) else None
        if not isinstance(page, dict):
            raise GitHubError(f"response is missing {'.'.join(path)}")
        nodes += [n for n in page["nodes"] if n]
        if not page["pageInfo"]["hasNextPage"]:
            return nodes
        cursor = page["pageInfo"]["endCursor"]


def fetch_commits(client: Client, login: str) -> list[Commit] | None:
    """Recent public commits. Optional: the search index is occasionally unavailable."""
    query = urllib.parse.urlencode(
        {"q": f"author:{login} is:public", "sort": "author-date", "per_page": 50}
    )
    try:
        items = client.request(f"/search/commits?{query}")["items"]
        return [parse_commit(i) for i in items if not i["repository"]["private"]]
    except (GitHubError, KeyError, TypeError) as exc:
        print(f"warning: commit search skipped: {exc}", file=sys.stderr)
        return None


def fetch(login: str, token: str, today: date | None = None) -> ProfileData:
    client = Client(token)
    as_of = today or datetime.now(UTC).date()
    start = as_of - timedelta(days=WINDOW_DAYS - 1)
    try:
        user = client.graphql(
            CONTRIBUTIONS_QUERY,
            login=login,
            **{"from": f"{start}T00:00:00Z", "to": f"{as_of}T23:59:59Z"},
        ).get("user")
        if not user:
            raise GitHubError(f"user {login!r} not found")
        days, repo_commits = parse_contributions(user)
        repos = _paginate(client, REPOSITORIES_QUERY, ["user", "repositories"], login=login)
        pulls = _paginate(
            client, PULL_REQUESTS_QUERY, ["search"], search=f"author:{login} is:pr is:public"
        )
        return ProfileData(
            login=login,
            as_of=as_of.isoformat(),
            days=[d for d in days if start.isoformat() <= d.date <= as_of.isoformat()],
            repo_commits=repo_commits,
            repos=[parse_repo(r) for r in repos if not r["isPrivate"]],
            pull_requests=[
                parse_pull_request(p) for p in pulls if not p["repository"]["isPrivate"]
            ],
            commits=fetch_commits(client, login),
        )
    except (KeyError, TypeError) as exc:
        raise GitHubError(f"unexpected response shape: {exc!r}") from exc


def token_from_env() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise GitHubError("set GITHUB_TOKEN (locally: GITHUB_TOKEN=$(gh auth token))")
    return token
