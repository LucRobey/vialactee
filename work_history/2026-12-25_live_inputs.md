# Live sound from the computer, the aux input or a USB input

**Date:** 2026-12-25
**Asked by luc (2026-12-24):** "there won't be a microphone, the audio in will be via the computer or aux or usb"; then "Yes, all three" to choosing the input by name, with a new library for the computer's own sound.

## 1. What changed

* **[NEW]** `connectors/Computer_sound.py`: what Windows plays, recorded with no delay (WASAPI loopback through `PyAudioWPatch`), resampled to 44,100 Hz; sends silence while nothing plays.
* **[MODIFY]** `connectors/Local_Microphone.py`: `_open_stream()` finds the live input again by name at each opening; `live_input_latency`; with no look-ahead the age of the sound counts from the end of the block.
* **[MODIFY]** `config/Configuration_manager.py`: presets `live_computer`, `live_aux`, `live_usb`; `find_live_input`. `Main.py`: `--live`, `--live-name`. `requirements.txt`: `PyAudioWPatch` on Windows.
* **[NEW]** `research/scoreboard/live_input.py`, `tests/test_live_inputs.py`.

## 2. Results

On luc's Windows PC, silently through the virtual cable, 60 s of each of the 20 known songs (`runs/live_input/`), one constant shift taken out:

| Input | Average | Same excerpts from the files | Shift left | `live_input_latency` used |
|---|---|---|---|---|
| computer | 90.2 | 90.6 | -5 ms (files -5) | 0.13 |
| usb (recording side of the cable; `aux` is the same road) | 87.0 | 90.6 | -15 ms (files -5) | 0.11 |

* Pass mark proposed (at most 5 points under the files): met by both. Songs under 65: 0 and 1 (Come Together, 63 from the file).
* The two latencies hold for that cable and that way of playing only: they are not values to ship.
* An absent USB input: the program keeps running at 29 FPS and the log lists the inputs.
* Computer input, music stopped for 10 s and started again (2 songs): the analyzer keeps its 60 ticks per second, no beat from 3 s on, beats back 0.4 s and 1.2 s after the restart.
* All tests: 1204 passed (Linux).

## 3. Decisions

* An absent aux or USB input is an error, never replaced by the default input: that is often the room's microphone.
* `sounddevice` stays for every other road; it has no loopback.
* The presets with 5 s of delay are unchanged, also in how they count the age of the sound: `output_latency_by_device` was adjusted by ear with it.

## 4. Pitfalls

* Windows' times cannot be trusted: through the virtual cable the first sample of a block was said to be 6 ms old, or -12 ms. The same recording road shifted from 105 to 347 ms with the way the music was played (MME, DirectSound, WASAPI). So a test on one computer proves that the beats are right and steady, not that the light is on time.

## 5. Open

* [ ] Slow-motion video of a lamp and the speaker, for each input used: gives `live_input_latency` and `led_latency` together.
* [ ] Real aux and USB inputs: none was connected; they were tested through the virtual cable only.
* [ ] With no music at all, the program started on the PC detected 3 song changes in 17 s and made 2 transitions. Cause not looked for here (task 8, no sound).
