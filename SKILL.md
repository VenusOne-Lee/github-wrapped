---
name: github-wrapped
description: Use when someone asks for a GitHub Wrapped (their own or a builder's): pull a year of GitHub data, find the story in it, and build an animated 14-card story page.
---

# GitHub Wrapped

A year of GitHub activity, told as a 14-card story you tap through: intro, contribution grid, commits, best day, monthly waves, night shift, favourite weekday, longest streak, repo galaxy, number-one repo, languages, commit vocabulary, AI-agent branches, and a shareable poster card. One self-contained HTML file, canvas animations, no build step.

## 1. Pull the data

```bash
GITHUB_TOKEN=... python3 scripts/fetch.py --year 2026 --out raw.json            # the token's own account
GITHUB_TOKEN=... python3 scripts/fetch.py --login octocat --year 2026 --out raw.json
```

- Without `--login` it reads the token's own account, private contributions included (token needs `repo` and `read:user`). Public-only works with any token.
- No `GITHUB_TOKEN`? It falls back to `gh auth token`.
- Contribution totals come from GraphQL `contributionsCollection` and are complete. Commit times and messages come from REST and only cover each repo's default branch, so the "timed" sample is smaller than the total. The page says so; keep it that way.

## 2. Find the story

```bash
python3 scripts/stats.py raw.json --tz 2 --until 2026-12-18 --out data.json
```

- `--tz` is the person's UTC offset (hours). Night-shift and busiest-hour cards depend on it, so get it right.
- `--ai-prefix` (default `claude/`) is the branch prefix agents push to. Change it for other agents (`codex/`, `copilot/`, `cursor/`).
- It also writes `data-findings.md`: best day, streak, peaks, top repo, night share, top words. Read it before writing copy.

## 3. Write the copy

Make a small `copy.json` next to `data.json`. Every key is optional; defaults are generated.

```json
{
  "persona": "The Sunday Night Shipper",
  "topName": "Rap Steak: Rise of a Rap Legend",
  "topShort": "Rap Steak",
  "introLine": "One builder, a lot of agents, and a year of pushing to main.",
  "outroLine": "Same builder. More agents. Fewer Wednesdays off."
}
```

- **persona** is the headline of the poster card. Default: `The {top weekday} {Night|Daylight} Shipper`. Build it from the two strongest findings.
- **topName / topShort**: a human name for the top repo (repo slugs read badly on a record sleeve).
- Keep lines short and plain. Numbers must come from `data.json`; never round up or invent.
- Check every repo name and commit message shown (galaxy, falling messages, vocabulary). Private repo names and messages end up on the page. Remove or rename anything the person would not want public before sharing.

## 4. Build

```bash
python3 scripts/build.py data.json --copy copy.json --out out/index.html
```

It fills `template/index.html`, escapes all text, and fails loudly on a missing token.

## 5. Check it

Serve it (`python3 -m http.server`) and look at every card. `#card-N` (1-14) opens a card directly; load each in a fresh page. Things to check:

- No text sits on top of a visual, on a phone-sized viewport (about 405x720) and on desktop.
- The numbers on the cards match `data-findings.md`.
- No console errors.

Controls: tap or click right/left half, arrow keys, space to pause. Cards auto-advance.

## 6. Ship it

- It is one HTML file: host it anywhere static (GitHub Pages, Netlify, Cloudflare, an artifact).
- Optional music: add an `<audio>` element and a "Play with sound" button (browsers block autoplay with sound). For beat-reactive visuals, feed it through a Web Audio `AnalyserNode` and scale glows and rings by the low-band energy.
- For a social clip, film the cards by stepping the page clock and grabbing canvas frames, then join with ffmpeg.

## Files

- `scripts/fetch.py` GitHub to `raw.json`
- `scripts/stats.py` `raw.json` to `data.json` + findings
- `scripts/build.py` `data.json` + `copy.json` to the page
- `template/index.html` the story page, data injected at `/*DATA*/`
- `examples/venusone-lee/` a real 2026 Wrapped: data, copy, built page, contact sheet
