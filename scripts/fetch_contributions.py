#!/usr/bin/env python3
"""Fetch real GitHub contribution calendar and external merged OSS PRs for Ayush701-code-zm."""

from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "Ayush701-code-zm"
ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "contributions.json"

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        primaryLanguage { name color }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
    pullRequests(first: 100, states: MERGED, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        title
        number
        url
        mergedAt
        repository {
          nameWithOwner
          stargazerCount
          isPrivate
          owner { login }
        }
      }
    }
  }
}
"""


def get_token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def graphql(query: str, variables: dict, token: str) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-readme-cards",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]


def compute_stats(weeks: list[dict]) -> dict:
    days = [d for w in weeks for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    busiest = max(days, key=lambda d: d["contributionCount"]) if days else {"date": "", "contributionCount": 0}

    longest_streak = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            if run > longest_streak:
                longest_streak = run
        else:
            run = 0

    # Current streak: count backwards from last day (allow today to be 0 if yesterday > 0)
    current_streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current_streak += 1
        idx -= 1

    monthly: dict[str, int] = defaultdict(int)
    for d in days:
        ym = d["date"][:7]
        monthly[ym] += d["contributionCount"]

    sorted_months = sorted(monthly.items())
    # Keep last 12 months
    if len(sorted_months) > 12:
        sorted_months = sorted_months[-12:]

    month_series = []
    for ym, count in sorted_months:
        dt = datetime.strptime(ym, "%Y-%m")
        month_series.append({
            "month": ym,
            "label": dt.strftime("%b"),
            "year": dt.strftime("%Y"),
            "count": count,
        })

    peak_month = max(month_series, key=lambda m: m["count"]) if month_series else {"month": "", "label": "", "count": 0}

    return {
        "total_days": len(days),
        "active_days": active_days,
        "longest_streak": longest_streak,
        "current_streak": current_streak,
        "busiest_day": {
            "date": busiest["date"],
            "count": busiest["contributionCount"],
        },
        "peak_month": peak_month,
        "monthly": month_series,
    }


def main() -> None:
    token = get_token()
    data = graphql(QUERY, {"login": USERNAME}, token)
    user = data["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    stats = compute_stats(weeks)

    external_prs = []
    for pr in user["pullRequests"]["nodes"]:
        repo = pr["repository"]
        if repo["isPrivate"]:
            continue
        if repo["owner"]["login"].lower() == USERNAME.lower():
            continue
        if repo["stargazerCount"] < 100:
            continue
        external_prs.append({
            "repo": repo["nameWithOwner"],
            "short_repo": repo["nameWithOwner"].split("/")[-1],
            "stars": repo["stargazerCount"],
            "number": pr["number"],
            "title": pr["title"],
            "url": pr["url"],
            "merged_at": pr["mergedAt"],
        })

    external_prs.sort(key=lambda p: p["stars"], reverse=True)

    output = {
        "username": USERNAME,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "followers": user["followers"]["totalCount"],
        "public_repos": user["repositories"]["totalCount"],
        "contributions": {
            "total": cal["totalContributions"],
            "commits": user["contributionsCollection"]["totalCommitContributions"],
            "prs": user["contributionsCollection"]["totalPullRequestContributions"],
            "issues": user["contributionsCollection"]["totalIssueContributions"],
            "reviews": user["contributionsCollection"]["totalPullRequestReviewContributions"],
            "stats": stats,
            "weeks": weeks,
        },
        "oss_merged_prs": external_prs,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH}: {cal['totalContributions']} contributions, {len(external_prs)} major OSS merged PRs")


if __name__ == "__main__":
    main()
