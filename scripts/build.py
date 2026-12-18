#!/usr/bin/env python3
"""Fill the template with data.json and write the finished page.

    python3 scripts/build.py data.json --out out/index.html [--copy copy.json]

copy.json (optional) overrides any {{token}} with your own words, for example
{"persona": "The Sunday Night Shipper", "introLine": "...", "topName": "Rap Steak"}.
Write the story yourself where you can: the defaults are plain on purpose.
"""
import argparse, html, json, pathlib, re

DAY = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday", "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}
MONTH = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "May": "May", "Jun": "June",
         "Jul": "July", "Aug": "August", "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}

def n(x):
    return f"{x:,}"

def hour(h):
    return "midnight" if h == 0 else "noon" if h == 12 else f"{h} am" if h < 12 else f"{h - 12} pm"

def tokens(D):
    T = D["totals"]
    p1, p2 = D["peaks"][0], D["peaks"][1]
    wk = dict(D["week"])
    night_pct = round(100 * D["night"]["n"] / max(1, D["night"]["of"]))
    night = "Night" if night_pct >= 12 else "Daylight"
    top = D["top"]["name"]
    top_title = " ".join(w.capitalize() for w in re.split(r"[-_]+", top) if not re.fullmatch(r"[0-9a-f]{6,}|\d+", w))
    import datetime as dt
    bw = (dt.date(D["year"], 1, 1) + dt.timedelta(days=D["best"])).strftime("%A")
    words = [w for w, _ in D["words"]]
    langs = [l[0] for l in D["langs"]] + ["", "", ""]
    persona = f"The {DAY[D['topDay']]} {night} Shipper"
    tz = D.get("tz", 0)
    t = {
        "year": D["year"], "nextYear": D["year"] + 1, "login": D["login"], "initial": D["login"][:1].upper(),
        "until": D.get("until", ""), "introLine": "A year of pushing to main. Let's look at the receipts.",
        "outroLine": "Same builder. More shipping.",
        "contributions": n(T["contributions"]), "contributionsRaw": T["contributions"],
        "commitsRaw": T["commits"], "prs": n(T["prs"]), "newRepos": T["newRepos"], "newReposRaw": T["newRepos"],
        "repos": T["repos"], "activeDays": T["activeDays"],
        "peakMonth": MONTH[D["months"][p1][0]], "peakMonthLong": MONTH[D["months"][p1][0]], "peakMonthN": n(D["months"][p1][1]),
        "peak2Long": MONTH[D["months"][p2][0]], "peak2N": n(D["months"][p2][1]),
        "bestDate": D["bestDate"], "bestN": n(D["days"][D["best"]]), "bestWeekday": bw,
        "nightN": D["night"]["n"], "nightPct": night_pct, "timed": n(D["night"]["of"]),
        "tzLabel": "UTC" if not tz else f"UTC{tz:+g}", "peakHour": hour(D["night"]["peakHour"]), "latest": D["night"]["latest"] or "-",
        "topDayLong": DAY[D["topDay"]], "topDayN": n(wk[D["topDay"]]), "lowDayLong": DAY[D["lowDay"]], "lowDayN": n(wk[D["lowDay"]]),
        "streakLen": D["streak"]["len"], "streakFrom": D["streak"]["from"], "streakTo": D["streak"]["to"],
        "topName": top_title or top, "topShort": (top_title or top)[:14], "topCommits": n(D["top"]["commits"]),
        "prTop": D["prRepos"][0][0] if D["prRepos"] else "-", "prTopN": n(D["prRepos"][0][1]) if D["prRepos"] else "0",
        "lang": langs[0], "lang2": langs[1], "lang3": langs[2], "langShare": D["langShare"],
        "word": words[0] if words else "fix", "wordN": D["words"][0][1] if D["words"] else 0,
        "words2": ", ".join(words[1:6]), "aiN": n(D["ai"]["n"]), "aiPrefix": D["ai"]["prefix"],
        "persona": persona,
    }
    return t

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--copy")
    ap.add_argument("--template", default=str(pathlib.Path(__file__).resolve().parent.parent / "template" / "index.html"))
    ap.add_argument("--out", default="out/index.html")
    a = ap.parse_args()
    D = json.load(open(a.data))
    t = tokens(D)
    if a.copy:
        t.update(json.load(open(a.copy)))
    words = str(t["persona"]).split()
    t["personaHtml"] = html.escape(" ".join(words[:2])) + "<br>" + html.escape(" ".join(words[2:])) if len(words) > 2 else html.escape(str(t["persona"]))
    if "sleeve" in t:
        D["top"]["sleeve"] = t["sleeve"]
    s = pathlib.Path(a.template).read_text()
    data = json.dumps(D, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    s = s.replace("/*DATA*/{}/*END DATA*/", "/*DATA*/" + data + "/*END DATA*/")
    def sub(m):
        k = m.group(1)
        if k not in t:
            raise SystemExit(f"no value for {{{{{k}}}}}")
        return str(t[k]) if k == "personaHtml" else html.escape(str(t[k]))
    s = re.sub(r"\{\{(\w+)\}\}", sub, s)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s)
    print(f"wrote {out} ({len(s):,} bytes) · persona: {t['persona']}")

if __name__ == "__main__":
    main()
