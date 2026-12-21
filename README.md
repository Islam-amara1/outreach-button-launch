# Outreach — button-launch demo

![Press the button — Outreach button-launch thumbnail](docs/thumbnail.jpg)

A 25.7-second launch demo for an outbound data engine + operator CRM,
rendered with the **button-launch** kit (one fixed orange-button animation,
custom brand name + five text fields).

> Unofficial fan-made demo. Not affiliated with Content Rewards or the kit
> author. The button-launch kit and its assets are **not** redistributed in
> this repo — obtain the kit from its provider, then follow "Re-render"
> below. Dashboard/chart numbers inside the video are the kit's fixed
> fictional illustrations, not real campaign results.

## The video

- `outreach-launch.mp4` — kit render with its built-in effects-only SFX mix
- `outreach-launch-music.mp4` — same video + an original music bed mixed
  underneath the kit SFX (sidechain-ducked, −14 LUFS)
- `outreach-launch-music-v2.mp4` — **recommended**: scene-scored bed from the
  v2-video HyperFrames project's numpy score engine, retimed to this timeline
  (whooshes/impacts on cuts, ticks on counters, logo hit at 23.0s), −14.2 LUFS
- `outreach-launch-music-v3.mp4` — FluidSynth/MIDI candidate (real piano,
  strings, bass, guitar, drums) rendered on an Azure VM; unlistened draft,
  pick whichever bed you prefer by ear

Copy used (from `outreach-launch.json`):

| field | text |
| --- | --- |
| brand | Outreach |
| line1 | this is how cold outreach |
| line2 | gets ranked before sending |
| wall | Verified companies, contacts and evidence inside |
| tagline | The data engine behind the operator CRM |
| cta | See how it works. |

The two opening lines plus the kit's automatic caption read:
*"this is how cold outreach gets ranked before sending — is with Outreach."*

## Re-render

Requirements: Node.js 22+, FFmpeg with libx264/ffprobe, desktop Chrome/Edge.

```bash
# from this repo's root, with the button-launch kit unpacked as KIT:
node "<KIT>/render.cjs" outreach-launch.mp4 outreach-launch.json
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=nb_read_frames,r_frame_rate -of csv=p=0 outreach-launch.mp4
# expect: 617,24/1
```

Heads-up: the kit renders frame-by-frame in headless Chrome with SwiftShader
(CPU WebGL), so a render takes ~30+ minutes on a 4-core machine. Run it in
the background with no timeout cap.

## Music (original, generated)

- `outreach-music-gen.py` — synthesizes the 25.7s bed with NumPy
  (120 BPM, Dm–B♭–F–C, kick/snare/hats/bass/arp, riser into the logo hit)
- `outreach-music-mix.py` — sidechain-ducks the bed under the kit SFX and
  loudnorms the mix to −14 LUFS / TP −3.2 (48 kHz AAC)

```bash
python3 outreach-music-gen.py    # writes outreach-music-bed.wav
python3 outreach-music-mix.py    # writes outreach-launch-music.mp4
```

### Music v2 — scored with the v2-video engine

`outreach-music-gen-v2.py` adapts `v2-video/scripts/audio/make_music.py`
(96 BPM, five buses, sidechain pump, reverb sends) to 25.708s / 11 bars with
a new SFX map on the button-launch shot cuts. `outreach-music-mix-v2.py`
ducks it under the kit SFX and loudnorms to −14 LUFS.

### Music v3 — MIDI + FluidSynth on Azure

`outreach-midi-gen-v3.py` writes a humanized MIDI arrangement (same harmony
as v2); render it with FluidSynth + FluidR3_GM soundfont:

```bash
fluidsynth -ni -F music-v3.wav -r 48000 -g 0.9 \
  -o synth.reverb.active=1 -o synth.chorus.active=1 \
  /usr/share/sounds/sf2/FluidR3_GM.sf2 outreach-music-v3.mid
python3 outreach-music-mix-v3.py   # duck + loudnorm under kit SFX
```

Rendered on an Azure for Students VM (Standard_B2s_v2, denmarkeast — one of
the five regions student subs allow; VM deleted after the render).

Thumbnail (`docs/thumbnail.jpg`): HTML still shot in Chrome with the
v2-video project's Bungee font + a frame from this video.

## Watch / reuse

- v2.video project (all four music versions, watch/compare):
  https://v2.video/ismwaver999/outreach-press-the-button
- `asset-library/` — reusable SFX stem pack (synthesized with the v2-video
  engine), thumbnail/end-card/title templates, stock shortlist collector
  with license ledger, and the artifact-collector agent definition.

## Credits

- button-launch kit graphics/render by Proxima (see kit's `CREDITS.md`);
  photo wall uses Pexels thumbnails under the Pexels license plus archival
  Prelinger material, as packaged in the kit — not redistributed here
- Inter font (SIL OFL), Three.js r170 (MIT) — via the kit
- Music bed and scripts in this repo: original work, MIT (see `LICENSE`)

## License

MIT for the materials in this repo (scripts, config, generated music, and
the rendered demos as published here). The button-launch kit itself and its
bundled assets remain under their own terms — see the kit's `CREDITS.md`.
