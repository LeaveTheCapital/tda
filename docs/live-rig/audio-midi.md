# Audio and MIDI connections

Status: working draft based on the dated physical-connection notes and current Pi repository. Unverified paths are marked below.

This document is the canonical overview of audio, MIDI, clock, control, and
visual routing in the TDA live setup. The original input is preserved in
[the 8 October source notes](source-notes/audio-midi-2026-10-08.txt), with the
newly confirmed wiring recorded in
[the 25 October source notes](source-notes/audio-midi-2026-10-25.txt).
The current Pi routing and TR-6S translation implementation is in the
[Pi router repository](https://github.com/LeaveTheCapital/pimidi).
The [ALSA router note](source-notes/alsa-midi-router-2026-10-25.txt) preserves
the earlier setup.

See [Song transitions](tonverk-tr6s-song-pattern-sync.md) for the requirements
across Tonverk, the Pi, and TDAwebsite.

Solid lines and arrows below represent current wiring or a stated requirement.
Double-headed arrows are two-way USB MIDI connections.
Dotted arrows represent proposed, optional, or unverified paths. A solid
connection can still have an explicit verification note where the physical
connection is known but its behaviour needs testing.

## Audio routing

```mermaid
flowchart LR
    subgraph EURO1["Euro 1 · mono synth voice"]
        ATLANTIX["Intellijel Atlantix"]
        SEALEGS["Intellijel Sealegs<br/>stereo delay"]
        ATLANTIX -->|audio| SEALEGS
    end

    subgraph EURO2["Euro 2 · breakbeat sampler voice"]
        EZE_AUDIO["Ezeptocore"]
        EURO2_MIX["4-channel mixer"]
        IKARIE["Bastl Ikarie<br/>stereo filter"]
        FX_AID["Happy Nerding FX Aid<br/>stereo FX"]
        EZE_AUDIO -->|stereo| EURO2_MIX
        EURO2_MIX -->|stereo| IKARIE
        IKARIE -->|stereo| FX_AID
    end

    BESTIE["Bastl Bestie"]
    BESTIE_FEEDBACK["Normalled feedback effect"]
    ZOOM["Zoom LiveTrak L6"]
    L6_SD["SD multitrack recording"]

    SM7B["Shure SM7B"] -->|"XLR · mono"| ZOOM
    SEALEGS -->|stereo| BESTIE
    FX_AID -->|stereo| BESTIE
    BESTIE_FEEDBACK --> BESTIE
    BESTIE -->|stereo| ZOOM
    TONVERK_AUDIO["Tonverk<br/>stereo master"] -->|stereo| ZOOM
    ZOOM -->|"mono · vocal FX send"| TONVERK_INPUT["Tonverk<br/>routable input"]
    TONVERK_INPUT --> TONVERK_AUDIO
    ZOOM --> L6_SD
    ZOOM -.->|"possible USB audio"| PI_AUDIO["Raspberry Pi<br/>audio processing / speech-to-text"]
```

Exact mixer-channel assignments remain in the source notes. The Bestie feedback
path is musically useful but changes the overall gain, so a repeatable way to
control its level remains an open performance-design problem.

## MIDI, clock, control, and visuals

Tonverk, Oxi E16, TR-6S, and the Lightreft Monolit each connect to the Pi by
USB, and the Pi MIDI routing handles the MIDI between them. The Monolit used
to use the E16's TRS MIDI input; whether that cable is still connected cannot
be seen from the Pi, because that path would appear as E16 USB MIDI. The E16
sends onward hardware MIDI over TRS-A to the Kenton, and Kenton MIDI THRU
feeds Intellijel MIDI 1U. The Pi repository defines ALSA routing, including a
direct Tonverk → TR-6S path for clock and transport when sent, a Monolit →
Tonverk path, and a Tonverk → Monolit path for clock and transport. ALSA
`aconnect` cannot filter by message type, so those last two routes carry all
MIDI in each direction, not only CCs or clock and transport. The Python TR-6S
bridge receives control messages from the E16, Tonverk, and Monolit, and sends
DT1 SysEx.

~~~mermaid
flowchart LR
    subgraph CONTROLLERS["Performance controllers"]
        KEYBOARD["MIDI keyboard"]
        MONOLIT["Lightreft Monolit"]
        E16["Oxi E16"]
        GAMEPAD["Gamepad / Wii controller"]
    end

    TONVERK["Tonverk<br/>brain and master clock"]
    TR6S["Roland TR-6S"]

    subgraph EURO_CONTROL["Eurorack control"]
        UMIDI["Intellijel MIDI 1U<br/>Euro 1"]
        EURO1_VOICE["Euro 1<br/>Atlantix voice"]
        SEALEGS_CLOCK["Sealegs<br/>syncable LFO"]
        KENTON["Kenton Pro Solo MkII"]
        EZE_CONTROL["Euro 2<br/>Ezeptocore"]

        UMIDI -->|"pitch / gate · MIDI Ch 1"| EURO1_VOICE
        UMIDI -->|"CC and mod CC1 to CV"| EURO1_VOICE
        UMIDI -->|clock| SEALEGS_CLOCK
        UMIDI -->|"reset from transport start · verify"| EZE_CONTROL
        KENTON -->|"Aux 1 clock CV · PPQN configurable"| EZE_CONTROL
    end

    subgraph PI["Raspberry Pi"]
        PI_USB["USB MIDI device connections"]
        ALSA_ROUTER["ALSA sequencer router<br/>polling service"]
        PYTHON_BRIDGE["Python tr6s-sysex service<br/>CC / NRPN / note → DT1 SysEx"]
        CHATAIGNE["Chataigne · proposed"]
        VISUALS["HTML / JavaScript visuals"]
        LIGHTING["Lighting / LED control · proposed"]
        HDMI["HDMI screen / projector"]

        PI_USB --> ALSA_ROUTER
        PI_USB --> PYTHON_BRIDGE
        PI_USB -.->|"browser input · verify"| VISUALS
        PI_USB -.->|"optional future input"| CHATAIGNE
        CHATAIGNE -.->|"MIDI / lighting messages"| LIGHTING
        CHATAIGNE -.->|"control bridge · protocol TBD"| VISUALS
        VISUALS --> HDMI
    end

    KEYBOARD -.->|"input route · verify"| TONVERK
    MONOLIT -.->|"TRS MIDI in · verify"| E16
    MONOLIT <-->|"USB MIDI"| PI_USB
    MONOLIT -->|"MIDI"| TONVERK
    TONVERK -->|"clock and transport"| MONOLIT

    TONVERK <-->|"USB MIDI"| PI_USB
    E16 <-->|"USB MIDI"| PI_USB
    TR6S <-->|"USB MIDI"| PI_USB
    E16 -->|"TRS-A MIDI"| KENTON
    KENTON -->|"MIDI THRU"| UMIDI

    ALSA_ROUTER -->|"Tonverk clock, transport, and MIDI"| TR6S
    ALSA_ROUTER -->|"USB control sources"| PYTHON_BRIDGE
    PYTHON_BRIDGE -->|"DT1 SysEx · USB MIDI 1"| TR6S
    GAMEPAD -.->|"keyboard / mouse / gamepad events"| CHATAIGNE
~~~

The [class-compliant Pi router](https://github.com/LeaveTheCapital/pimidi/blob/main/router-class-compliant.sh)
maintains Tonverk → E16, Tonverk → TR-6S, Tonverk → Monolit, E16 → Tonverk,
E16 → TR-6S, and Monolit → Tonverk subscriptions. The Tonverk → Monolit
route is for clock and transport, but `aconnect` cannot filter by message
type, so it carries all Tonverk MIDI. The [Python TR-6S service](https://github.com/LeaveTheCapital/pimidi/tree/main/tr6s_sysex)
translates selected MIDI CC, NRPN, and note messages to Roland DT1 SysEx.
It subscribes the E16, Tonverk, and Monolit as control sources itself.
Its [parameter map](https://github.com/LeaveTheCapital/pimidi/blob/main/tr6s-parameter-map.tsv)
and [hardware test plan](https://github.com/LeaveTheCapital/pimidi/blob/main/test-plan.md)
live in the Pi repository.

## Device roles and current assignments

| Device | Current or intended role |
| --- | --- |
| Tonverk | Central musical brain and master clock; connected to the Pi by USB MIDI and audio |
| Oxi E16 | Performance controller; connected to the Pi by USB MIDI and to the Kenton by TRS-A MIDI, and sends controls consumed by the Pi Python bridge. Whether it still also receives the Monolit on TRS MIDI is unconfirmed |
| Roland TR-6S | Drum machine connected to the Pi by USB; receives direct routed MIDI and Python bridge SysEx |
| Raspberry Pi | Hosts the ALSA polling router and Python TR-6S bridge |
| Kenton Pro Solo MkII | Receives E16 TRS-A MIDI, passes MIDI THRU to Intellijel MIDI 1U, and supplies clock CV to Euro 2 |
| Intellijel MIDI 1U | Converts Kenton MIDI THRU input to pitch, gate, clock, modulation, and reset signals |
| Euro 1 | Atlantix through Sealegs into Bestie |
| Euro 2 | Ezeptocore through mixer, Ikarie, and FX Aid into Bestie |
| Bastl Bestie | Performance submixer for both Eurorack voices and feedback effect |
| Zoom L6 | Main mixer, vocal input, stereo returns from Bestie and Tonverk; possible future Pi audio interface |
| Lightreft Monolit | Performance controller connected to the Pi by USB MIDI; the router sends its MIDI to the Tonverk and the Python TR-6S bridge, and sends Tonverk clock and transport to it. Whether it is still also plugged into the E16 TRS MIDI input is unconfirmed |
| MIDI keyboard | Route to Tonverk needs verification against the rig |
| Intech Studio Knot | Optional USB MIDI host and TRS-A routing utility |

## Decisions and verification still needed

1. Confirm whether the Monolit is still also connected to the E16 TRS MIDI input. USB routing and live ALSA subscriptions were checked with the Tonverk, E16, TR-6S, and Monolit connected.
2. Confirm the MIDI keyboard's physical route to Tonverk.
3. Test whether transport start through Intellijel MIDI 1U produces the intended Ezeptocore reset CV.
4. Record Kenton clock division and whether the described clock CV output is Aux 1.
5. Confirm Zoom L6 USB audio capabilities in the intended Pi mode.
6. Test [song transitions](tonverk-tr6s-song-pattern-sync.md) across Tonverk, the TR-6S, and the offline browser.
7. Decide whether Chataigne, lighting, or a browser bridge is needed for the performance.
8. Design repeatable gain control for Bestie feedback and the L6 vocal effects loop.
