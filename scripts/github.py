"""Read public profile data. Only api.github.com receives the Actions token."""
from collections import Counter
from datetime import date, timedelta
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

USER = "pawan76542987"
API = "https://api.github.com"
QUERY = """
query Calendar($login:String!, $start:DateTime!, $end:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def fetch(path, body=None, html=False):
    url = ("https://github.com" if html else API) + path
    headers = {"User-Agent": "pawan-public-profile", "Accept-Language": "en"}
    if not html:
        headers["Accept"] = "application/vnd.github+json"
    if body:
        headers["Content-Type"] = "application/json"
    request = Request(url, json.dumps(body).encode() if body else None, headers)
    if not html and (token := os.getenv("GITHUB_TOKEN")):
        request.add_unredirected_header("Authorization", "Bearer " + token)
    for attempt in range(4):
        delay = 2 ** attempt
        try:
            with urlopen(request, timeout=25) as response:
                raw = response.read().decode()
            if html:
                return raw
            result = json.loads(raw)
            if isinstance(result, dict) and result.get("errors"):
                if not any(e.get("type") == "RATE_LIMITED" for e in result["errors"]):
                    raise ValueError("GraphQL rejected the calendar query or returned partial data")
                delay = 60
            elif not isinstance(result, dict) or not result.get("incomplete_results"):
                return result
        except HTTPError as exc:
            if exc.code not in (403, 429, 500, 502, 503, 504):
                raise RuntimeError(f"GitHub HTTP {exc.code} for {path}") from None
            if exc.code in (403, 429):
                delay = int(exc.headers.get("Retry-After", 60))
                if exc.headers.get("X-RateLimit-Remaining") == "0":
                    delay = max(delay, int(exc.headers.get("X-RateLimit-Reset", 0)) - time.time() + 1)
        except (URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            pass
        if attempt == 3 or delay > 120:
            raise RuntimeError(f"GitHub unavailable, incomplete or rate limited at {path}. Retry later.")
        time.sleep(max(1, delay))


def pages(path, search=False):
    rows = []
    page = 1
    while True:
        result = fetch(path + ("&" if "?" in path else "?") + f"per_page=100&page={page}")
        batch = result["items"] if search else result
        rows.extend(batch)
        if search and result["total_count"] > 1000:
            raise ValueError("Partition PR search by creation date before exceeding GitHub's 1000 limit")
        if len(batch) < 100 or (search and len(rows) == result["total_count"]):
            if len({r["id"] for r in rows}) != len(rows) or (search and len(rows) != result["total_count"]):
                raise ValueError("Inconsistent pagination. Retry refresh.")
            return rows
        page += 1


def public_days(year):
    # Explicit token-free bootstrap only. Fail closed if GitHub changes its markup.
    page = fetch(f"/users/{USER}/contributions?from={year}-01-01&to={year}-12-31", html=True)
    cells = dict(re.findall(r'data-date="([0-9-]+)" id="([^"]+)"', page))
    counts = dict(re.findall(r'<tool-tip [^>]*for="([^"]+)"[^>]*>(No|[0-9,]+) contributions? on ', page))
    return {d: int(counts[key].replace(",", "")) if counts[key] != "No" else 0
            for d, key in cells.items()}


def calendar(first, today, public=False):
    days = {}
    for year in range(first.year, today.year + 1):
        end = min(today, date(year, 12, 31))
        if public:
            data = public_days(year)
        else:
            variables = dict(login=USER, start=f"{year}-01-01T00:00:00Z", end=f"{end}T23:59:59Z")
            result = fetch("/graphql", {"query": QUERY, "variables": variables})
            weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            data = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
        day = max(first, date(year, 1, 1))
        while day <= end:
            value = data[day.isoformat()]
            if type(value) is not int or value < 0:
                raise ValueError("Invalid calendar count")
            days[day.isoformat()] = value
            day += timedelta(days=1)
    return days


def count(query, kind="issues"):
    return fetch("/search/" + kind + "?" + urlencode({"q": query + " is:public", "per_page": 1}))["total_count"]


def reviews():
    reviewed = pages("/search/issues?" + urlencode({"q": f"type:pr reviewed-by:{USER} is:public"}), True)
    submitted = 0
    for pr in reviewed:
        path = pr["pull_request"]["url"]
        if not re.fullmatch(re.escape(API) + r"/repos/[\w.-]+/[\w.-]+/pulls/\d+", path):
            raise ValueError("Unexpected review URL")
        for review in pages(path[len(API):] + "/reviews"):
            if (review.get("user") or {}).get("login", "").lower() == USER and review["state"] != "PENDING":
                submitted += 1
    return len(reviewed), submitted


def collect(today, public=False):
    first = date.fromisoformat(fetch(f"/users/{USER}")["created_at"][:10])
    days = calendar(first, today, public)
    prs = pages("/search/issues?" + urlencode({"q": f"type:pr author:{USER} is:public"}), True)
    for pr in prs:
        match = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)", pr["html_url"])
        if not match or pr["state"] not in ("open", "closed"):
            raise ValueError("Unexpected PR record")
        pr["repo"], pr["number"] = match.groups()
        pr["merged"] = pr["pull_request"]["merged_at"]
    external = [p for p in prs if p["repo"].split("/")[0].lower() != USER.lower()]
    targets = sorted({p["repo"] for p in external})
    owners = [fetch("/repos/" + repo)["owner"] for repo in targets]
    orgs = sorted({o["login"] for o in owners if o["type"] == "Organization"})
    repos = pages(f"/users/{USER}/repos?type=owner&sort=full_name")
    languages = Counter()
    for repo in repos:
        if not repo["fork"]:
            languages.update(fetch("/repos/" + repo["full_name"] + "/languages"))
    reviewed, submitted = reviews()
    return dict(days=days, year=today.year, prs=prs, external=external, targets=len(targets),
                orgs=orgs, repos=len(repos), stars=sum(r["stargazers_count"] for r in repos),
                languages=dict(sorted(languages.items())),
                issues=count(f"type:issue author:{USER}"), reviews=reviewed, submitted=submitted,
                commits=count(f"author:{USER} author-date:{today.year}-01-01..{today}", "commits"))
