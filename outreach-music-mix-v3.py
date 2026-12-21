#!/usr/bin/env python3
"""Mix outreach-music-bed-v3.wav under the kit SFX in outreach-launch.mp4.

Sidechain-ducks the music under kit pops/whooshes, then two-pass measured
loudnorm to -14 LUFS / TP -2.0, resampled to 48kHz. Writes
outreach-launch-music-v3.mp4; the kit original is never modified.
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ("[1:a]atrim=0:25.708,asetpts=PTS-STARTPTS,volume=0.68,afade=t=out:st=24.9:d=0.808[mus];"
        "[0:a]asplit=2[sfxk][sfx];"
        "[mus][sfxk]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=300:makeup=1[duck];"
        "[sfx][duck]amix=inputs=2:weights=1 1:normalize=0")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("rc:", r.returncode)
    return r


# pass 1: measure with loudnorm print_format=json
r = run(["ffmpeg", "-hide_banner", "-i", str(ROOT / "outreach-launch.mp4"),
         "-i", str(ROOT / "outreach-music-bed-v3.wav"),
         "-filter_complex", BASE + ",loudnorm=I=-14:TP=-3.2:LRA=11:print_format=json[aout]",
         "-map", "[aout]", "-f", "null", "-"])
m = re.search(r'\{\s*"input_i".*?\}', r.stderr, re.S)
d = json.loads(m.group(0))
print("measured:", d)

ln = (f"loudnorm=I=-14:TP=-3.2:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
      f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true,aresample=48000")
r = run(["ffmpeg", "-hide_banner", "-y", "-i", str(ROOT / "outreach-launch.mp4"),
         "-i", str(ROOT / "outreach-music-bed-v3.wav"),
         "-filter_complex", BASE + f",{ln}[aout]",
         "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(ROOT / "outreach-launch-music-v3.mp4")])
print(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "")
