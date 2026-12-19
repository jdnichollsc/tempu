#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "soundfile", "librosa", "sounddevice"]
# ///
"""Record one part over the backing, sample-locked, and report how it went.
  record.py PROJECT --calibrate            measure the round-trip delay once (hold a headphone to the mic)
  record.py PROJECT --list                 parts and how many takes each has
  record.py PROJECT 3                      record a lead take of part 3
  record.py PROJECT 3 --choir              record a backing-vocal take (kept separately; all of them get stacked)
  record.py PROJECT --listen 79.5 83.5     play the guide alone for that stretch, three times, no recording
Options: --no-guide  --loud-guide  --with-base (hear the old take)  --with-lead (hear lead.wav from comp.py)
         --count-in BEATS (default 8)  --device NAME (substring of an interface that has inputs AND outputs)"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np, soundfile as sf, sounddevice as sd
sys.path.insert(0, str(Path(__file__).parent)); from takes_common import *
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("project"); ap.add_argument("part", nargs="?", type=int)
for f in ("calibrate", "list", "choir", "no-guide", "loud-guide", "with-base", "with-lead"): ap.add_argument("--" + f, action="store_true")
ap.add_argument("--listen", nargs=2, type=float); ap.add_argument("--count-in", type=int, default=8); ap.add_argument("--device"); a = ap.parse_args()
c = project(a.project); SR = c["sr"]; BEAT = 60 / c["bpm"]; D = c["dir"]
def interface():
    want = a.device or c.get("device"); devs = list(enumerate(sd.query_devices()))
    if want: m = [(i, d) for i, d in devs if want.lower() in d["name"].lower() and d["max_input_channels"] and d["max_output_channels"]]
    else: i = sd.default.device[0]; m = [(i, sd.query_devices(i))] if sd.default.device[0] == sd.default.device[1] else []
    if not m: sys.exit("Need ONE interface that both plays and records, so playback and recording share a clock. Pass --device NAME. Devices:\n" + "\n".join(f"  {d['name']} ({d['max_input_channels']} in, {d['max_output_channels']} out)" for _, d in devs))
    return m[0]
def play_rec(out, i, d):
    ch = min(2, d["max_input_channels"]); g = sd.playrec(out, SR, channels=ch, device=(i, i), dtype="float32", latency="low"); sd.wait()
    return g[:, int(np.argmax((g ** 2).mean(0)))].astype(np.float64)      # the channel the mic is on
def click(n=600): return np.sin(2 * np.pi * 1500 * np.arange(n) / SR) * np.hanning(n) * .5
if a.list or (a.part is None and not a.calibrate and not a.listen):
    for k, p in c["parts"].items(): print(f"  {k}  {mmss(p['start'])} - {mmss(p['end'])}  {p['name']:20} lead takes: {len(list(c['takes'].glob(f'lead{k}_take*.wav')))}  choir takes: {len(list(c['takes'].glob(f'choir{k}_take*.wav')))}")
    sys.exit()
i, d = interface()
if a.listen:
    x, y = a.listen; m = 6 * chunk(c, "guide.wav", x, y) + .5 * chunk(c, "instrumental.wav", x, y); m = m / max(1.0, np.abs(m).max() / .9)
    for _ in range(3): sd.play(m, SR, device=i); sd.wait(); time.sleep(.6)
    sys.exit()
if a.calibrate:
    from scipy.signal import correlate
    n = int(.05 * SR); t = np.arange(n) / SR; sweep = np.sin(2 * np.pi * (800 * t + (4000 - 800) / (2 * .05) * t ** 2)) * np.hanning(n) * .9
    s = np.zeros((SR * 6, 2))
    for k in range(7): p = int(SR * (1 + .6 * k)); s[p:p + n] += sweep[:, None]
    print("Hold a headphone against the mic. Seven short beeps follow..."); time.sleep(2); g = play_rec(s, i, d); sf.write(D / "calibration.wav", g, SR, subtype="PCM_24")
    cc = np.abs(correlate(g, s[:, 0], "full", method="fft")[len(s) - 1:len(s) - 1 + SR // 2]); k = int(np.argmax(cc)); clarity = cc[k] / (np.median(cc) + 1e-12)
    print(f"Recorded peak {db(np.abs(g).max()):.1f} dB. Beep clarity {clarity:.0f}x (needs 12x; plain noise scores about 5x).")
    if np.abs(g).max() < 1e-4: sys.exit("Nothing reached the input: is the mic channel open?")
    if clarity < 12: sys.exit("Beeps not found. If you did not hear them, the headphones are not on this interface; if you did, turn them up and press one against the mic.")
    (D / "latency.json").write_text(json.dumps({"samples": k, "ms": round(1000 * k / SR, 1), "device": d["name"]})); print(f"Round-trip delay {1000 * k / SR:.1f} ms saved."); sys.exit()
if not (D / "latency.json").exists(): sys.exit("Calibrate first (record.py PROJECT --calibrate): without the measured delay, takes land tens of milliseconds late when joined.")
lat = json.loads((D / "latency.json").read_text())
if lat["device"] != d["name"]: sys.exit(f"The delay was measured on '{lat['device']}', not '{d['name']}'. Calibrate again.")
p = c["parts"][a.part]; x, y = p["start"], p["end"]; ini = max(0, x - a.count_in * BEAT); end = y + 1.0
m = chunk(c, "instrumental.wav", ini, end).copy()
if not a.no_guide: m += (6 if a.loud_guide else 2.5) * chunk(c, "guide.wav", ini, end)
if a.with_base: v = base_on_song_clock(c)[int(ini * SR):int(end * SR)]; m[:len(v)] += .6 * v[:, None]
if a.with_lead and (D / "lead.wav").exists(): v, _ = sf.read(D / "lead.wav", start=int(ini * SR), stop=int(end * SR)); m[:len(v)] += 1.5 * v[:, None]
for k in range(int(np.ceil(ini / BEAT)), int(x / BEAT) + 1):       # count-in clicks on the beat, louder on bar lines
    q = int((k * BEAT - ini) * SR)
    if 0 <= q < len(m) - 600 and k * BEAT < x - .05: m[q:q + 600] += click()[:, None] * (1.4 if k % 4 == 0 else .8)
m = m / max(1.0, np.abs(m).max() / .9)
print(f"Part {a.part}: {p['name']}  ({mmss(x)} - {mmss(y)}). Headphones on. {a.count_in} beats of count-in, then sing.")
for s in (3, 2, 1): print(f"  {s}..."); time.sleep(1)
g = play_rec(m, i, d)[lat["samples"]:]                                # sample 0 is second `ini` of the song again
kind = "choir" if a.choir else "lead"; n = len(list(c["takes"].glob(f"{kind}{a.part}_take*.wav"))) + 1; f = c["takes"] / f"{kind}{a.part}_take{n}.wav"; sf.write(f, g, SR, subtype="PCM_24")
v = g[int((x - ini) * SR):int((y - ini) * SR)]; peak = np.abs(v).max(); w = SR // 20; fr = np.sqrt((v[:len(v) // w * w].reshape(-1, w) ** 2).mean(1)); act = fr[fr > max(fr.max() * .1, 1e-3)]
level = db(np.sqrt((act ** 2).mean())) if len(act) else -90; meta = {"part": a.part, "start": ini, "peak": float(peak), "rms_db": level}
note = "  CLIPPING: lower the gain" if peak > .98 else "  (low: move closer or raise the gain)" if level < -30 else ""
if a.choir:
    f.with_suffix(".json").write_text(json.dumps(meta)); print(f"\nSaved {f.name}: sang {len(act) * .05:.1f} of {y - x:.1f} s, level {level:.1f} dB, peak {db(peak):.1f} dB{note}\n{n} choir voice(s) for part {a.part}; they stack, and 2 to 4 sound like a choir."); sys.exit()
pct, rows = score(c, g, ini, x, y); before = 100 * sum(abs(r[3]) <= .5 for r in rows) / max(1, len(rows)); meta["pct"] = pct; f.with_suffix(".json").write_text(json.dumps(meta))
print(f"\nSaved {f.name}: sang {len(act) * .05:.1f} of {y - x:.1f} s, level {level:.1f} dB, peak {db(peak):.1f} dB{note}")
print(f"Reference notes within half a semitone: {pct:.0f} %   (base take: {before:.0f} %)")
for t, dif, name, _ in sorted(sorted([r for r in rows if r[1] is not None and abs(r[1]) > .5], key=lambda r: -abs(r[1]))[:5]): print(f"   {mmss(t)}  reference {name}: {abs(dif):.1f} st {'sharp' if dif > 0 else 'flat'}")
silent = [r for r in rows if r[1] is None]
if silent: print(f"   {len(silent)} reference notes with no voice (late entry or not sung): " + ", ".join(mmss(r[0]) for r in silent[:6]))
