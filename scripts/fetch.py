#!/usr/bin/env python3
"""Fetch one year of GitHub activity for a user into raw.json.

    GITHUB_TOKEN=... python3 scripts/fetch.py --login octocat --year 2026 --out raw.json

Without --login it reads the account that owns the token (that includes private
repos the token can see). The token needs `repo` and `read:user` for private work;
public-only works with no scopes. If GITHUB_TOKEN is unset it tries `gh auth token`.
"""
import argparse, json, os, subprocess, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

API = "https://api.github.com"

def token():
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    except Exception:
        sys.exit("Set GITHUB_TOKEN (or sign in with `gh auth login`).")

def call(method, path, tok, body=None, query=None):
    url = path if path.startswith("http") else API + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "github-wrapped-skill"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

FIELDS = """
  login name createdAt
  repositories(ownerAffiliations:OWNER, first:100, orderBy:{field:CREATED_AT,direction:DESC}){
    totalCount
    nodes{ name createdAt isPrivate stargazerCount
      languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } } }
  contributionsCollection(from:$from, to:$to){
    totalCommitContributions totalPullRequestContributions totalPullRequestReviewContributions
    totalIssueContributions totalRepositoryContributions restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
    commitContributionsByRepository(maxRepositories:100){
      repository{ nameWithOwner isPrivate createdAt primaryLanguage{ name } } contributions{ totalCount } }
    pullRequestContributionsByRepository(maxRepositories:25){
      repository{ nameWithOwner } contributions{ totalCount } } }
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--login")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--out", default="raw.json")
    ap.add_argument("--max-pages", type=int, default=20, help="commit pages of 100 per repo")
    a = ap.parse_args()
    tok = token()
    frm, to = f"{a.year}-01-01T00:00:00Z", f"{a.year}-12-31T23:59:59Z"
    if a.login:
        q = "query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){" + FIELDS + "} }"
        res = call("POST", "/graphql", tok, {"query": q, "variables": {"login": a.login, "from": frm, "to": to}})
        u = res.get("data", {}).get("user")
    else:
        q = "query($from:DateTime!,$to:DateTime!){ viewer{" + FIELDS + "} }"
        res = call("POST", "/graphql", tok, {"query": q, "variables": {"from": frm, "to": to}})
        u = res.get("data", {}).get("viewer")
    if not u:
        sys.exit(f"GraphQL error: {json.dumps(res.get('errors'))[:400]}")
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    login = u["login"]

    def commits(repo):
        out = []
        for page in range(1, a.max_pages + 1):
            try:
                rows = call("GET", f"/repos/{repo}/commits", tok,
                            query={"author": login, "since": frm, "until": to, "per_page": 100, "page": page})
            except Exception as e:
                return repo, out
            for c in rows:
                out.append({"d": c["commit"]["author"]["date"], "m": c["commit"]["message"].split("\n")[0][:140]})
            if len(rows) < 100:
                break
        return repo, out

    repos = [x["repository"]["nameWithOwner"] for x in cc["commitContributionsByRepository"]]
    with ThreadPoolExecutor(6) as ex:
        com = dict(ex.map(commits, repos))
    raw = {"login": login, "name": u.get("name") or login, "year": a.year, "calendar_days": days,
           "collection": {k: v for k, v in cc.items() if k != "contributionCalendar"},
           "repositories": u["repositories"]["nodes"], "repo_total": u["repositories"]["totalCount"],
           "commits": com}
    with open(a.out, "w") as f:
        json.dump(raw, f)
    n = sum(len(v) for v in com.values())
    print(f"{login} {a.year}: {cc['contributionCalendar']['totalContributions']} contributions, "
          f"{n} commits with times from {len(repos)} repos -> {a.out}")

if __name__ == "__main__":
    main()
