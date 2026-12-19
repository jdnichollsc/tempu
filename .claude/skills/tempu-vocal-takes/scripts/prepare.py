#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile", "librosa", "sounddevice"]
# ///
"""Build a takes project from the live TEMPU session.
  prepare.py PROJECT --base "Vocal 3" --guide "Original vocal" [--vocals "Vocal 1" "Vocal 2" ...] [--session DIR] [--app TEMPU.app]
Renders the backing (every vocal track and the guide muted) and the guide alone, copies the base take, detects the
reference melody note by note and cuts the song into parts at silences. Edit project.json afterwards to rename parts
or move a boundary: boundaries must stay inside silences."""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent)); from takes_common import midi_track, mmss
TOOL = Path(__file__).resolve().parents[2] / "tempu-session/scripts/tempu_session.py"
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--base", required=True); ap.add_argument("--guide", required=True)
ap.add_argument("--vocals", nargs="*", default=None, help="tracks to silence in the backing (default: every track with vocal settings)")
ap.add_argument("--session", default=str(Path.home() / "Library/Application Support/TEMPU")); ap.add_argument("--app"); ap.add_argument("--part-seconds", type=float, default=12)
a = ap.parse_args(); P = Path(a.project); P.mkdir(parents=True, exist_ok=True); song = json.loads((Path(a.session) / "Session.json").read_text())
names = [t["name"] for t in song["tracks"]]; vocals = a.vocals if a.vocals is not None else [t["name"] for t in song["tracks"] if t.get("vocal")]
tool = [sys.executable, str(TOOL), "--session", a.session] + (["--app", a.app] if a.app else [])
def run(*x):
    r = subprocess.run(tool + list(x), capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
for f in ("instrumental.wav", "guide.wav"): (P / f).unlink(missing_ok=True)
mute = [m for n in set(vocals + [a.guide, a.base]) if n in names for m in ("--mute", n)]
run("render", str(P / "instrumental.wav"), *mute); run("render", str(P / "guide.wav"), "--only", a.guide); run("extract", a.base, str(P / "base_take.wav"))
bt = next(t for t in song["tracks"] if t["name"] == a.base); start = bt["clips"][0][0] * 60 / song["bpm"]; sr = sf.info(P / "instrumental.wav").samplerate
x, s2 = sf.read(P / "base_take.wav"); x = x if x.ndim == 1 else x.mean(1)
if s2 != sr: sys.exit(f"base take is {s2} Hz but the render is {sr} Hz; resample the take first")
g, _ = sf.read(P / "guide.wav"); g = g.mean(1); hop = 256; mb = midi_track(np.r_[np.zeros(int(start * sr)), x], sr, hop); mg = midi_track(g, sr, hop); n = min(len(mb), len(mg)); t = np.arange(n) * hop / sr
notes = []; i = 0
while i < n:                                            # voiced runs of the base take, split when pitch leaves the running median by 0.75 st
    if np.isnan(mb[i]): i += 1; continue
    j = i; vals = [mb[i]]
    while j + 1 < n and not np.isnan(mb[j + 1]) and abs(mb[j + 1] - np.median(vals)) < .75: j += 1; vals.append(mb[j])
    if (j - i) * hop / sr >= .06:
        o = mg[i:j + 1]; o = o[~np.isnan(o)]; clear = len(o) >= .6 * (j - i + 1) and np.std(o) < .8
        notes.append({"t0": round(float(t[i]), 2), "t1": round(float(t[j]), 2), "sung": round(float(np.median(vals)), 2), "original": round(float(np.median(o)), 2) if clear else None})
    i = j + 1
(P / "notes.json").write_text(json.dumps(notes))
parts = {}; a0 = notes[0]["t0"] - .4; k = 1
for p, q in zip(notes, notes[1:] + [None]):             # a part ends at the first silence after it is long enough, or at any long rest
    gap = (q["t0"] - p["t1"]) if q else 99
    if (gap > .45 and p["t1"] - a0 >= a.part_seconds) or gap > 3:
        end = (p["t1"] + q["t0"]) / 2 if q and gap <= 3 else p["t1"] + .8; parts[k] = {"start": round(a0, 2), "end": round(end, 2), "name": f"part {k}"}; k += 1
        if q: a0 = end if gap <= 3 else q["t0"] - .4
(P / "project.json").write_text(json.dumps({"bpm": song["bpm"], "sr": sr, "take_start": start, "base": a.base, "guide": a.guide, "device": None, "parts": parts}, indent=1))
print(f"{len(notes)} notes, {sum(n['original'] is not None for n in notes)} with a clear reference; {len(parts)} parts:")
for k, v in parts.items(): print(f"  {k}  {mmss(v['start'])} - {mmss(v['end'])}")
