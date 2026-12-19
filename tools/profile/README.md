# Profile generator

Builds the profile `README.md` and the SVGs in `assets/`. A daily GitHub Action (`.github/workflows/update-profile.yml`) runs it and commits the result.

## Edit content

All text lives in `content.json`: header lines, links, "right now", build rows, projects, stack, career. Change it there, then regenerate.

Adding or removing a section also needs a change in `render.py` (draws it) and `readme.py` (places it).

## Regenerate locally

```
pip install fonttools==4.62.1 brotli==1.2.0
PROFILE_TOKEN=<classic token: repo + read:user> python3 tools/profile/fetch.py   # data/*.json
python3 tools/profile/render.py                                                   # assets/*.svg
python3 tools/profile/readme.py                                                   # README.md
```

`fetch.py` is only needed to refresh the GitHub numbers and the contribution city. Without `PROFILE_TOKEN` it uses `GITHUB_TOKEN`, which sees public work only.

## Files

- `content.json`: all copy
- `fetch.py`: GitHub contribution data to `data/`
- `render.py`: draws every SVG (fonts are embedded, GitHub blocks external ones)
- `readme.py`: writes `README.md`; alt text comes from each SVG's description
- `icons.json`, `fonts/`: link icon paths and JetBrains Mono subsets (OFL licence in `fonts/`)
