#!/usr/bin/env python3
"""Turn raw.json (from fetch.py) into data.json for the template, plus findings.md.

    python3 scripts/stats.py raw.json --tz 2 --out data.json

--tz is the hour offset used for commit times (2 = SAST). --until caps the year
at a date (default: today if the year is the current year).
"""
import argparse, collections, datetime as dt, json, re

STOP = set("""the a an and to of in for on with from by is at as be it into this that are was
were not no or but if so up out via use using when then than all any can will just more
merge pull request branch main master claude""".split())
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def nice_date(d):
    return f"{d.day} {d.strftime('%B')}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--tz", type=float, default=0)
    ap.add_argument("--until")
    ap.add_argument("--ai-prefix", default="claude/")
    ap.add_argument("--out", default="data.json")
    a = ap.parse_args()
    R = json.load(open(a.raw))
    year = R["year"]
    days = [d for d in R["calendar_days"] if d["date"].startswith(str(year))]
    counts = [d["contributionCount"] for d in days]
    jan1 = dt.date(year, 1, 1)
    until = dt.date.fromisoformat(a.until) if a.until else min(dt.date.today(), dt.date(year, 12, 31))
    today = (until - jan1).days
    cc = R["collection"]
    total = sum(counts)

    # streak
    best_len, best_start, run, run_start = 0, 0, 0, 0
    for i, n in enumerate(counts[:today + 1]):
        if n:
            if not run:
                run_start = i
            run += 1
            if run > best_len:
                best_len, best_start = run, run_start
        else:
            run = 0
    best = max(range(len(counts)), key=lambda i: counts[i])

    month_starts, months = [], []
    for m in range(12):
        s = (dt.date(year, m + 1, 1) - jan1).days
        month_starts.append(s)
    for m in range(12):
        e = month_starts[m + 1] if m < 11 else len(counts)
        months.append([MONTHS[m], sum(counts[month_starts[m]:e])])
    peaks = sorted(range(12), key=lambda m: -months[m][1])[:2]

    wk = [0] * 7
    for i, n in enumerate(counts):
        wk[(jan1 + dt.timedelta(days=i)).weekday()] += n
    week = [[WEEK[k], wk[k]] for k in range(7)]
    top_day = max(week, key=lambda w: w[1])[0]
    low_day = min(week, key=lambda w: w[1])[0]

    commits = [c for v in R["commits"].values() for c in v]
    hours = [0] * 24
    latest = None
    for c in commits:
        t = dt.datetime.fromisoformat(c["d"].replace("Z", "+00:00")) + dt.timedelta(hours=a.tz)
        hours[t.hour] += 1
        k = ((t.hour - 5) % 24) * 60 + t.minute  # latest = closest to 5 am, counting back from midnight
        if latest is None or k > latest[0]:
            latest = (k, t, c["m"])
    night = sum(hours[0:5])

    words = collections.Counter()
    for c in commits:
        if c["m"].lower().startswith("merge"):
            continue
        for w in re.findall(r"[a-zA-Z][a-zA-Z'-]{2,}", c["m"].lower()):
            if w not in STOP:
                words[w] += 1
    msgs = []
    seen = set()
    for c in sorted(commits, key=lambda c: c["d"]):
        m = re.sub(r"\s*\(#\d+\)$", "", c["m"]).strip()
        if m.lower().startswith("merge") or len(m) < 12 or m in seen:
            continue
        seen.add(m)
        msgs.append(m if len(m) <= 60 else m[:58].rsplit(" ", 1)[0] + "…")
    step = max(1, len(msgs) // 28)
    msgs = msgs[::step][:28] or ["Initial commit"]
    ai = sum(1 for c in commits if a.ai_prefix in c["m"])

    by_repo = [(x["repository"]["nameWithOwner"].split("/")[1], x["contributions"]["totalCount"])
               for x in cc["commitContributionsByRepository"]]
    by_repo.sort(key=lambda r: -r[1])
    pr_repo = sorted([(x["repository"]["nameWithOwner"].split("/")[1], x["contributions"]["totalCount"])
                      for x in cc["pullRequestContributionsByRepository"]], key=lambda r: -r[1])
    langs = collections.Counter()
    color = {}
    for r in R["repositories"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
            color[e["node"]["name"]] = e["node"]["color"] or "#8a8a86"
    lang_list = [[n, round(v / 1e6, 2), color[n]] for n, v in langs.most_common(10)]
    lang_total = sum(v for _, v, _ in lang_list) or 1
    new_repos = [r for r in R["repositories"] if r["createdAt"].startswith(str(year))]

    top = by_repo[0] if by_repo else ("nothing", 0)
    sleeve = [w.upper() for w in re.split(r"[-_ ]+", top[0]) if w][:2] or ["TOP", "REPO"]
    D = {
        "login": R["login"], "name": (R.get("name") or R["login"]).split()[0], "year": year,
        "tz": a.tz, "until": nice_date(until),
        "totals": {"contributions": total, "commits": cc["totalCommitContributions"],
                   "prs": cc["totalPullRequestContributions"], "issues": cc["totalIssueContributions"],
                   "reviews": cc.get("totalPullRequestReviewContributions", 0),
                   "newRepos": cc["totalRepositoryContributions"], "repos": R.get("repo_total", len(R["repositories"])),
                   "activeDays": sum(1 for n in counts[:today + 1] if n)},
        "days": counts, "today": today, "monthStarts": month_starts, "months": months, "peaks": peaks,
        "week": week, "topDay": top_day, "lowDay": low_day, "hours": hours,
        "best": best, "bestDate": nice_date(jan1 + dt.timedelta(days=best)),
        "streak": {"start": best_start, "len": best_len,
                   "from": nice_date(jan1 + dt.timedelta(days=best_start)),
                   "to": nice_date(jan1 + dt.timedelta(days=best_start + best_len - 1))},
        "repos": [list(r) for r in by_repo[:40]], "prRepos": [list(r) for r in pr_repo[:10]],
        "top": {"name": top[0], "commits": top[1], "sleeve": sleeve},
        "langs": lang_list, "langShare": round(lang_list[0][1] / lang_total * 100) if lang_list else 0,
        "words": [list(w) for w in words.most_common(30)], "msgs": msgs,
        "ai": {"n": ai, "of": len(commits), "prefix": a.ai_prefix},
        "night": {"n": night, "of": len(commits),
                  "latest": latest[1].strftime("%H:%M on %-d %B") if latest else None,
                  "latestMsg": latest[2] if latest else None,
                  "peakHour": max(range(24), key=lambda h: hours[h])},
        "newRepoNames": [r["name"] for r in new_repos],
    }
    json.dump(D, open(a.out, "w"))

    T = D["totals"]
    lines = [
        f"# {D['login']} · GitHub Wrapped {year} (to {nice_date(until)})", "",
        f"- Contributions {T['contributions']:,}; commits {T['commits']:,}; PRs {T['prs']:,}; issues {T['issues']}; new repos {T['newRepos']} of {T['repos']}",
        f"- Active days {T['activeDays']} of {today + 1}",
        f"- Best day {D['bestDate']} ({jan1 + dt.timedelta(days=best):%A}): {counts[best]:,}",
        f"- Longest streak {best_len} days, {D['streak']['from']} to {D['streak']['to']}",
        f"- Peak months {months[peaks[0]][0]} {months[peaks[0]][1]:,} and {months[peaks[1]][0]} {months[peaks[1]][1]:,}",
        f"- Top weekday {top_day} {max(wk):,}; lowest {low_day} {min(wk):,}",
        f"- Commit times (UTC{a.tz:+g}, {len(commits):,} commits readable): midnight to 5 am {night} ({night / max(1, len(commits)):.0%}); busiest hour {D['night']['peakHour']}:00; latest {D['night']['latest']} \"{D['night']['latestMsg']}\"",
        f"- Top repo by commits {top[0]} {top[1]:,}; by PRs {pr_repo[0][0] if pr_repo else '-'} {pr_repo[0][1] if pr_repo else ''}",
        f"- Languages (code size, all owned repos): " + ", ".join(f"{n} {v / lang_total:.0%}" for n, v, _ in lang_list[:5]),
        f"- Top words: " + ", ".join(f"{w} {n}" for w, n in words.most_common(10)),
        f"- {a.ai_prefix} commits {ai} of {len(commits):,}",
        f"- New repos: " + ", ".join(D["newRepoNames"][:20]),
        "", "Commit times and words come from default branches only: say \"of the N commits we could read\".",
    ]
    open(a.out.replace(".json", "") + "-findings.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
