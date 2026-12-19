#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile", "librosa", "sounddevice"]
# ///
"""Join the best take of every phrase into one lead vocal, and stack the choir takes.
  comp.py PROJECT                      best take per phrase (the base take competes as take 0)
  comp.py PROJECT --pick 1:2,4:1       force a take for a whole part (part:take)
Writes lead.wav (mono, song clock, starts at 0) and choir.wav (stereo, takes spread left / right / centre).
Each segment is level-matched to the base take and joined with 30 ms fades at cuts that fall in silences."""
import argparse, json, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent)); from takes_common import *
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("project"); ap.add_argument("--pick", default=""); a = ap.parse_args()
c = project(a.project); SR = c["sr"]; D = c["dir"]; pick = {int(p): int(t) for p, t in (x.split(":") for x in a.pick.split(",") if x)}
base = base_on_song_clock(c); frames = sf.info(D / "instrumental.wav").frames; out = np.zeros(frames); out[:min(len(base), frames)] = base[:frames]; F = int(.03 * SR)
def paste(seg, o):
    n = min(len(seg), len(out) - o); seg = seg[:n]; w = np.ones(n); w[:F] = np.linspace(0, 1, F); w[-F:] = np.linspace(1, 0, F); out[o:o + n] = seg * w + out[o:o + n] * (1 - w)
for k, p in c["parts"].items():
    x, y = p["start"], p["end"]; js = sorted(c["takes"].glob(f"lead{k}_take*.json"))
    if not js: print(f"part {k}: no takes, base take kept"); continue
    T = {0: ({"start": 0.0}, base, score(c, base[int(max(0, x - 4) * SR):int((y + 1) * SR)], max(0, x - 4), x, y)[1])}
    for j in js:
        m = json.loads(j.read_text()); g, _ = sf.read(j.with_suffix(".wav")); T[int(j.stem.split("take")[1])] = (m, g, score(c, g, m["start"], x, y)[1])
    ref = np.sqrt((base[int(x * SR):int(y * SR)] ** 2).mean())
    for s, e in phrases(c, x, y):
        def err(t):                       # mean distance from the reference in semitones; an unsung note counts as 2
            v = [min(abs(r[1]), 3) if r[1] is not None else 2.0 for r in T[t][2] if s <= r[0] < e]; return np.mean(v) if v else 9
        t = pick[k] if k in pick else min(T, key=err); m, g, _ = T[t]; whole = g[int((x - m["start"]) * SR):int((y - m["start"]) * SR)]
        gain = 1.0 if t == 0 else np.clip(ref / (np.sqrt((whole ** 2).mean()) + 1e-9), .4, 2.5); i0 = int((s - m["start"]) * SR)
        paste(g[i0:i0 + int((e - s) * SR)] * gain, int(s * SR)); print(f"part {k}  {mmss(s)}-{mmss(e)}: take {t}  ({err(t):.2f} st off; " + ", ".join(f"t{u}={err(u):.2f}" for u in T) + ")")
sf.write(D / "lead.wav", out, SR, subtype="PCM_24"); print("->", D / "lead.wav")
cj = sorted(c["takes"].glob("choir*_take*.json"))
if cj:
    choir = np.zeros((frames, 2)); pan = [(.85, .35), (.35, .85), (.6, .6), (1, .15), (.15, 1)]
    for j in cj:
        m = json.loads(j.read_text()); p = c["parts"][m["part"]]; x, y = p["start"], p["end"]; t = int(j.stem.split("take")[1]); g, _ = sf.read(j.with_suffix(".wav"))
        i0 = int((x - m["start"]) * SR); seg = g[i0:i0 + int((y - x) * SR)].copy(); n = len(seg); w = np.ones(n); w[:F] = np.linspace(0, 1, F); w[-F:] = np.linspace(1, 0, F)
        seg *= w * 10 ** ((-23 - m["rms_db"]) / 20); l, r = pan[(t - 1) % len(pan)]; o = int(x * SR); choir[o:o + n, 0] += seg * l; choir[o:o + n, 1] += seg * r
    sf.write(D / "choir.wav", choir, SR, subtype="PCM_24"); print(f"-> {D / 'choir.wav'}  ({len(cj)} choir takes)")
