#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile", "librosa", "sounddevice"]
# ///
"""Show the guide and a take side by side, one note name per tenth of a second. Use it before telling a singer a note is
wrong: the per-note report is built on a detected melody that has errors of its own.
  compare.py PROJECT lead 4 1 80.8 83.2 [more start end pairs]     (kind part take, then time ranges in song seconds)"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent)); from takes_common import *
c = project(sys.argv[1]); kind, k, t = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); r = list(map(float, sys.argv[5:])); SR = c["sr"]
m = json.loads((c["takes"] / f"{kind}{k}_take{t}.json").read_text()); g, _ = sf.read(c["takes"] / f"{kind}{k}_take{t}.wav")
def row(x, t0, a, b):
    mt = midi_track(x, SR, 512); tt = t0 + np.arange(len(mt)) * 512 / SR; o = []
    for s in np.arange(a, b, .1):
        v = mt[(tt >= s) & (tt < s + .1)]; v = v[~np.isnan(v)]; o.append("--" if len(v) == 0 else note_name(np.median(v)))
    return " ".join(f"{x:4}" for x in o)
for a, b in zip(r[::2], r[1::2]):
    i = m["start"]; print(mmss(a)); print(" guide", row(chunk(c, "guide.wav", a - 1, b + 1).mean(1), a - 1, a, b)); print(" take ", row(g[int((a - 1 - i) * SR):int((b + 1 - i) * SR)], a - 1, a, b))
