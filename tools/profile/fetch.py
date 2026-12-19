"""Fetches fresh profile data from GitHub into data/stats.json and data/calendar.json
(last 53 weeks of daily contributions).

Environment variables (all optional):
  PROFILE_TOKEN  classic personal access token (repo + read:user). Lets contribution and
                 streak numbers include private work. Falls back to GITHUB_TOKEN.
  GITHUB_TOKEN   the token GitHub Actions provides automatically (public data only).

If the fetch fails, the previous values are kept, so a flaky API never blanks out the profile.
Adapted from georgekobaidze/georgekobaidze (MIT, Copyright (c) 2026 Giorgi Kobaidze).
"""
import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

USER = "Venkatramans54"
DATA = pathlib.Path(__file__).resolve().parent / "data"
UA = "venkatramans54-profile-updater"


# ─────────────────────────────── helpers ───────────────────────────────
def http_json(url, *, headers=None, body=None, timeout=30):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def graphql(token, query, variables=None):
    res = http_json("https://api.github.com/graphql", headers={"Authorization": f"bearer {token}"},
                    body={"query": query, "variables": variables or {}})
    if res.get("errors"):
        raise RuntimeError("GraphQL error: " + "; ".join(e.get("message", "?") for e in res["errors"]))
    return res["data"]


def save(name, obj):
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


# ─────────────────────────────── GitHub ────────────────────────────────
PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    contributionsCollection { contributionYears }
  }
}"""


def years_query(years):
    parts = []
    for y in years:
        parts.append(f"""
    y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z") {{
      contributionCalendar {{ totalContributions weeks {{ contributionDays {{ date contributionCount }} }} }}
    }}""")
    return "query($login: String!) {\n  user(login: $login) {" + "".join(parts) + "\n  }\n}"


def longest_streak(days, today):
    """days: {date: count}. Longest run of consecutive days with at least one contribution."""
    longest = run = 0
    for d in sorted(d for d in days if d <= today):
        run = run + 1 if days[d] > 0 else 0
        longest = max(longest, run)
    return longest


def fetch_github(token, today):
    u = graphql(token, PROFILE_QUERY, {"login": USER})["user"]
    years = sorted(u["contributionsCollection"]["contributionYears"])
    ydata = graphql(token, years_query(years), {"login": USER})["user"] if years else {}

    days = {}
    for y in years:
        for w in ydata[f"y{y}"]["contributionCalendar"]["weeks"]:
            for day in w["contributionDays"]:
                days[datetime.date.fromisoformat(day["date"])] = day["contributionCount"]
    longest = longest_streak(days, today)
    # last 53 weeks, starting on a Sunday like GitHub's own graph (feeds the contribution city)
    start = today - datetime.timedelta(weeks=52)
    start -= datetime.timedelta(days=(start.weekday() + 1) % 7)
    calendar = [[d.isoformat(), days.get(d, 0)] for d in
                (start + datetime.timedelta(days=i) for i in range((today - start).days + 1))]

    cur = ydata.get(f"y{today.year}", {})
    return {
        "created_at": u["createdAt"],
        "year": today.year,
        "contributions_year": cur.get("contributionCalendar", {}).get("totalContributions", 0),
        "streak_longest": longest,
        "_calendar": calendar,
    }


# ──────────────────────────────── main ─────────────────────────────────
def main():
    today = datetime.datetime.now(datetime.timezone.utc).date()
    stats = {}

    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("error: set PROFILE_TOKEN or GITHUB_TOKEN", file=sys.stderr)
        sys.exit(1)
    try:
        gh = fetch_github(token, today)
        save("calendar.json", gh.pop("_calendar"))
        stats.update(gh)
        print("github: ok" + (" (with private contributions)" if os.environ.get("PROFILE_TOKEN") else " (public only)"))
    except Exception as ex:  # noqa: BLE001
        print(f"error: GitHub fetch failed, keeping previous stats: {ex}", file=sys.stderr)
        sys.exit(1)
    stats["updated"] = today.isoformat()
    save("stats.json", stats)


if __name__ == "__main__":
    main()
