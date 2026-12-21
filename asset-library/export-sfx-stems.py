#!/usr/bin/env python3
"""Export isolated SFX stems from the v2-video synth engine.

Executes only the helper section of
v2-video/scripts/audio/make_music.py (everything before "# build tracks")
and renders each voice as a standalone stereo WAV stem in sfx/, with a
manifest.json. All sounds are original numpy synthesis — yours, no license
encumbrance. Re-run any time the engine changes.
"""
import json
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT.parent / "v2-video" / "scripts" / "audio" / "make_music.py"
SR = 48000

src = ENGINE.read_text()
head = src.split("# ---------------------------------------------------------------- build tracks")[0]
ns = {"__name__": "v2video_engine_head"}
exec(compile(head, str(ENGINE), "exec"), ns)

click_sfx = ns["click_sfx"]
ring = ns["rng"]


def stereo(sig):
    sig = np.asarray(sig, dtype=np.float64)
    peak = np.max(np.abs(sig)) + 1e-9
    sig = sig / peak * 0.79
    return np.stack([sig, sig])


def write_stem(name, sig, desc):
    st = stereo(sig)
    out = ROOT / "sfx" / f"{name}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(st.T, -1, 1) * 32767).astype("<i2")
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return {
        "name": name,
        "file": f"sfx/{name}.wav",
        "description": desc,
        "duration_s": round(len(sig) / SR, 3),
        "license": "original synth (v2-video engine) — yours, no restrictions",
    }


STEMS = [
    ("whoosh-long", lambda: ns["whoosh"](0.75, 1.0), "scene-change whoosh, 0.75s"),
    ("whoosh-bright", lambda: ns["whoosh"](0.75, 1.18), "brighter whoosh for upward moves"),
    ("whoosh-short", lambda: ns["whoosh"](0.4, 1.1), "quick swipe, 0.4s"),
    ("riser", lambda: ns["riser"](0.55), "riser into a cut/hit, 0.55s"),
    ("riser-long", lambda: ns["riser"](1.2), "long build riser, 1.2s"),
    ("impact-small", lambda: ns["impact"](False), "sub thump + air, ordinary landing"),
    ("impact-big", lambda: ns["impact"](True), "big sub drop for hero moments"),
    ("kick", lambda: ns["kick"](), "pitch-swept kick drum one-shot"),
    ("snare", lambda: ns["snare"](), "noise+body snare"),
    ("clap", lambda: ns["clap"](), "layered clap burst"),
    ("hat-closed", lambda: ns["hat"](False), "closed hi-hat tick"),
    ("hat-open", lambda: ns["hat"](True), "open hi-hat wash"),
    ("shaker-accent", lambda: ns["shaker"](True), "accented shaker hit"),
    ("shaker-soft", lambda: ns["shaker"](False), "soft shaker tick"),
    ("rim-click", lambda: ns["rim"](), "rimshot syncopation click"),
    ("tom-high", lambda: ns["tom"](196.0), "tom fill piece, high"),
    ("tom-low", lambda: ns["tom"](110.0), "tom fill piece, low"),
    ("pop-soft", lambda: click_sfx(620, 1.0), "soft pop (720Hz family), card landings"),
    ("click-ui", lambda: click_sfx(1500, 1.0), "UI click, buttons/taps"),
    ("click-sharp", lambda: click_sfx(1900, 1.0), "sharp click, cursor press"),
    ("tick-count", lambda: click_sfx(2400, 1.0), "count-up tick"),
    ("bell-c6", lambda: ns["bell"](84, 0.9), "bell sparkle C6"),
    ("bell-e6", lambda: ns["bell"](88, 0.9), "bell sparkle E6"),
    ("bell-g6", lambda: ns["bell"](91, 0.9), "bell sparkle G6"),
    ("bell-c7", lambda: ns["bell"](96, 0.95), "bell sparkle C7, success arp top"),
    ("coin-988", lambda: ns["square_note"](988, 0.09), "arcade coin blip B5"),
    ("coin-1319", lambda: ns["square_note"](1319, 0.24), "arcade coin blip E6 (pair with coin-988)"),
    ("blip-660", lambda: ns["square_note"](660, 0.09), "soft square blip E5"),
    ("sweep-up", lambda: ns["sweep"](300, 1250, 0.38), "power-up sweep up"),
    ("sweep-down", lambda: ns["sweep"](1250, 300, 0.38), "power-down sweep down"),
    ("pluck-c6", lambda: ns["pluck"](84, 0.42), "bright pluck C6 for arps/melody"),
]

manifest = [write_stem(name, fn(), desc) for name, fn, desc in STEMS]
(ROOT / "sfx" / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
print(f"wrote {len(manifest)} stems to {ROOT / 'sfx'}")
for m in manifest:
    print(" ", m["file"], m["duration_s"], "s")
