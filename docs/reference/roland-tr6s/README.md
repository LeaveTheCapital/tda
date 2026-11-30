# Roland TR-6S reference

This reference is shared by `tr6s-studio`, `oxi`, and `pimidi`. The repo links assume sibling checkouts under `~/code`.

The rig currently runs firmware **1.51**. Use the Owner's Manual and consult the older `eng02` Parameter Guide alongside the Studio captures for this setup. The older guide has no firmware version on its cover. Keep the `eng04` guide for a possible upgrade to **2.00**. The Studio porting notes record captures from 1.51 / revision `0BDE`.

| Roland document | Use it for | Source PDF |
| --- | --- | --- |
| Owner's Manual, firmware 1.50 and later | Panel operations, patterns, kits, samples, and backups. See p. 36 for MIDI and USB sync. | [Owner's Manual](https://static.roland.com/assets/media/pdf/TR-6S_Manual_eng02_W.pdf) |
| Parameter Guide, firmware 2.00 and later | Parameter names and ranges. See pp. 13–14 for sync and MIDI settings. | [Parameter Guide](https://static.roland.com/assets/media/pdf/TR-6S_Parameter_eng04_W.pdf) |
| MIDI Implementation Chart, revision `eng02`, labeled v1.00 | Drum notes, CC numbers, Program Change, and transport messages. | [MIDI Implementation Chart](https://static.roland.com/assets/media/pdf/TR-6S_MIDIImpleChart_eng02_W.pdf) |

## Local files

These files live in the ignored `downloads/` directory beside this README. Search the text for menu labels and parameters. Use the PDFs to check table alignment, diagrams, and footnotes.

| Document | Local PDF | Searchable text |
| --- | --- | --- |
| Owner's Manual | [PDF](downloads/TR-6S_Manual_eng02_W.pdf) | [Text](downloads/TR-6S_Manual_eng02_W.txt) |
| Parameter Guide, older `eng02` edition | [PDF](downloads/TR-6S_Parameter_eng02_W.pdf) | [Text](downloads/TR-6S_Parameter_eng02_W.txt) |
| Parameter Guide, 2.00 and later | [PDF](downloads/TR-6S_Parameter_eng04_W.pdf) | [Text](downloads/TR-6S_Parameter_eng04_W.txt) |
| MIDI Implementation Chart | [PDF](downloads/TR-6S_MIDIImpleChart_eng02_W.pdf) | [Text](downloads/TR-6S_MIDIImpleChart_eng02_W.txt) |

Run the following from the `tda` root to regenerate searchable text for the three PDFs in the source table. The script uses Poppler's `pdftotext` and downloads missing PDFs with `curl`.

```sh
sh docs/reference/roland-tr6s/download.sh
```

## MIDI lookup

- The chart gives channel 10 as the default basic channel. The Parameter Guide lists `Pattern Ch` for the sequencer and `Kit Ch` for kit Program Changes. Check the configured channels on the device. Roland documents Program Change values 0–127.
- The chart lists Clock, Start, and Stop in both directions. It lists Continue on receive only. See `TempoSync`, `Sync Out`, and `RxStartStop` in the Parameter Guide when tracing transport or clock routing.
- Default drum notes by track are BD 36, SD 38, LT 43, HC 39, CH 42, and OH 46. Alternate notes in `eng02` are BD 35, SD 40, LT 41, HC 54, CH 44, and OH 55. Both sets can be reassigned in `UTILITY > MIDI > Inst Note`.
- Global CCs in both directions include shuffle (9), master FX switch (15), delay level (16), delay time (17), delay feedback (18), master FX control (19), accent (71), and reverb level (91). Beat (2) and fill trigger (70) are transmit-only in the chart. Fill trigger requires `LocalSw` set to `SURFACE`.
- The chart marks System Exclusive unsupported. The Parameter Guide documents the SysEx `Device ID` and the `Tx EditData` and `Rx EditData` settings. The project sources below record working SysEx messages and addresses.

| Track | Tune CC | Decay CC | Level CC | CTRL CC |
| --- | ---: | ---: | ---: | ---: |
| BD | 20 | 23 | 24 | 96 |
| SD | 25 | 28 | 29 | 97 |
| LT | 46 | 47 | 48 | 102 |
| HC | 58 | 59 | 60 | 106 |
| CH | 61 | 62 | 63 | 107 |
| OH | 80 | 81 | 82 | 108 |

## Project sources

- [Studio hardware captures and protocol notes](../../../../tr6s-studio/docs/PROTOCOL.md) record tested messages, bulk layouts, and model-specific behavior.
- [Studio porting notes](../../../../tr6s-studio/docs/TR8S_STUDIO_PORT.md) record the 1.51 hardware baseline.
- [Red Heron Music TR-6S and TR-8S SysEx reference](../../../../oxi/tr6s-sysex-format.md) gives message formats and addresses. It links to the original PDF in `oxi`.
- [Pi parameter map](../../../../pimidi/tr6s-parameter-map.tsv) records the service's controller bindings, ranges, and addresses.
