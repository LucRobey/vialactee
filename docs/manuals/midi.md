# MIDI: telling a lighting console the beat

Vialactée can send one MIDI note on each beat to a lighting console, and the MIDI clock (24 ticks per beat) if the console follows it.

## Use

1. Plug the USB-MIDI cable: its OUT goes to the MIDI IN of the console.
2. See the ports of the computer:

       python -m midi_out --list

3. Start the app with a part of the port's name, with or without the clock:

       python Main.py --live aux --midi "USB MIDI"
       python Main.py --live aux --midi "USB MIDI" --midi-clock

The port is off unless you name one. `Microsoft GS Wavetable Synth` is not a cable: it plays the notes in the speakers.

To keep the settings, put them in `config/app_config.json`:

| Key in `"midi"` | Default | Meaning |
|---|---|---|
| `port` | none | Part of the port's name. Empty: no MIDI |
| `channel` | `1` | 1 to 16 |
| `note` | `60` | 0 to 127 (60 is C4, or C3 on some consoles) |
| `clock` | `false` | Send the MIDI clock too |
| `console_latency` | `0.0` | Seconds between a note and the console's light. The note leaves that much earlier |

## What the console receives

- **Note:** on at the instant the room hears the beat, off 0.05 s later. None during a silence.
- **Clock:** Start on the first beat, Stop when the music stops. When the tempo changes, the ticks catch up without ever jumping.
- **After a crash:** the note that was playing is ended at once. When the MIDI program starts it also sends "all notes off".
- **Cable out:** the app goes on, and tries again every 5 seconds.

## How it works

`connectors/Midi_beat.py` tells a separate small program, `midi_out/`, the instant of the next beat each time the guess changes (`listener.on_tick`). That program alone holds the port and the timing, so a busy app does not make the ticks irregular, and it ends the note when the app dies. On Windows it needs nothing installed; elsewhere it needs `python-rtmidi`.

If the whole computer stops, or both programs are killed at the same instant in the 0.05 s of a note, the note stays on until the app starts again.

## Test

    python tools/midi_trial.py

Three songs and a hard cut, received by another program on the same computer, then 5 crashes in the middle of a note. It takes about 90 seconds, is silent, and writes `midi_result.html`.
