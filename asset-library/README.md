# Asset Library — reusable stems, templates, collector

Everything a future video here needs that isn't the video itself:
synthesized SFX stems, branded still templates (thumbnail / end-card /
title-slam), a stock-artifact shortlist tool with a license ledger, and
the artifact-collector agent. Built from the v2-video project's engine,
fonts, and style rules (`../v2-video/`).

## SFX stems (`sfx/`)

Isolated one-shots exported from the v2-video numpy synth engine
(`export-sfx-stems.py` — re-run it whenever the engine changes):
whooshes, risers, impacts, kicks/snares/hats, clicks/ticks/pops, bells,
arcade coin blips, sweeps, plucks. See `sfx/manifest.json` for the list
with durations. All original synthesis — yours, no license encumbrance.
Mix them under dialogue/music at −14 LUFS master (see the v2-video
`MOTION.md` sound map: pop = lands, whoosh = cuts, tick = counts,
click = press).

## Templates (`templates/` + `make-template.py`)

1920×1080 HTML stills in the cabinet-arcade style (Bungee display type
from `../v2-video/assets/imported/fonts/`, Geist Mono labels, scanlines,
hard offset shadows). Render at 1280px JPEG:

```bash
python3 make-template.py thumbnail --line1 PRESS --line2-white THE \
    --line2-green BUTTON --hero-img /path/to/frame.jpg --out thumb.jpg
python3 make-template.py end-card --brand OUTREACH --cta "START FREE" --score 015000 --out end.jpg
python3 make-template.py title-slam --line1 HELLO --line2-green WORLD --kicker INTRO priorities --out title.jpg
```

Fonts in `fonts/` are copies from the v2-video import set (Bungee OFL,
Geist Mono). Templates expect a hero image path for `thumbnail`.

## Artifact collector (`collect-artifacts.py` + `agents/`)

Shortlists B-roll/photos from Pexels/Pixabay (free API keys) and
archive.org/Prelinger (keyless), writes normalized candidate JSON to
`shortlists/`, and appends license-ledger rows to `licenses/ledger.jsonl`
for whatever you actually download. It downloads nothing itself — you
pick from the shortlist, download the picks into the project's
`assets/imported/`, then ledger them.

```bash
export PEXELS_API_KEY=...    # free: pexels.com/api
export PIXABAY_API_KEY=...   # free: pixabay.com/api/docs
python3 collect-artifacts.py --source archive --query "factory conveyor" --type video
python3 collect-artifacts.py --ledger-append shortlists/archive-factory-conveyor.json --ids <picked>
```

The **artifact-collector agent** (`agents/artifact-collector.md`, also
installed at `~/.config/opencode/agents/`) wraps this workflow: ask for
an artifact-collector subagent and it shortlists, presents a contact
sheet, downloads only your picks, and keeps the ledger.

License policy: Pexels/Pixabay free commercial (no standalone resale,
mind people/brands), Prelinger only with Public Domain/CC0 dedication,
all with a dated ledger row. Never NC/ND for client work.
