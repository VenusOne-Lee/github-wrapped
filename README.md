# GitHub Wrapped

Your year on GitHub as a 14-card animated story. One HTML file, built from your real contribution data.

![All 14 cards](examples/venusone-lee/cards.jpg)

Live example: [distinctlee.co.za/github-wrapped](https://distinctlee.co.za/github-wrapped/)

## Make yours

Needs Python 3.9+ and a GitHub token (or the `gh` CLI signed in). No packages to install.

```bash
git clone https://github.com/VenusOne-Lee/github-wrapped && cd github-wrapped
GITHUB_TOKEN=$(gh auth token) python3 scripts/fetch.py --year 2026 --out raw.json
python3 scripts/stats.py raw.json --tz 2 --out data.json      # --tz = your UTC offset
python3 scripts/build.py data.json --out out/index.html
python3 -m http.server -d out 8000                             # open http://localhost:8000
```

Add a `copy.json` (persona, intro and outro lines, a nicer name for your top repo) and pass `--copy copy.json` to make it yours. See [SKILL.md](SKILL.md).

**Before you share it:** the page shows repo names and commit messages, private ones included if your token can see them. Read every card first.

## The cards

1. Intro
2. Contribution grid, every dot flying to its day
3. Commits and PRs, with your real commit messages falling
4. Best day as a skyline
5. Monthly waves
6. Night shift clock
7. Favourite weekday
8. Longest streak
9. Repo galaxy
10. Number-one repo on vinyl
11. Languages
12. Commit vocabulary
13. You and the agents (commits from agent branches like `claude/`)
14. Poster card with your persona

## Use it as a Claude skill

Drop this folder into your skills directory (for Claude Code: `~/.claude/skills/github-wrapped/`) and ask Claude for "my GitHub Wrapped". [SKILL.md](SKILL.md) walks it through fetch, story, copy, build and check.

## Notes

- Contribution totals are complete (GitHub GraphQL). Commit times and messages come from each repo's default branch only, so those cards use a sample and say so.
- Fonts load from Google Fonts. Everything else is inline.

Made by [Lee](https://x.com/DistinctLee) in South Africa. MIT licence.
