# TDA

This repository is the project-level home for TDA: live-rig documentation,
cross-project decisions, connection diagrams, and ideas that do not yet belong
to one implementation repository.

It is intentionally not a monorepo. Code and device-specific configuration
remain in focused repositories, while this repository documents how those
parts form the complete live system.

## Live system

- [System map and change impact](map/AGENTS.md)
- [Audio and MIDI connections](docs/live-rig/audio-midi.md)
- [Song transitions](docs/live-rig/tonverk-tr6s-song-pattern-sync.md)
- [Repository responsibilities](docs/architecture.md)

## Component repositories

| Repository | Responsibility |
| --- | --- |
| [TDAwebsite](https://github.com/LeaveTheCapital/TDAwebsite) | Song catalogue and offline browser visuals |
| [tda-chataigne](https://github.com/LeaveTheCapital/tda-chataigne) | Chataigne modules, mappings, scripts, and show configuration |
| [oxi-e16-lua-scripts](https://github.com/LeaveTheCapital/oxi-e16-lua-scripts) | Oxi E16 Lua scripts |
| [pi-midi-router](https://github.com/LeaveTheCapital/pi-midi-router) | Local checkout `~/pimidi`, Raspberry Pi ALSA USB MIDI routing and Python TR-6S SysEx service |

Shared repository automation is maintained separately in
[agent-workflows](https://github.com/LeaveTheCapital/agent-workflows).

## Capturing ideas

Use this repository for system-wide ideas or work whose destination is not yet
clear. Once an idea belongs to a single component, continue the implementation
in that component's repository and link the issues.

Adding the `agent-pr` label to an owner-authored issue asks the configured
coding agent to prepare a pull request.

### Send an Obsidian note to Hermes Kanban

1. Add `hermes` to the note's **Tags** property in Obsidian.
2. Push the note to GitHub. Hermes checks the vault every five minutes and adds
   tagged notes to **Ready** on the TDA board.

TDA is the default workspace. Add `workspace/tda` only if you want to select it
explicitly.

- Omit the assignee tag or use `assignee/none` to leave the card unassigned.
- Use `assignee/default` to let Hermes' default profile start work automatically.
  You can add and push this tag later if the card is still in **Ready** and
  unassigned. The sync updates the existing card instead of creating a duplicate.
