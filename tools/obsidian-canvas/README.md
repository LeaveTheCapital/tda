# Mermaid diagrams as Obsidian canvases

Tools for turning a Mermaid diagram from this repository into a JSON Canvas
file for the [Obsidian vault](https://github.com/LeaveTheCapital/obsidian-vault).
The vault keeps the [JSON Canvas 1.0 spec](https://github.com/LeaveTheCapital/obsidian-vault/blob/main/docs/json-canvas/spec-1.0.md)
under `docs/json-canvas/`.

| File | Use |
| --- | --- |
| `build_tda_midi_canvas.py` | Builds `TDA Midi.canvas` from the MIDI diagram in `docs/live-rig/audio-midi.md`. Copy it as a starting point for another diagram. |
| `obsidian_canvas_check.py` | Checks any `.canvas` file for overlaps the way Obsidian draws it. |
| `obsidian_screenshot.mjs` | Opens the canvas in a throwaway Obsidian, takes a screenshot at "zoom to fit", and lists overlaps measured from Obsidian's own layout. |

## Why a layout that looks spaced out still overlaps

The JSON coordinates are not what Obsidian shows. In Obsidian 1.15 (checked
against its `app.css` and `app.js`):

- **Labels get bigger as you zoom out.** Edge labels and group titles are
  multiplied by `1 / sqrt(zoom scale)`. At "zoom to fit" a 4,000px-wide canvas
  in a laptop window is at about 0.2 scale, so every label is about 2.2 times
  its 100% size in canvas units. A 20-character label then needs about 450px of
  clear space. Checking gaps at 100% zoom misses this. That is why the first
  `TDA Midi.canvas` overlapped.
- **Group titles are clipped to the group width.** The title sits above the
  group's top-left corner, grows in the same way as edge labels, and gets cut off with an
  ellipsis. Keep about 80px clear above each group for it.
- **Edge labels sit on the midpoint of the curve**, not halfway along a
  straight line. Each route is a cubic bezier from the middle of the chosen
  sides, with control points pushed out by `clamp(distance / 2, 70, 150)`.
- **Below about 0.31 scale, card text is hidden.** Obsidian shows blank
  placeholders until you zoom in. That is expected, not a broken card.
- Mermaid `<-->` becomes a route with arrows at both ends (`fromEnd: "arrow"`).
- A `\n` in an edge label is a real line break. Cards should use `  \n`
  (two spaces) so line breaks survive the "strict line breaks" setting.

## Layout rules that work

1. Lay routes out left to right as in Mermaid, with one column per step and at
   least 400–500px between columns that have labelled routes.
2. Break labels longer than about 12 characters onto two lines, after ` ·` or `,`
   where possible. Keep the words exactly as in Mermaid.
3. Give each route its own pair of sides. Avoid sending a route under an unrelated card,
   and avoid parallel routes whose midpoints land close together.
4. Make groups at least as wide as their title at "zoom to fit", with
   60px padding around their cards. Leave clear space above each group for
   its title.
5. Keep the canvas compact, but spacing wins over size. Labels only grow with
   the square root of the zoom-out, so more space always fixes a collision.

## Build and check

```sh
python3 tools/obsidian-canvas/build_tda_midi_canvas.py "path/to/vault/TDA Midi.canvas"
python3 tools/obsidian-canvas/obsidian_canvas_check.py "path/to/vault/TDA Midi.canvas" --view 894x583 --view 1400x830
```

The builder checks the canvas against the Mermaid source: same nodes, groups,
labels, solid and dotted routes. Dotted routes are purple (`color: "6"`) with
a `◇` before the label. It then runs the overlap check. `--view` is the canvas
area in CSS pixels. 894x583 is a 940x660 window and 1400x830 is a 1440x900
window. If a layout is clean at the smallest view, it is clean at every
closer zoom. Lines starting `warning:` mean a route passes under another
route's label. They are worth fixing, but they do not fail the check.

## Keeping the vault in sync

You don't copy the canvas by hand:

1. Change the mermaid in `docs/live-rig/audio-midi.md`. If you add, remove or
   rename a node or route, update `CARDS` and `SIDES` in
   `build_tda_midi_canvas.py`, then build and check as above.
2. The **Obsidian canvas** workflow in this repo runs the builder on every pull
   request and push that touches the diagram or these tools. It fails if a node
   or route has no position, if the canvas would not match the mermaid, or if
   labels would overlap. So a broken or stale layout can't reach `main`.
3. A successful **Obsidian canvas** run on a push to tda `main` starts the
   vault's **Sync TDA Midi canvas** workflow. That workflow also runs every 3
   hours, or when you run it by hand from the vault Actions tab. If the canvas
   changed, it opens or updates a pull request from the `tda-canvas-sync`
   branch. It never pushes to vault `main`. Merge that pull request and
   Obsidian Git pulls it in. The automatic start needs the tda repo secret
   `VAULT_CANVAS_SYNC_TOKEN`, a fine-grained PAT with Actions: write on
   `LeaveTheCapital/obsidian-vault`. The vault must also allow GitHub Actions
   to create pull requests (Settings > Actions > General).

## Confirm in Obsidian

Text widths in the checker are estimates, so look at the canvas in Obsidian
before opening a PR. Never use the live vault for this. Use a throwaway vault
and a separate profile:

```sh
# Once: unpack the Obsidian AppImage (use the arm64 build on the Pi)
./Obsidian-*.AppImage --appimage-extract
mkdir -p /tmp/canvas-vault /tmp/obsidian-profile
cp "TDA Midi.canvas" /tmp/canvas-vault/
echo '{"vaults":{"check":{"path":"/tmp/canvas-vault","ts":0,"open":true}}}' > /tmp/obsidian-profile/obsidian.json
Xvfb :77 -screen 0 1920x1200x24 &
DISPLAY=:77 squashfs-root/obsidian --no-sandbox --user-data-dir=/tmp/obsidian-profile --remote-debugging-port=9333 &

# Each check (Node 22 or newer):
node tools/obsidian-canvas/obsidian_screenshot.mjs "TDA Midi.canvas" fit-940.png 938x661 --cards
node tools/obsidian-canvas/obsidian_screenshot.mjs "TDA Midi.canvas" fit-1440.png 1440x900
```

Open the PNGs and look at them. `--cards` also opens each card at 100% and
reports any card whose text does not fit.
