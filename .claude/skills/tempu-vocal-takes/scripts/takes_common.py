"""Shared helpers for the vocal-takes scripts. A project is a folder with project.json, instrumental.wav, guide.wav,
base_take.wav, notes.json and takes/. All times are seconds on the song clock."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf

def project(path):
    p = Path(path)
    if not (p / "project.json").exists(): sys.exit(f"{p} is not a takes project (no project.json). Run prepare.py first.")
    c = json.loads((p / "project.json").read_text()); c["dir"] = p; c["takes"] = p / "takes"; c["takes"].mkdir(exist_ok=True)
    c["parts"] = {int(k): v for k, v in c["parts"].items()}; return c
mmss = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"
db = lambda x: 20 * np.log10(max(float(x), 1e-9))
def chunk(c, name, a, b):
    x, sr = sf.read(c["dir"] / name, start=int(a * c["sr"]), stop=int(b * c["sr"]), always_2d=True); assert sr == c["sr"]; return x
def base_on_song_clock(c):
    x, _ = sf.read(c["dir"] / "base_take.wav"); x = x if x.ndim == 1 else x.mean(1); return np.r_[np.zeros(int(c["take_start"] * c["sr"])), x]
def midi_track(x, sr, hop=256):
    """Pitch per frame in MIDI semitones (NaN where there is no voice). Frames quieter than 5 % of the loudest are dropped:
    room noise otherwise shows up as confident low notes."""
    import librosa
    f0, _, _ = librosa.pyin(x, fmin=70, fmax=900, sr=sr, frame_length=2048, hop_length=hop); m = 69 + 12 * np.log2(f0 / 440)
    e = librosa.feature.rms(y=x, frame_length=2048, hop_length=hop)[0][:len(m)]; m[:len(e)][e < max(e.max() * .05, 1e-3)] = np.nan; return m
def note_name(m):
    import librosa; return librosa.midi_to_note(round(float(m)), unicode=False)
def reference_notes(c, a, b):
    """Reference notes inside [a, b], minus isolated spikes: a short note more than 4 st from both neighbours and from
    what the singer sang is nearly always an octave error or a backing vocal in the guide stem."""
    N = [n for n in json.loads((c["dir"] / "notes.json").read_text()) if n["original"] is not None]; bad = set()
    for p, q, r in zip(N, N[1:], N[2:]):
        if abs(q["original"] - p["original"]) > 4 and abs(q["original"] - r["original"]) > 4 and q["t1"] - q["t0"] < .5 and abs(q["sung"] - q["original"]) > 4: bad.add(q["t0"])
    return [n for n in N if a <= n["t0"] and n["t1"] <= b and n["t1"] - n["t0"] >= .12 and n["t0"] not in bad]
def score(c, voice, t0, a, b):
    """voice: mono, sample 0 = second t0 of the song. Returns (% of reference notes within half a semitone, rows of
    (time, take minus reference in st or None if not sung, reference note name, base take minus reference))."""
    m = midi_track(voice, c["sr"]); t = t0 + np.arange(len(m)) * 256 / c["sr"]; rows = []
    for n in reference_notes(c, a, b):
        v = m[(t >= n["t0"]) & (t <= n["t1"])]; v = v[~np.isnan(v)]
        rows.append((n["t0"], float(np.median(v)) - n["original"] if len(v) >= 3 else None, note_name(n["original"]), n["sung"] - n["original"]))
    ok = [r for r in rows if r[1] is not None and abs(r[1]) <= .5]; return (100 * len(ok) / len(rows) if rows else 0.0), rows
def phrases(c, a, b, gap=.45):
    N = reference_notes(c, a, b); cuts = [a] + [(p["t1"] + q["t0"]) / 2 for p, q in zip(N, N[1:]) if q["t0"] - p["t1"] > gap] + [b]; return list(zip(cuts, cuts[1:]))
