#!/usr/bin/env python3
"""Generate an original 25.708s music bed for outreach-launch.mp4 (617f @24fps).

120 BPM, Dm-Bb-F-C progression. Section map follows the button-launch shots:
logo strobe (0s) -> groove build -> full dashboard/wall energy -> stripped
tagline/cta -> riser into logo hit at 23.0s -> tail sustain. Output is a
48kHz stereo WAV mixed later underneath the kit SFX with ffmpeg.
"""
import wave
from pathlib import Path

import numpy as np

SR = 48000
DUR = 617 / 24  # 25.708333s, exact video length
N = int(SR * DUR)
BPM = 120.0
BEAT = 60.0 / BPM          # 0.5s
BAR = BEAT * 4             # 2.0s
rng = np.random.default_rng(11)
mix = np.zeros((2, N), dtype=np.float64)


def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    if j <= i:
        return
    lg = np.cos((pan + 1) * np.pi / 4)
    rg = np.sin((pan + 1) * np.pi / 4)
    mix[0, i:j] += sig[: j - i] * gain * lg
    mix[1, i:j] += sig[: j - i] * gain * rg


def lp(sig, fc):
    X = np.fft.rfft(sig)
    f = np.fft.rfftfreq(len(sig), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** 2), len(sig))


def hp(sig, fc):
    X = np.fft.rfft(sig)
    f = np.fft.rfftfreq(len(sig), 1 / SR)
    H = (f / fc) ** 2 / (1 + (f / fc) ** 2)
    return np.fft.irfft(X * H, len(sig))


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tgrid(n):
    return np.arange(n) / SR


def tone(mnote, dur, bright=2000, decay=None, attack=0.005):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(mnote)
    sig = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t)
           + 0.18 * np.sin(6 * np.pi * f * t) + 0.07 * np.sin(8 * np.pi * f * t))
    sig = lp(sig, bright)
    env = np.minimum(1, t / attack)
    if decay:
        env = env * np.exp(-t / decay)
    return sig * env


def pad_note(mnote, dur):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(mnote)
    sig = np.zeros(n)
    for cents in (-5, 0, 5):
        ff = f * 2 ** (cents / 1200)
        sig += np.sin(2 * np.pi * ff * t) + 0.3 * np.sin(4 * np.pi * ff * t)
    sig = lp(sig, 1600)
    env = np.minimum(1, t / 0.35) * np.minimum(1, np.maximum(0, (dur - t)) / 0.4)
    return sig * env * 0.5


def bass_note(mnote, dur=0.24):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(mnote)
    sig = (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(4 * np.pi * f * t)
           + 0.3 * np.sin(6 * np.pi * f * t) + 0.12 * np.sin(8 * np.pi * f * t))
    sig = lp(sig, 650)
    return sig * np.minimum(1, t / 0.004) * np.exp(-t / 0.16) * 0.9


def kick():
    n = int(SR * 0.26)
    t = tgrid(n)
    f = 48 + 110 * np.exp(-t / 0.045)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.11) * 0.95


def snare():
    n = int(SR * 0.19)
    t = tgrid(n)
    noise = rng.standard_normal(n)
    sig = hp(lp(noise, 5000), 1200) * np.exp(-t / 0.055) * 0.8
    sig += np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.03) * 0.35
    return sig


def hat(dur=0.045, gain=0.32):
    n = int(SR * dur)
    t = tgrid(n)
    return hp(rng.standard_normal(n), 7500) * np.exp(-t / (dur * 0.4)) * gain


def pluck(mnote, dur=0.4, gain=0.4):
    return tone(mnote, dur, bright=3200, decay=0.13) * gain


# progression: Dm - Bb - F - C loop, 13 bars (12 full + tail)
CHORDS = [
    # (bass_root_midi, pad_notes)
    (38, [62, 65, 69]),  # Dm
    (34, [58, 62, 65]),  # Bb
    (41, [57, 60, 65]),  # F
    (36, [60, 64, 67]),  # C
]
SEQ = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0]

BASS_PAT = [0, 0, 12, 0, 0, 7, 0, 12]          # semitone offsets, 8ths
ARP_PAT = [0, 1, 2, 1, 0, 1, 2, 3]             # chord-tone indices, 3 = +octave root

# lead pluck melody (midi, beat offset) for bars 6-7
LEAD = {
    6: [(69, 0.0), (65, 0.5), (62, 1.0), (65, 1.5), (69, 2.0), (72, 2.5), (69, 3.0), (65, 3.5)],
    7: [(67, 0.0), (71, 0.5), (72, 1.0), (71, 1.5), (67, 2.0), (64, 2.5), (67, 3.0), (72, 3.5)],
}

K = kick()

for bar in range(13):
    ci = SEQ[bar]
    root, pad = CHORDS[ci]
    t0 = bar * BAR
    full = 3 <= bar <= 8
    groove = bar >= 1
    strip = bar in (9,)          # tagline: pad + soft pulse
    riser = bar == 10            # cta build
    tail = bar == 12

    # pad
    pad_gain = 0.16 if bar == 0 else (0.13 if strip else 0.19)
    for pn in pad:
        add(pad_note(pn, BAR + 0.35), t0, gain=pad_gain * (0.4 if tail and False else 1.0))

    if bar == 0:
        add(pluck(74, 0.5, 0.25), 0.08)   # logo ping

    # kick
    if groove and not riser and not tail:
        beats = [0, 2] if strip else [0, 1, 2, 3]
        for b in beats:
            add(K, t0 + b * BEAT, gain=0.75 if strip else 1.0)
    if riser:
        for b in (2, 3):
            add(K, t0 + b * BEAT, gain=0.8)

    # snare on 2 & 4
    if full:
        for b in (1, 3):
            add(snare(), t0 + b * BEAT, gain=0.85)

    # hats: 8ths from bar2, 16ths in full bars
    if bar >= 2 and not strip and not tail:
        steps = 16 if full else 8
        for s in range(steps):
            tt = t0 + s * (BAR / steps)
            accent = 1.0 if s % 2 == 0 else 0.55
            add(hat(0.16 if (full and s % 8 == 6) else 0.045, 0.30 * accent), tt, pan=0.35)

    # bass 8ths
    if groove and not tail:
        for s in range(8):
            g = 0.55 if strip else 0.8
            add(bass_note(root + BASS_PAT[s]), t0 + s * BEAT / 2, gain=g)

    # arp
    if 2 <= bar <= 8:
        steps = 16 if full else 8
        pat = [ARP_PAT[s % 8] if steps == 8 else ARP_PAT[s // 2] + (0 if s % 2 == 0 else 0) for s in range(steps)]
        for s in range(steps):
            idx = pat[s]
            note = pad[idx % 3] + (12 if idx == 3 else 0)
            add(pluck(note, 0.3, 0.30), t0 + s * (BAR / steps), pan=-0.3)

    # lead
    if bar in LEAD:
        for mn, boff in LEAD[bar]:
            add(pluck(mn, 0.45, 0.5), t0 + boff * BEAT, pan=0.15)

    # riser: accelerating arp into the logo hit
    if riser:
        notes = [57, 60, 62, 65, 69, 72, 74, 77, 79, 81, 84, 86]
        for i, mn in enumerate(notes):
            tt = t0 + (i / len(notes)) * BAR * 0.92
            add(pluck(mn, 0.25, 0.22 + i * 0.02), tt, pan=-0.2 + i * 0.03)

# logo hit at 23.0s: final tonic chord + sparkle
for pn in [50, 57, 62, 65, 69, 74]:
    add(tone(pn, 1.6, bright=3000, decay=0.7) * 0.5, 23.0, gain=0.7)
add(K, 23.0, gain=1.15)
for i, mn in enumerate([74, 77, 81, 84]):
    add(pluck(mn, 0.6, 0.3), 23.08 + i * 0.09, pan=0.3)

# master: fade in, long fade out over the tail bar, soft clip, normalise
t = tgrid(N)
env = np.minimum(1, t / 0.06)
fade_out = np.clip((DUR - t) / 1.6, 0, 1) ** 1.5
mix *= (env * fade_out)[None, :]
mix = np.tanh(mix * 1.15)
mix -= mix.mean(axis=1, keepdims=True)
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.78

out = Path(__file__).resolve().parent / "outreach-music-bed.wav"
pcm = (np.clip(mix.T, -1, 1) * 32767).astype("<i2")
with wave.open(str(out), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", out, "dur", round(DUR, 3), "peak", round(float(np.max(np.abs(mix))), 3))
