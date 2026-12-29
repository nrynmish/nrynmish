import io
import json
import urllib.error
from email.message import Message

import pytest

import github_data as gh


class Server:
    """Replays canned responses in place of urlopen."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.sleeps = []

    def open(self, request, timeout):
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return io.BytesIO(json.dumps(response).encode())


def http_error(code, **headers):
    message = Message()
    for key, value in headers.items():
        message[key.replace("_", "-")] = value
    return urllib.error.HTTPError("u", code, "x", message, None)


@pytest.fixture
def serve(monkeypatch):
    def start(*responses):
        server = Server(*responses)
        monkeypatch.setattr(gh.urllib.request, "urlopen", server.open)
        monkeypatch.setattr(gh.time, "sleep", server.sleeps.append)
        return server

    return start


def test_retries_server_errors_and_rate_limits(serve):
    server = serve(http_error(502), http_error(403, Retry_After="7"), {"ok": 1})
    assert gh.Client("t").request("/x") == {"ok": 1}
    assert server.sleeps == [1, 7]


def test_long_rate_limit_fails_instead_of_hanging(serve):
    server = serve(http_error(429, Retry_After="3600"))
    with pytest.raises(gh.GitHubError, match="rate limited"):
        gh.Client("t").request("/x")
    assert server.sleeps == []


def test_client_errors_are_not_retried_and_never_show_the_token(serve):
    serve(http_error(401))
    with pytest.raises(gh.GitHubError) as error:
        gh.Client("sekrit").request("/x")
    assert "sekrit" not in repr(error.value)


@pytest.mark.parametrize("body", [{"errors": [{"message": "bad"}]}, {"data": None}, [1]])
def test_malformed_graphql_responses_raise(serve, body):
    serve(body)
    with pytest.raises(gh.GitHubError):
        gh.Client("t").graphql("q")


def test_commit_search_is_optional(serve):
    serve(http_error(422))
    assert gh.fetch_commits(gh.Client("t"), "octo") is None


def test_private_repositories_are_dropped():
    def entry(name, private):
        return {
            "repository": {"nameWithOwner": name, "isPrivate": private},
            "contributions": {"totalCount": 2, "nodes": [{"occurredAt": "2026-01-01T00:00:00Z"}]},
        }

    day = {"date": "2026-01-01", "contributionCount": 3, "contributionLevel": "FOURTH_QUARTILE"}
    days, repos = gh.parse_contributions(
        {
            "contributionsCollection": {
                "contributionCalendar": {"weeks": [{"contributionDays": [day]}]},
                "commitContributionsByRepository": [
                    entry("o/open", False),
                    entry("o/secret", True),
                ],
            }
        }
    )
    assert days == [gh.Day("2026-01-01", 3, 4)]
    assert [r.repo for r in repos] == ["o/open"]


@pytest.mark.parametrize(
    ("state", "draft", "expected"),
    [
        ("OPEN", False, "open"),
        ("OPEN", True, "draft"),
        ("MERGED", False, "merged"),
        ("CLOSED", True, "closed"),
    ],
)
def test_pull_request_status(state, draft, expected):
    node = {
        "repository": {"nameWithOwner": "o/r"},
        "number": 1,
        "title": "t",
        "url": "u",
        "state": state,
        "isDraft": draft,
        "createdAt": "2026-01-01T00:00:00Z",
        "mergedAt": None,
    }
    assert gh.parse_pull_request(node).status == expected


def test_missing_repository_metadata():
    repo = gh.parse_repo(
        {
            "name": "r",
            "nameWithOwner": "o/r",
            "url": "u",
            "description": None,
            "isFork": False,
            "stargazerCount": 0,
            "pushedAt": None,
            "languages": None,
        }
    )
    assert (repo.description, repo.pushed_at, repo.languages) == ("", "", {})


def test_dates_are_utc():
    assert gh.utc_day("2026-12-30T04:37:50.000+05:30") == "2026-12-29"
    assert gh.utc_day(None) == ""


def test_json_round_trip(data):
    assert gh.ProfileData.from_json(data.to_json()) == data
