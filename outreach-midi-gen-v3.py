#!/usr/bin/env python3
"""Write outreach-music-v3.mid: 96 BPM Am-F-C-G arrangement for FluidSynth.

Harmony/melody mirror outreach-music-gen-v2.py (the v2-video engine score).
Channels: 0 piano (stabs+lead), 1 strings pad, 2 acoustic bass, 3 nylon
guitar arp, 9 drums (GM). Velocities humanized with a seeded RNG.
"""
import struct

PPQ = 480
rng_state = 20261220


def rnd(a, b):
    global rng_state
    rng_state = (rng_state * 1103515245 + 12345) % (2**31)
    return a + rng_state % (b - a + 1)


def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


def track_bytes(events):
    """events: list of (tick, bytes) -> MTrk chunk bytes."""
    events = sorted(events, key=lambda e: e[0])
    out = b""
    last = 0
    for tick, data in events:
        out += vlq(tick - last) + data
        last = tick
    return out


def note(events, tick, dur_ticks, ch, note_no, vel):
    events.append((tick, bytes([0x90 | ch, note_no, vel])))
    events.append((tick + dur_ticks, bytes([0x80 | ch, note_no, 0])))


def prog(events, ch, program, vol=100):
    events.append((0, bytes([0xC0 | ch, program])))
    events.append((0, bytes([0xB0 | ch, 7, vol])))


# chord plan per bar: (bass_root, pad_notes, arp_notes)
BARS = [
    (33, [57, 60, 64], [69, 72, 76, 81]),
    (29, [53, 57, 60], [69, 72, 77, 81]),
    (36, [55, 60, 64], [67, 72, 76, 79]),
    (31, [55, 59, 62], [67, 71, 74, 79]),
    (33, [57, 60, 64], [69, 72, 76, 81]),
    (29, [53, 57, 60], [69, 72, 77, 81]),
    (36, [55, 60, 64], [72, 76, 79, 84]),
    (31, [55, 59, 62], [71, 74, 79, 83]),
    (33, [57, 60, 64], [69, 72, 76, 81]),
    (29, [53, 57, 60], [69, 72, 77, 81]),
]
LEAD = {
    2: [(0, 76, 1.25), (1.5, 79, 0.5), (2, 81, 1.4), (3.5, 79, 0.4)],
    3: [(0, 74, 0.75), (0.75, 76, 0.75), (1.5, 79, 0.5), (2, 76, 1.1), (3.25, 74, 0.6)],
    4: [(0, 76, 1.25), (1.5, 81, 0.5), (2, 84, 1.4), (3.5, 81, 0.4)],
    5: [(0, 81, 0.75), (0.75, 79, 0.75), (1.5, 76, 0.5), (2, 79, 1.1), (3.25, 81, 0.6)],
    6: [(0, 84, 1.25), (1.5, 86, 0.5), (2, 88, 1.4), (3.5, 86, 0.4)],
    7: [(0, 88, 1.15), (1.25, 86, 0.55), (2, 84, 1.4), (3.5, 88, 0.42)],
}
BASS_STEPS = [(0, 0), (1, 0), (1.5, 12), (2, 0), (2.5, 7), (3, 0), (3.5, 12)]
BAR0_BASS = [(0, 0), (1.5, 12), (2, 0), (3, 0), (3.5, 12)]
ARP_PAT = [0, 2, 3, 2, 1, 3, 2, 3, 0, 2, 3, 2, 1, 2, 3, 1]

piano, strings, bass, guitar, drums = [], [], [], [], []
prog(piano, 0, 0, 105)
prog(strings, 1, 48, 62)
prog(bass, 2, 32, 115)
prog(guitar, 3, 24, 82)
prog(drums, 9, 0, 100)

for bi, (root, pad, arp) in enumerate(BARS):
    t0 = bi * 4 * PPQ
    # strings pad: whole bar
    for n in pad:
        note(strings, t0, 4 * PPQ, 1, n, 58 + rnd(-6, 6))
    # bass
    steps = BAR0_BASS if bi == 0 else BASS_STEPS
    for pos, semi in steps:
        note(bass, t0 + int(pos * PPQ), int(0.45 * PPQ), 2, root + semi, 100 + rnd(-12, 12))
    # piano stabs on 1 & 3
    stab_beats = [0] if bi == 0 else [0, 2]
    for b in stab_beats:
        for n in pad:
            note(piano, t0 + b * PPQ, int(0.9 * PPQ), 0, n, 78 + rnd(-10, 10))
    # guitar arp 16ths
    for s in range(16):
        if bi == 0 and s < 4:
            continue
        if s in (6, 14) and bi < 6:
            continue
        nn = arp[ARP_PAT[s] % len(arp)] + (12 if s % 8 == 6 else 0)
        vel = 82 if s % 4 == 0 else (68 if s % 2 == 0 else 56)
        note(guitar, t0 + int(s * PPQ / 4), int(0.22 * PPQ), 3, nn, vel + rnd(-10, 10))
    # piano lead (bars 2-7), slight timing humanize
    for pos, nn, durb in LEAD.get(bi, []):
        tt = t0 + int(pos * PPQ) + rnd(-6, 6)
        note(piano, tt, int(durb * PPQ * 0.92), 0, nn, 98 + rnd(-8, 8))
    # drums
    kick_beats = [0, 2] if bi == 0 else [0, 1, 2, 3]
    for b in kick_beats:
        note(drums, t0 + b * PPQ, 100, 9, 36, 112)
    if bi >= 1:
        for b in (1, 3):
            note(drums, t0 + b * PPQ, 100, 9, 38, 96 + rnd(-8, 8))
            note(drums, t0 + b * PPQ + 60, 100, 9, 39, 70)  # clap-ish layer (hand clap GM)
    for s in range(8):
        vel = 66 if s % 2 == 0 else 44
        note(drums, t0 + s * PPQ // 2, 60, 9, 42, vel + rnd(-8, 8))
    if bi >= 2:
        note(drums, t0 + 2 * PPQ + PPQ // 2, 200, 9, 46, 58)  # open hat

# final Am stab at bar 10 (25.0s), ringing into the tail
tfin = 10 * 4 * PPQ
for n in [57, 60, 64, 69]:
    note(strings, tfin, 6 * PPQ, 1, n, 66)
    note(piano, tfin, 3 * PPQ, 0, n + 12, 100)
note(bass, tfin, 3 * PPQ, 2, 33, 112)
note(drums, tfin, 200, 9, 36, 120)

END = 46 * PPQ
conductor = [
    (0, b"\xff\x58\x04\x04\x02\x18\x08"),          # 4/4
    (0, b"\xff\x51\x03" + struct.pack(">I", 625000)[1:]),  # tempo 96bpm
]

tracks = [conductor, piano, strings, bass, guitar, drums]
out = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
for tr in tracks:
    ev = list(tr) + [(END, b"\xff\x2f\x00")]
    body = track_bytes(ev)
    out += b"MTrk" + struct.pack(">I", len(body)) + body

path = "/tmp/opencode/outreach-music-v3.mid"
open(path, "wb").write(out)
print("wrote", path, len(out), "bytes; end tick", END, "=", END / PPQ / 96 * 60, "s")
