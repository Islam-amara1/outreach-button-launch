#!/usr/bin/env python3
"""Synthesizes the 25.708 s score for the button-launch Outreach demo.

Adapted from v2-video/scripts/audio/make_music.py (96 BPM, A minor -> C major),
retimed to the 617-frame button-launch timeline with a new SFX map.
Output: outreach-music-bed-v2.wav (48 kHz, 16-bit stereo).
No samples or outside audio are used; every sound is generated with numpy.
"""
import wave
from pathlib import Path
import numpy as np

SR = 48000
DUR = 25.7083
N = int(SR * DUR)
BPM = 96.0
BEAT = 60.0 / BPM          # 0.625 s
BAR = 4 * BEAT             # 2.5 s
rng = np.random.default_rng(20261220)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


def tgrid(n):
    return np.arange(n) / SR


def fft_filter(x, kind, cutoff, order=2):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f[0] = 1e-6
    if kind == 'lp':
        H = 1.0 / (1.0 + (f / cutoff) ** order)
    elif kind == 'hp':
        H = (f / cutoff) ** order / (1.0 + (f / cutoff) ** order)
    elif kind == 'bp':
        lo, hi = cutoff
        H = 1.0 / (1.0 + (lo / f) ** order) / (1.0 + (f / hi) ** order)
    else:
        H = np.ones_like(f)
    return np.fft.irfft(X * H, n)


def env_ad(n, attack, decay, curve=1.0):
    t = tgrid(n)
    e = np.where(t < attack, t / max(attack, 1e-4), np.exp(-(t - attack) / decay))
    return e ** curve


def add(buf, t, sig, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= N or i + len(sig) <= 0:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    j = min(N, i + len(sig))
    s = sig[: j - i] * gain
    # constant-power pan, pan in [-1, 1]
    th = (pan + 1) * np.pi / 4
    buf[0, i:j] += s * np.cos(th)
    buf[1, i:j] += s * np.sin(th)


# ---------------------------------------------------------------- drum voices
def kick():
    n = int(SR * 0.46)
    t = tgrid(n)
    f = 44 + 116 * np.exp(-t / 0.032)
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-t / 0.17)
    click = fft_filter(rng.standard_normal(n), 'hp', 2500) * np.exp(-t / 0.004) * 0.35
    return body + click


def snare():
    n = int(SR * 0.26)
    t = tgrid(n)
    noise = fft_filter(rng.standard_normal(n), 'bp', (1100, 5200), 2)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.045) * 0.5
    return noise * np.exp(-t / 0.09) * 0.9 + body


def clap():
    n = int(SR * 0.3)
    t = tgrid(n)
    out = np.zeros(n)
    for off, g in [(0.0, 0.7), (0.011, 0.8), (0.024, 1.0)]:
        i = int(off * SR)
        m = n - i
        tt = tgrid(m)
        burst = fft_filter(rng.standard_normal(m), 'bp', (900, 4200), 2) * np.exp(-tt / 0.055)
        out[i:] += burst * g
    return out * 0.8


def hat(open_=False):
    dur = 0.24 if open_ else 0.06
    n = int(SR * dur)
    t = tgrid(n)
    noise = fft_filter(rng.standard_normal(n), 'hp', 7800, 3)
    dec = 0.11 if open_ else 0.018
    return noise * np.exp(-t / dec)


# ---------------------------------------------------------------- tonal voices
def pad_chord(notes, dur):
    n = int(SR * dur)
    out = np.zeros(n)
    t = tgrid(n)
    for m in notes:
        f0 = midi(m)
        for det in (-0.07, 0.0, 0.07):
            f = f0 * (1 + det * 0.018)
            ph = 2 * np.pi * f * t + rng.random() * 2 * np.pi
            saw = sum(np.sin(k * ph) / k for k in range(1, 7))
            out += saw * 0.16
    out = fft_filter(out, 'lp', 1350, 2)
    e = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.5)
    return out * np.clip(e, 0, 1)


def bass_note(note, dur):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(note)
    saw = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 8))
    sub = np.sin(2 * np.pi * f * t)
    sig = fft_filter(saw, 'lp', 290, 2) * 0.55 + sub * 0.85
    e = np.minimum(1, t / 0.008) * np.exp(-t / (dur * 0.85))
    return sig * e


def pluck(note, dur=0.42, bright=2400):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(note)
    sig = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.08)
           + 0.22 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.05))
    sig = fft_filter(sig, 'lp', bright, 2)
    e = np.minimum(1, t / 0.004) * np.exp(-t / 0.15)
    return sig * e


def bell(note, dur=0.7):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(note)
    sig = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.12)
           + 0.2 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.06))
    return sig * np.minimum(1, t / 0.003) * np.exp(-t / 0.26)


def square_note(freq, dur=0.12):
    """Arcade blip: soft square wave (odd harmonics) with fast decay."""
    n = int(SR * dur)
    t = tgrid(n)
    ph = 2 * np.pi * freq * t
    sig = np.sin(ph) + 0.32 * np.sin(3 * ph) + 0.12 * np.sin(5 * ph)
    sig = fft_filter(sig, 'lp', 3600, 2)
    return sig * np.minimum(1, t / 0.004) * np.exp(-t / (dur * 0.55)) * 0.7


def sweep(f0, f1, dur=0.35):
    """Power-up sweep: square-ish tone gliding from f0 to f1."""
    n = int(SR * dur)
    t = tgrid(n)
    freq = f0 + (f1 - f0) * (t / dur) ** 1.5
    ph = 2 * np.pi * np.cumsum(freq) / SR
    sig = np.sin(ph) + 0.3 * np.sin(3 * ph) + 0.1 * np.sin(5 * ph)
    sig = fft_filter(sig, 'lp', 3800, 2)
    e = np.minimum(1, t / 0.006) * np.minimum(1, (dur - t) / 0.05)
    return sig * np.clip(e, 0, 1) * 0.55


def click_sfx(pitch=1900, amp=1.0):
    n = int(SR * 0.05)
    t = tgrid(n)
    tone = np.sin(2 * np.pi * pitch * t) * np.exp(-t / 0.008)
    pop = np.sin(2 * np.pi * (420 + 260 * np.exp(-t / 0.01)) * t) * np.exp(-t / 0.015) * 0.7
    return (tone * 0.6 + pop) * amp


def impact(big=False):
    n = int(SR * (1.2 if big else 0.75))
    t = tgrid(n)
    f = 38 + 45 * np.exp(-t / 0.06)
    phase = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(phase) * np.exp(-t / (0.34 if big else 0.22))
    thump = fft_filter(rng.standard_normal(n), 'lp', 260, 2) * np.exp(-t / 0.07) * 0.55
    air = fft_filter(rng.standard_normal(n), 'bp', (1200, 6500), 2) * np.exp(-t / 0.16) * (0.35 if big else 0.2)
    return sub * (1.0 if big else 0.75) + thump + air


def whoosh(dur=0.75, bright=1.0):
    n = int(SR * dur)
    t = tgrid(n)
    peak = dur * 0.62
    e = np.where(t < peak, (t / peak) ** 2.4, np.exp(-(t - peak) / 0.09))
    noise = rng.standard_normal(n)
    sig = fft_filter(noise, 'bp', (500 * bright, 5200 * bright), 2)
    sig2 = fft_filter(rng.standard_normal(n), 'hp', 6000, 2) * np.clip(t / peak, 0, 1) ** 4 * 0.35
    return (sig + sig2) * e


def shaker(accent=False):
    n = int(SR * (0.07 if accent else 0.05))
    t = tgrid(n)
    noise = fft_filter(rng.standard_normal(n), 'hp', 6200, 3)
    noise = fft_filter(noise, 'bp', (6200, 12500), 2)
    return noise * np.exp(-t / (0.028 if accent else 0.018))


def rim():
    n = int(SR * 0.09)
    t = tgrid(n)
    tone = np.sin(2 * np.pi * 1750 * t) * np.exp(-t / 0.006) + 0.5 * np.sin(2 * np.pi * 820 * t) * np.exp(-t / 0.012)
    click = fft_filter(rng.standard_normal(n), 'bp', (2200, 6800), 2) * np.exp(-t / 0.004) * 0.6
    return tone + click


def tom(freq):
    n = int(SR * 0.34)
    t = tgrid(n)
    f = freq * (0.72 + 0.55 * np.exp(-t / 0.05))
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-t / 0.13)
    thump = fft_filter(rng.standard_normal(n), 'lp', 320, 2) * np.exp(-t / 0.03) * 0.4
    return body + thump


def lead_note(note, dur=0.6, bright=2500, vib=0.0):
    n = int(SR * dur)
    t = tgrid(n)
    f = midi(note)
    vibr = 1 + vib * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.18, 0, 1)
    phase = 2 * np.pi * np.cumsum(f * vibr) / SR
    sig = (np.sin(phase) + 0.34 * np.sin(2 * phase + 0.4) + 0.16 * np.sin(3 * phase + 0.9)
           + 0.08 * np.sin(4 * phase))
    sig = fft_filter(sig, 'lp', bright, 2)
    e = np.minimum(1, t / 0.012) * np.minimum(1, (dur - t) / 0.09) * np.exp(-t / (dur * 0.95))
    return sig * np.clip(e, 0, 1)


def riser(dur=0.55):
    n = int(SR * dur)
    t = tgrid(n)
    e = (t / dur) ** 3
    noise = fft_filter(rng.standard_normal(n), 'hp', 2400, 2)
    tone_f = 220 * 2 ** (t / dur * 2.2)
    tone = np.sin(2 * np.pi * np.cumsum(tone_f) / SR) * 0.15
    return (noise * 0.55 + tone) * e


def reverb_ir(dur=1.7, decay=0.55, seed=1):
    r = np.random.default_rng(seed)
    n = int(SR * dur)
    t = tgrid(n)
    ir = r.standard_normal(n) * np.exp(-t / decay)
    ir = fft_filter(ir, 'lp', 4200, 2)
    ir /= np.max(np.abs(ir)) + 1e-9
    return ir


def convolve_reverb(sig, wet=0.22, seed=5):
    n = len(sig) + int(SR * 1.7)
    nfft = 1 << int(np.ceil(np.log2(n)))
    ir = reverb_ir(seed=seed)
    S = np.fft.rfft(sig, nfft)
    I = np.fft.rfft(ir, nfft)
    out = np.fft.irfft(S * I, nfft)[:n]
    out = out / (np.max(np.abs(out)) + 1e-9) * np.max(np.abs(sig) + 1e-9)
    return out * wet


# ---------------------------------------------------------------- build tracks
drums = np.zeros((2, N))
music = np.zeros((2, N))      # pad + plucks + bells (gets reverb)
bass = np.zeros((2, N))
fx = np.zeros((2, N))
sfx = np.zeros((2, N))

# Chord plan: one chord per bar (2.5 s). Bars 6-7 stay on C for lift.
bars = [
    ('Am', [57, 60, 64, 69], [69, 72, 76, 81], 33),
    ('F',  [53, 57, 60, 65], [69, 72, 77, 81], 29),
    ('C',  [48, 55, 60, 64], [67, 72, 76, 79], 36),
    ('G',  [55, 59, 62, 67], [67, 71, 74, 79], 31),
    ('Am', [57, 60, 64, 69], [69, 72, 76, 81], 33),
    ('F',  [53, 57, 60, 65], [69, 72, 77, 81], 29),
    ('C',  [48, 55, 60, 64], [72, 76, 79, 84], 36),
    ('G',  [55, 59, 62, 67], [71, 74, 79, 83], 31),
    ('Am', [57, 60, 64, 69], [69, 72, 76, 81], 33),
    ('F',  [53, 57, 60, 65], [69, 72, 77, 81], 29),
    ('C',  [48, 55, 60, 64], [72, 76, 79, 84], 36),
]

K = kick()
SN = snare()
CL = clap()
H_CLOSED = [hat(False) for _ in range(4)]
H_OPEN = hat(True)
SH_ACC = [shaker(True) for _ in range(4)]
SH_SOFT = [shaker(False) for _ in range(4)]
RIM = rim()
TOMS = [tom(196.0), tom(155.6), tom(130.8), tom(110.0)]

# lead topline per bar: (beat position, note, duration in beats)
lead_motifs = [
    [],
    [],
    [(0, 76, 1.25), (1.5, 79, 0.5), (2, 81, 1.4), (3.5, 79, 0.4)],
    [(0, 74, 0.75), (0.75, 76, 0.75), (1.5, 79, 0.5), (2, 76, 1.1), (3.25, 74, 0.6)],
    [(0, 76, 1.25), (1.5, 81, 0.5), (2, 84, 1.4), (3.5, 81, 0.4)],
    [(0, 81, 0.75), (0.75, 79, 0.75), (1.5, 76, 0.5), (2, 79, 1.1), (3.25, 81, 0.6)],
    [(0, 84, 1.25), (1.5, 86, 0.5), (2, 88, 1.4), (3.5, 86, 0.4)],
    [(0, 88, 1.15), (1.25, 86, 0.55), (2, 84, 1.4), (3.5, 88, 0.42)],
    [],
    [],
    [],
]

for bi, (name, chord, arp, root) in enumerate(bars):
    t0 = bi * BAR
    is_last = bi == 7
    # pad: full bar, slightly longer to overlap
    pc = pad_chord(chord, BAR + 0.35)
    add(music, t0, pc, gain=0.34 if bi < 6 else 0.42, pan=-0.25)
    add(music, t0, pad_chord(chord[1:] + [chord[0] + 12], BAR + 0.35), gain=0.22, pan=0.3)

    # pads are ducked by sidechain below; bass pattern
    if bi == 0:
        bass_steps = [(0, 0.55, 0), (1.5, 0.35, 12), (2, 0.5, 0), (3, 0.3, 0), (3.5, 0.35, 12)]
    elif bi in (6, 7):
        bass_steps = [(0, 0.5, 0), (1, 0.35, 0), (1.5, 0.35, 12), (2, 0.5, 0), (3, 0.3, 0), (3.5, 0.35, 0)]
    else:
        bass_steps = [(0, 0.5, 0), (1, 0.35, 0), (1.5, 0.38, 12), (2, 0.5, 0), (2.5, 0.32, 7), (3, 0.35, 0), (3.5, 0.32, 12)]
    for beat_pos, dur_b, semi in bass_steps:
        add(bass, t0 + beat_pos * BEAT, bass_note(root + semi, dur_b * BEAT + 0.06), gain=0.62, pan=0)

    # drums: four on the floor + clap on 2 & 4 + moving hats (bar 0 = strobe/button: half-time kick, no snare)
    for b in range(4):
        if bi == 0 and b in (1, 3):
            continue
        add(drums, t0 + b * BEAT, K, gain=0.9 if b == 0 else 0.82, pan=0)
    for b in (1, 3):
        if bi == 0:
            continue
        add(drums, t0 + b * BEAT, SN, gain=0.5, pan=0.05)
        add(drums, t0 + b * BEAT, CL, gain=0.42, pan=-0.06)
    # 16th hats (16 steps per bar)
    for s in range(16):
        tt = t0 + s * BEAT / 4
        if s % 4 == 2:
            add(drums, tt, H_OPEN, gain=0.2, pan=0.25)
        elif s % 2 == 0:
            add(drums, tt, H_CLOSED[(s // 4) % 4], gain=0.16 if s % 4 == 0 else 0.2, pan=0.28)
        else:
            add(drums, tt, H_CLOSED[(s + 1) % 4], gain=0.085 if bi > 0 else 0.06, pan=-0.22)
    # little ghost snare before bar end every 2 bars
    if bi in (1, 3, 5):
        add(drums, t0 + 3.75 * BEAT, SN, gain=0.2, pan=0.1)

    # shaker 16ths: accent the offbeat 8ths, light in the first bar
    for s in range(16):
        tt = t0 + s * BEAT / 4
        if s % 4 == 2:
            add(drums, tt, SH_ACC[(s // 4) % 4], gain=0.115 if bi > 0 else 0.07, pan=0.42)
        elif s % 2 == 0:
            add(drums, tt, SH_SOFT[(s // 4) % 4], gain=0.07 if bi > 0 else 0.04, pan=0.38)
        else:
            add(drums, tt, SH_SOFT[(s + 1) % 4], gain=0.042 if bi > 0 else 0.025, pan=0.3)

    # rim syncopation on the "and" of 2 and the pickup to 4
    if bi >= 1:
        add(drums, t0 + 1.5 * BEAT, RIM, gain=0.2, pan=-0.3)
        if bi % 2 == 1:
            add(drums, t0 + 2.75 * BEAT, RIM, gain=0.13, pan=-0.34)
        if bi in (2, 5, 6):
            add(drums, t0 + 3.5 * BEAT, RIM, gain=0.16, pan=-0.3)

    # tom fills into the bar 4 and bar 8 turns
    if bi in (3, 6):
        fill = [(3.0, 0, 0.34), (3.25, 1, 0.42), (3.5, 2, 0.5), (3.75, 3, 0.58)]
        if bi == 6:
            fill = [(2.5, 0, 0.26), (2.75, 1, 0.32), (3.0, 2, 0.36), (3.25, 1, 0.42), (3.5, 2, 0.48), (3.75, 3, 0.6)]
        for pos, idx, g in fill:
            add(drums, t0 + pos * BEAT, TOMS[idx], gain=g, pan=-0.3 + 0.2 * idx)

    # topline lead: enters on bar 3, lifts an octave in the last two bars
    for pos, note, beats in lead_motifs[bi]:
        ld = lead_note(note, dur=beats * BEAT + 0.14, bright=2250 + bi * 70, vib=0.004 if beats > 0.8 else 0.0)
        gg = 0.2 if bi < 6 else 0.235
        add(music, t0 + pos * BEAT, ld, gain=gg, pan=0.12)
        add(music, t0 + pos * BEAT + 0.3125, ld, gain=gg * 0.2, pan=-0.28)

    # arpeggio: 16th-note pluck pattern (skip some steps for groove)
    step_patterns = [
        [0, 2, 3, 2, 1, 3, 2, 3, 0, 2, 3, 2, 1, 2, 3, 1],
        [0, 2, 3, 1, 2, 3, 1, 2, 0, 2, 3, 2, 3, 1, 2, 3],
    ]
    pat = step_patterns[bi % 2]
    for s in range(16):
        if bi == 0 and s < 4:
            continue
        if s in (6, 14) and bi < 6:
            continue
        note = arp[pat[s] % len(arp)]
        if s % 8 == 6:
            note += 12
        vel = 0.26 if s % 4 == 0 else (0.19 if s % 2 == 0 else 0.15)
        p = pluck(note, dur=0.4, bright=2100 + (bi * 90))
        pan = -0.32 if (s % 2 == 0) else 0.34
        add(music, t0 + s * BEAT / 4, p, gain=vel, pan=pan)
        # dotted-8th echo
        add(music, t0 + s * BEAT / 4 + 0.3125, p, gain=vel * 0.28, pan=-pan)
        add(music, t0 + s * BEAT / 4 + 0.625, p, gain=vel * 0.11, pan=pan)

# ---------------------------------------------------------------- sidechain pump
t_all = tgrid(N)
beat_phase = t_all % BEAT
duck = 1.0 - 0.5 * np.exp(-beat_phase / 0.075)
# only duck from 0.05s onward (avoid muting very first hit)
duck = np.where(t_all < 0.05, 1.0, duck)
bass *= duck
music *= (0.72 + 0.28 * duck)

# ---------------------------------------------------------------- transitions / fx
cut_times = [0.75, 1.9, 4.3, 5.5, 7.1, 15.25, 18.7, 20.8]
for i, ct in enumerate(cut_times):
    # whoosh centered just before / on cut
    w = whoosh(0.7, bright=1.0 if i % 2 == 0 else 1.18)
    add(fx, ct - 0.42, w, gain=0.42, pan=-0.45)
    add(fx, ct - 0.42 + 0.03, whoosh(0.7, bright=0.85)[::-1] * 0, gain=0, pan=0.45)
    w2 = whoosh(0.7, bright=1.1)
    add(fx, ct - 0.4, w2, gain=0.32, pan=0.45)
    r = riser(0.55)
    add(fx, ct - 0.55, r, gain=0.3, pan=0.0)
    imp = impact(big=(ct in (7.1,)))
    add(fx, ct, imp, gain=0.85 if ct == 7.1 else 0.55, pan=0)

# opening impact + air
add(fx, 0.0, impact(big=True), gain=0.85, pan=0)
add(fx, 0.0, whoosh(0.9, bright=1.2), gain=0.25, pan=-0.2)

# tagline air lift at 18.7 + sub thump under the 23.0 end-logo hit
spark = bell(84, 1.2) + bell(91, 1.2) * 0.6
add(fx, 18.7, spark, gain=0.18, pan=0.2)
sub_end = np.sin(2 * np.pi * 65.4 * tgrid(int(SR * 0.9))) * np.exp(-tgrid(int(SR * 0.9)) / 0.28)
add(fx, 23.0, sub_end, gain=0.5, pan=0)

# ---------------------------------------------------------------- UI sound effects
def sx(t, sig, gain=1.0, pan=0.0):
    add(sfx, t, sig, gain=gain, pan=pan)

# Sound map (MOTION.md): pop = lands, whoosh = slides/cuts, tick = counts,
# click = cursor press. One short sound per move, kept quiet under the music.


# --- button-launch SFX map (25.708s timeline; hits land on picture actions)
# logo strobe pops 0.08-0.65s (frames 2/4/5-13/15 flashes)
for _t, _p in [(0.08, -0.3), (0.17, 0.25), (0.25, -0.2), (0.38, 0.3), (0.46, -0.28), (0.58, 0.2), (0.65, -0.15)]:
    sx(_t, click_sfx(720, 1.0), 0.13, _p)
# button turn: top view at 1.13s (f27), caption words land ~1.63s (f39)
sx(1.14, click_sfx(1500, 1.0), 0.3, 0.1)
sx(1.63, click_sfx(950, 1.0), 0.2, 0.0)
# caption chart draws on: ascending ticks 2.05-4.2s
for _i in range(11):
    sx(2.05 + _i * 0.21, square_note(600 + _i * 45, 0.07), 0.06, -0.2 + 0.04 * _i)
# red close-ups: scanline hit 4.35s, wash pop 5.0s
sx(4.35, click_sfx(1400, 1.0), 0.28, -0.15)
sx(5.01, click_sfx(720, 1.0), 0.18, 0.1)
# studio button big at 6.13s (f147) + soft bell snap
sx(6.14, click_sfx(1700, 1.0), 0.4, 0.05)
sx(6.3, bell(79, 0.5), 0.2, 0.1)
# flash montage stabs (frames 156-167 = 6.5-7.0s): rapid alternating square blips
for _i in range(12):
    sx(6.54 + _i * 0.042, square_note(900 if _i % 2 == 0 else 1350, 0.05), 0.07, -0.3 + 0.05 * _i)
# "is with" takeoff sweep at 7.35s
sx(7.35, sweep(300, 1250, 0.38), 0.16, 0.05)
# dashboard counters: beat ticks 8.35-15.0s, bells at the turns
for _i in range(11):
    sx(8.35 + _i * 0.625, click_sfx(2400 + (_i % 3) * 180, 1.0), 0.09, -0.2 + 0.04 * _i)
sx(10.05, bell(72, 0.45), 0.18, 0.05)
sx(12.55, bell(76, 0.45), 0.18, 0.1)
# photo wall card pops 15.4-16.45s (wall whoosh is in transitions at 15.25)
for _t, _p in [(15.42, -0.3), (15.75, 0.25), (16.08, -0.15), (16.45, 0.3)]:
    sx(_t, click_sfx(720, 1.0), 0.16, _p)
# tagline bells at 18.7s
sx(18.71, bell(79, 0.55), 0.26, 0.0)
sx(18.82, bell(86, 0.7), 0.24, 0.08)
# CTA click 20.85s + bright success arp
sx(20.86, click_sfx(1700, 1.0), 0.4, 0.05)
for _nt, _dt in [(84, 20.95), (88, 21.03), (91, 21.11), (96, 21.22)]:
    sx(_dt, bell(_nt, 0.7), 0.2, 0.0)
# end logo lands 23.0s: pop + level jingle + tonic bells
sx(23.0, click_sfx(620, 1.0), 0.4, 0.0)
for _nt, _dt in [(784, 23.05), (988, 23.13), (1175, 23.21), (1568, 23.3)]:
    sx(_dt, square_note(_nt, 0.22), 0.12, 0.03)
for _nt, _dt in [(69, 23.02), (76, 23.06), (81, 23.1), (84, 23.16)]:
    sx(_dt, bell(_nt, 0.9), 0.2, 0.05)

# ---------------------------------------------------------------- mixdown
# reverb sends for music and sfx (light)
music_wet = np.stack([convolve_reverb(music[0], 0.26, 5), convolve_reverb(music[1], 0.26, 6)])
sfx_wet = np.stack([convolve_reverb(sfx[0], 0.12, 7), convolve_reverb(sfx[1], 0.12, 8)])
# trim reverb to N
mix = drums * 1.0 + bass * 0.95 + music + music_wet[:, :N] + fx * 0.9 + sfx + sfx_wet[:, :N]

# section dynamics: sparse logo/button intro, full from the 7.1 takeoff,
# strip at the 18.7 tagline, lift through CTA into the 23.0 logo hit
dyn = np.interp(
    t_all,
    [0.0, 0.8, 2.5, 7.1, 15.25, 18.7, 20.8, 23.0, 25.7083],
    [0.78, 0.86, 0.94, 1.0, 1.03, 0.92, 1.02, 1.08, 0.98],
)
mix *= dyn

# gentle peak rounding only: keeps the dynamics intact while taming the loudest kicks
mix = mix / (np.max(np.abs(mix)) + 1e-9)
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
fade_n = int(SR * 0.5)
fade = np.linspace(1, 0, fade_n) ** 1.5
mix[:, -fade_n:] *= fade

# remove DC, peak-normalise (final -14 LUFS loudnorm happens at mux time)
mix -= mix.mean(axis=1, keepdims=True)
peak = np.max(np.abs(mix))
mix = mix / peak * 0.76

# 16-bit stereo WAV
out_path = Path(__file__).resolve().parent / 'outreach-music-bed-v2.wav'
pcm = (np.clip(mix.T, -1, 1) * 32767).astype('<i2')
with wave.open(str(out_path), 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('wrote', out_path, 'peak', round(float(np.max(np.abs(mix))), 3), 'dur', DUR)
