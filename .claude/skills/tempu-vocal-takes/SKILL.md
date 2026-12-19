---
name: tempu-vocal-takes
description: Re-record a lead vocal or backing vocals for a TEMPU song part by part, with the singer coached between takes - sample-locked recording over the backing, a per-take pitch report against the original melody, and automatic comping of the best take of each phrase. Use this whenever someone wants to redo, punch in, fix, double or layer vocals in a TEMPU session, record a choir or harmonies, find which sections of a take are out of tune, or practice a song against its original vocal, even if they only say "help me record this again" or "my voice sounds off here".
---

# Recording vocals in parts, with coaching, for a TEMPU song

A full-song take is hard to get right and tuning cannot rescue the notes that are far off. Recording short parts,
several takes each, and keeping the best take of every phrase gets a clean vocal without heavy correction. These
scripts do the mechanical side; your job between takes is to read the report, check it, and tell the singer one or two
useful things.

The scripts run with `uv run <script>` (dependencies are declared inline) and need the `tempu-session` skill next to
this one. The session must have a **base take** (the singer's existing vocal) and a **guide** (the original vocal, for
example a separated stem).

## Workflow

**1. Prepare the project** (once per song, TEMPU may stay open):

```bash
uv run scripts/prepare.py ~/takes/my-song --base "Vocal 3" --guide "Original vocal" --app build/TEMPU.app
```

It renders the backing and the guide, copies the base take, detects the reference melody and proposes parts of about
12 s cut at silences. Open `project.json` to rename parts ("verse 1", "chorus") or set `"device"` to the audio
interface name. Keep part boundaries inside silences: takes are joined there.

**2. Calibrate the delay** (once per interface, and again after any change to the audio setup):

```bash
uv run scripts/record.py ~/takes/my-song --calibrate
```

The singer holds a headphone against the mic while seven beeps play. Recording is refused until this has run, because
an unmeasured delay puts every take tens of milliseconds late. Wired headphones on the interface's own output:
Bluetooth adds hundreds of milliseconds and bleeds less predictably.

**3. Record a part**, as many takes as wanted (each is kept):

```bash
uv run scripts/record.py ~/takes/my-song 3              # lead
uv run scripts/record.py ~/takes/my-song 3 --choir      # backing voice for the same part
```

Two bars of count-in with clicks, the guide low in the headphones, then the report: seconds sung, level, share of
reference notes within half a semitone (next to the base take's share), and the five worst notes with their times.
Useful flags: `--loud-guide`, `--no-guide`, `--with-base`, `--with-lead`, and `--listen START END` to play a stretch of
the guide alone three times.

**4. Join:**

```bash
uv run scripts/comp.py ~/takes/my-song
```

For every phrase it picks the take closest to the reference (the base take competes as take 0), matches level and
crossfades 30 ms in the silence. Output: `lead.wav` and, if any choir takes exist, `choir.wav` with the voices spread
left, right and centre. Both start at song time 0.

**5. Put the result in TEMPU** (quit TEMPU first):

```bash
python ../tempu-session/scripts/tempu_session.py add-track ~/takes/my-song/lead.wav --name "Vocal (comp)" --like "Vocal 3" --start-seconds 0 --muted --no-tune
```

## Coaching between takes

Read `references/coaching.md` before the first take. The short version:

- **Verify before you correct.** The report compares against a melody detected by machine from a stem that also holds
  backing vocals. Before telling a singer a note is wrong, run `compare.py` on that stretch and read both lines. Twice
  in the session this skill came from, the "wrong note" was an error in the reference, and several "notes dropped too
  early" were the backing vocals holding a note the lead had already left.
- **Name the pattern, not the list.** "Your first note of each phrase starts flat" helps; five timestamps do not.
- **Separate pitch from timing.** A run of notes sharp-then-flat usually means the phrase is sung early or late, not
  out of tune. Say so: the fix is waiting, not aiming higher.
- **Stop when takes stop improving.** After three takes at the same score, more repetition engrains the mistake and
  tires the voice. Move on; the comp only needs one good version of each phrase.
- **Do not promise what tuning cannot do.** Up to about a semitone corrects invisibly. Beyond that it sounds
  processed; that phrase needs a better take or a time shift.

## What the numbers mean

- The percentage is the share of reference notes whose median pitch in the take is within 50 cents. It ignores timing
  and is noisy on short parts: a difference of five points between takes is not meaningful.
- Choir takes are not scored. The reference cannot separate backing lines from the lead.
- Nobody has listened. Everything here is measurement; the singer's ear is the final check, and say so when you
  report results.
