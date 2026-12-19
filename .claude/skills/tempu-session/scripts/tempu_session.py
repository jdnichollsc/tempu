#!/usr/bin/env python3
"""Inspect, render and edit a TEMPU session from the command line. Standard library only.

  tempu_session.py info                                  tracks, mute state, clip start in seconds, asset
  tempu_session.py pack out.tempu [edits]                live session -> portable project (live session untouched)
  tempu_session.py render out.wav [edits]                pack to a temp file, then `TEMPU --render`
  tempu_session.py extract "Vocal 3" out.wav             copy a track's raw recording
  tempu_session.py add-track take.wav --name "Vocal 4" --like "Vocal 3" [--start-seconds 26.28] [--muted] [--no-tune]

Edits (repeatable, applied to the copy only): --mute NAME  --unmute NAME  --only NAME (mute every other track)
  --set "TRACK:path=value" e.g. --set "Vocal 3:vocal.amount=0"  --asset "TRACK=file.wav" (swap a track's audio)
Options: --session DIR (default ~/Library/Application Support/TEMPU)  --app PATH to TEMPU.app (or $TEMPU_APP)
"""
import argparse, base64, copy, json, os, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path

def app_binary(app):
    for c in [app, os.environ.get("TEMPU_APP"), "build/TEMPU.app", "/Applications/TEMPU.app", str(Path.home() / "Applications/TEMPU.app")]:
        if c and (Path(c) / "Contents/MacOS/TEMPU").exists(): return str(Path(c) / "Contents/MacOS/TEMPU")
    sys.exit("TEMPU.app not found: pass --app /path/to/TEMPU.app or set TEMPU_APP")

def load(d): return json.loads((d / "Session.json").read_text())
def track(song, name):
    m = [t for t in song["tracks"] if t.get("name") == name]
    if len(m) != 1: sys.exit(f'{len(m)} tracks named "{name}". Tracks: ' + ", ".join(t.get("name", "?") for t in song["tracks"]))
    return m[0]
def seconds(song, beats): return beats * 60 / song["bpm"]

def edited(song, a, d):
    """Apply the command-line edits to a deep copy; returns (song, {assetId: wav path override})."""
    s = copy.deepcopy(song); swap = {}
    for n in a.mute: track(s, n)["mute"] = True
    for n in a.unmute: track(s, n)["mute"] = False
    if a.only:
        for n in a.only: track(s, n)
        for t in s["tracks"]: t["mute"] = t.get("name") not in a.only; t["solo"] = False
    for e in a.set:
        name, rest = e.split(":", 1); path, val = rest.split("=", 1); o = track(s, name); keys = path.split(".")
        for k in keys[:-1]: o = o[k]
        o[keys[-1]] = json.loads(val)
    for e in a.asset:
        name, f = e.split("=", 1); swap[track(s, name)["asset"]] = Path(f)
    return s, swap

def pack(song, swap, d, out):
    ids = {t["asset"] for t in song["tracks"] if t.get("asset")} | {r["asset"] for r in song.get("references", []) if isinstance(r, dict) and r.get("asset")}
    audio = {}
    for i in sorted(ids):
        f = swap.get(i, d / f"{i}.wav")
        if not f.exists(): sys.exit(f"missing audio for asset {i}: {f}")
        audio[i] = base64.b64encode(f.read_bytes()).decode()
    Path(out).write_text(json.dumps({"song": song, "audio": audio}))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", default=str(Path.home() / "Library/Application Support/TEMPU")); ap.add_argument("--app")
    sub = ap.add_subparsers(dest="cmd", required=True); sub.add_parser("info")
    for c in ("pack", "render"):
        p = sub.add_parser(c); p.add_argument("out")
        for f in ("mute", "unmute", "only", "set", "asset"): p.add_argument("--" + f, action="append", default=[])
    p = sub.add_parser("extract"); p.add_argument("track"); p.add_argument("out")
    p = sub.add_parser("add-track"); p.add_argument("wav"); p.add_argument("--name", required=True); p.add_argument("--like", required=True)
    p.add_argument("--start-seconds", type=float); p.add_argument("--muted", action="store_true"); p.add_argument("--no-tune", action="store_true"); p.add_argument("--replace", action="store_true")
    a = ap.parse_args(); d = Path(a.session); song = load(d)
    if a.cmd == "info":
        print(f'{song.get("title")}  {song["bpm"]} bpm  {song["bars"]} bars = {seconds(song, song["bars"] * 4):.2f} s')
        for t in song["tracks"]:
            c = t.get("clips") or [[0, 0, 0]]; v = t.get("vocal")
            print(f'  {"M" if t.get("mute") else " "}{"S" if t.get("solo") else " "} {t.get("name", "?"):34} gain {t.get("gain", 1):<5} starts {seconds(song, c[0][0]):7.2f} s  source offset {seconds(song, c[0][2]):5.2f} s  {t.get("voice", ""):6} {(t.get("asset") or "")[:8]}' + (f'  tune {v["amount"]} level {v["level"]}' if v else ""))
    elif a.cmd in ("pack", "render"):
        s, swap = edited(song, a, d)
        if a.cmd == "pack": pack(s, swap, d, a.out); print("wrote", a.out)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "render.tempu"; pack(s, swap, d, f); out = Path(a.out).resolve()
                if out.exists(): sys.exit(f"{out} exists; refusing to overwrite")
                r = subprocess.run([app_binary(a.app), "--render", str(f), str(out)], capture_output=True, text=True)
                print((r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else "")
                if r.returncode or not out.exists(): sys.exit("render failed")
    elif a.cmd == "extract":
        shutil.copy(d / f'{track(song, a.track)["asset"]}.wav', a.out); c = track(song, a.track)["clips"][0]
        print(f'wrote {a.out}; in the song it starts at {seconds(song, c[0]):.4f} s (source offset {seconds(song, c[2]):.4f} s)')
    elif a.cmd == "add-track":
        if subprocess.run(["pgrep", "-x", "TEMPU"], capture_output=True).returncode == 0: sys.exit("Quit TEMPU first: it rewrites Session.json from memory and would drop the new track.")
        if any(t.get("name") == a.name for t in song["tracks"]):
            if not a.replace: sys.exit(f'a track named "{a.name}" exists; pass --replace to swap it')
            song["tracks"] = [t for t in song["tracks"] if t.get("name") != a.name]
        bak = d / f'Session.backup-{time.strftime("%Y%m%d-%H%M%S")}.json'; shutil.copy(d / "Session.json", bak)
        n = copy.deepcopy(track(song, a.like)); u = str(uuid.uuid4()).upper(); shutil.copy(a.wav, d / f"{u}.wav")
        n.update(name=a.name, asset=u, solo=False, mute=a.muted)
        if a.start_seconds is not None: n["clips"][0][0] = a.start_seconds * song["bpm"] / 60
        if a.no_tune and n.get("vocal"): n["vocal"]["amount"] = 0
        song["tracks"].append(n); (d / "Session.json").write_text(json.dumps(song)); print(f'added "{a.name}" ({u[:8]}); backup: {bak.name}')

if __name__ == "__main__": main()
