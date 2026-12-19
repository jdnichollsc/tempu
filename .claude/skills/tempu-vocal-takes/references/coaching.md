# Coaching a singer between takes

What was learned recording one full song this way (a cover of a pop song, sung against a separated vocal stem).
Use it as a starting set of hypotheses, not as rules.

## Reading the report honestly

The per-note report is the fastest view and the least reliable. Three things distort it:

1. **Backing vocals in the guide.** In choruses and climaxes the stem holds harmonies and high falsetto lines. Long
   held notes whose second half spreads to the sides of the stereo image, or that sit an octave above the lead's range,
   are usually the backing. A lead singer who "drops" such a note early is often singing the lead correctly.
   Quick check: compare the level of that note in the mid (L+R) against the side (L-R) signal of the guide; a lead
   phrase is 20 dB or more stronger in the mid, a backing line is close to even.
2. **Octave and harmonic errors.** A single short reference note a fourth or fifth away from its neighbours is nearly
   always a detection error. The scorer already drops isolated spikes; errors of four semitones or more that remain
   still deserve a look with `compare.py`.
3. **Note boundaries.** The reference notes were cut on the singer's base take. Where a new take moves a syllable, a
   correct note can be reported a couple of semitones off for a tenth of a second.

So: use the report to decide where to look, `compare.py` to decide what to say.

## Patterns that came up, and what helped

| Pattern in the data | What it was | What to say |
|---|---|---|
| First note of several phrases 0.6-1 st flat | Entering under the note | "Think the first note higher than feels natural; hum it before the count-in ends." |
| Sharp on the way down, flat on the way up, notes right | Phrase sung about half a second early | "The notes are right. Wait on the long note; go up when the original goes up." Then `--listen` that stretch. |
| A jump up lands 1-2 st short, reached through in-between notes | Sliding into the top note | "Aim at the top note before you leave the bottom one, and give it more air." |
| A quick ornament flattened into a plain note | Missing a turn the original adds | Offer the choice: a plainer phrase is a valid reading. Do not force it with tuning. |
| Scores falling take after take on one part | Fatigue, and a wrong version setting in | Stop that part. Keep the best take and move on; come back another day. |
| Level drops and peak rises on later takes | Pushing | Suggest water and a short break. |

## Levels

Aim for take peaks between -10 and -6 dBFS. Choruses come in 6 dB or more hotter than verses; ask the singer to lean
back or lower the gain before the loud parts rather than after a clipped take.

## Choir takes

Two to four takes of the same line, sung the same way, sound like a group: the small differences between takes do the
work. A take that changes the melody halfway makes the stack sound untidy. A harmony should be a whole take at another
pitch, not mixed into the unison line. If the original's backing line is out of range, an octave down or the chord
tone the singer naturally falls on both work.

## After the comp

Light correction only (notes already within a semitone), then space: a short reverb and a tempo-synced echo make a dry
vocal sit inside the track instead of on top of it. A phrase that is right in pitch but early can be slid in time,
which is far cleaner than re-pitching it.
