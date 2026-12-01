# Repository instructions

## Purpose

- This repository is the canonical project-level documentation and coordination
  space for the TDA live music system.
- Keep implementation code and device-specific configuration in the linked
  component repositories unless a change genuinely belongs at system level.

## Find your task

- For live-rig orientation and change impact, start at [the system map](map/AGENTS.md).

## Documentation

- Preserve original source notes when turning them into structured documents.
- Clearly distinguish confirmed connections from assumptions or proposed
  changes.
- Keep explanatory prose and the corresponding Mermaid diagram together when
  they describe the same system.
- Use stable, descriptive Mermaid node IDs so diagrams remain easy to edit.
- Link to the relevant component repository for implementation details rather
  than duplicating those details here.
- To turn a Mermaid diagram into an Obsidian canvas, use
  [tools/obsidian-canvas](tools/obsidian-canvas/README.md). Obsidian enlarges
  edge labels and group titles when zoomed out, so check the layout at "zoom
  to fit", not at 100%.

## Verification

- Check that relative Markdown links resolve.
- Check Mermaid blocks for valid syntax after editing diagrams.
- Review diagrams against the source notes and call out unresolved ambiguity.
