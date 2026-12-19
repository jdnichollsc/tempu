---
name: tempu-session
description: Inspect, render and edit a TEMPU session or .tempu project from the command line - list tracks, bounce a mix or a single stem with chosen tracks muted, pull a recording out, or add a WAV as a new track. Use this whenever the task touches TEMPU's Session.json, a .tempu file, `TEMPU --render`, a track's mute/tune/level settings, or getting audio in or out of TEMPU, even if the user only says "render my session", "add this vocal to TEMPU" or "why does my take sound robotic".
---

# Working on a TEMPU session from outside the app

TEMPU keeps the live session as plain JSON next to its audio, and the app binary can render a project headlessly. That
is enough to bounce stems, try settings and add tracks without clicking through the UI.

`scripts/tempu_session.py` (standard library only) wraps the routine operations. Run it with `-h` for the full list.

```bash
python scripts/tempu_session.py info                                   # tracks, mute, where each clip starts (seconds)
python scripts/tempu_session.py render out.wav --mute "Vocal 1"        # bounce with edits; the live session is not touched
python scripts/tempu_session.py render guide.wav --only "Original vocal"
python scripts/tempu_session.py render dry.wav --set "Vocal 3:vocal.amount=0"   # same mix, tuner off
python scripts/tempu_session.py render alt.wav --asset "Vocal 3=fixed.wav"      # same mix, different audio on that track
python scripts/tempu_session.py extract "Vocal 3" take.wav             # raw recording + where it sits in the song
python scripts/tempu_session.py add-track new.wav --name "Vocal 4" --like "Vocal 3" --muted --no-tune
```

`--app` (or `$TEMPU_APP`) points at `TEMPU.app`; in a checkout it is `build/TEMPU.app`.

## Where things are

- **Live session:** `~/Library/Application Support/TEMPU/Session.json`, with each recording beside it as `<ASSET-UUID>.wav`.
  Top-level keys: `title`, `bpm`, `bars`, `tracks`, `references`, `chat`.
- **Portable project (`.tempu`):** `{"song": <same shape as Session.json>, "audio": {"<ASSET-UUID>": "<base64 WAV>"}}`.
  It embeds audio for every track, muted ones included, so files get large (hundreds of MB).
- **Headless render:** `TEMPU.app/Contents/MacOS/TEMPU --render in.tempu out.wav` prints `PASS <n> stereo frames` and writes
  the full song length at 44.1 kHz.

## How a track is laid out

- `clips` is a list of regions `[start, length, sourceOffset, gain, fadeIn, fadeOut, ...]`, **in beats** (quarter notes).
  Seconds = beats x 60 / bpm. A recording that starts 26.28 s into a 122 bpm song has `start` 53.44.
- `asset` names the WAV; `mute`, `solo`, `gain`, `pan` are what they say.
- `vocal` is the vocal chain: `root` (0-11, pitch class of the key), `scale`, `amount` (pitch-correction strength, 0 = off),
  `speed`, `human`, `shift`, `gate`, `squeeze`, `air`, `deess`, `space`, `blend`, `level` (loudness leveler).

## Things that bite

- **Edit Session.json only while TEMPU is closed.** The app rewrites the file from memory, so an edit made underneath
  it is silently lost. `add-track` refuses to run while TEMPU is open and writes a timestamped backup first.
- **Rendering never needs the live session to change.** `pack` and `render` apply `--mute/--only/--set/--asset` to a copy.
  Prefer that over toggling tracks in the real session and forgetting to put them back.
- **The render is a few milliseconds late** (258 samples at 44.1 kHz in the build this was measured on). It does not
  matter when every stem comes from a render; it does when you line a render up against a raw recording.
- **`render` refuses to overwrite** an existing file, so a stale bounce cannot be mistaken for a fresh one.
- **Stems of a commercial recording contain more than their label says.** A separated "vocals" stem carries backing
  vocals and reverb tails along with the lead; do not treat every note in it as the lead melody.

## The built-in tuner and "robotic" vocals

The vocal rack corrects pitch by splicing: a read head drifts through the audio and jumps back one short grain through
a brief crossfade. At high `amount` and fast `speed` those splices are audible as a voice that "splits" or sounds
digital, most on quiet, breathy phrases. If a singer reports that, compare the same passage rendered with
`--set "<track>:vocal.amount=0"` before blaming the microphone or the room.

Any tuner, this one or an external one, sounds natural only for small moves. Corrections up to about a semitone are
inaudible; moving a note two or more semitones changes the timbre and reads as an effect. A note that far off is a
performance problem (wrong note, or the right note at the wrong time), and the fix is another take, or sliding the
phrase in time, not more correction.

## Mastering a bounce

A render is unmastered (around -17 LUFS for a typical mix). For streaming, normalise to -14 LUFS integrated with a
true-peak ceiling near -1.5 dBTP, for example with ffmpeg's two-pass `loudnorm`. Measure after the final lossy encode
too: AAC can raise the true peak slightly.
