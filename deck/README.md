# Stream-deck layout for TEMPU

A two-page layout for an Ulanzi D200H (13 keys) that drives TEMPU hands-free while recording. Any deck that can launch
an app works the same way.

![Layout preview](preview.png)

## How a key reaches TEMPU

TEMPU registers the `tempu-deck://<command>` URL scheme (`Studio/Deck.swift`, `Web/deck.js`). Deck software on macOS
opens custom schemes in the browser instead of the app, so each key launches a tiny app that opens the URL and exits.

Commands: `open` `record` `play` `start` `back4` `next4` `loop` `undo` `redo` `keep` `discard` `compare` `send`
`dictate` `save` `export` `mixer` `recover`. Anything else is ignored by the app.

Any local program can open these URLs, so any local program can press these keys. They only do what the same buttons
do in the window.

## Install

1. Build TEMPU (`./build.sh`) and the key apps:
   ```bash
   deck/build-keys.sh          # writes deck/build/keys/<command>.app
   ```
2. Point the layout at this checkout and apply it. With [ulanzi-deck-skills](https://github.com/proyecto26/ulanzi-deck-skills):
   ```bash
   export TEMPU_REPO="$PWD"
   python ulanzi.py build --layout deck/tempu.layout.json --out /tmp/tempu-deck   # dry run: validates and renders a preview
   python ulanzi.py apply --layout deck/tempu.layout.json                         # backs up, writes the profile, restarts the app
   ```
   Without that tool, add an "open application" key per command in your deck software and choose the matching app in
   `deck/build/keys/`.

`tempu.layout.json` is a new profile named "TEMPU"; it does not touch existing profiles. Three keys are left free on
the first page and five in the folder for your own scripts (mastering, sending a bounce to another machine and so on).

## Keys

| Page | Key | Command |
|---|---|---|
| Music | TEMPU | launches the app |
| Music | Start, -4 bars, +4 bars, Play | `start` `back4` `next4` `play` |
| Music | REC / Stop | `record` (press again to stop) |
| Music | Undo, Keep, Discard | `undo` `keep` `discard` (keep or discard the take or edit under review) |
| Music | Dictate, Send to AI | `dictate` `send` |
| Produce | A / B, Loop, Mixer, Redo | `compare` `loop` `mixer` `redo` |
| Produce | Save, Export, Recover | `save` `export` `recover` |
