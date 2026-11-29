# 2026-11-29 Existing modes adapted to the heard kick

> **Date:** 2026-11-29
> **Session ID:** `fb927699-4db0-437f-9e2f-c5f27c2f44f4`
> **Agent / Model:** Claude Sonnet 5.5
> **Primary Goal:** Adapt the installed modes to the new analyzer signals where it brings something.
> **Status:** COMPLETED (not watched by the owner)
> **Commits:** `ff92a85` (pushed: yes)
> **Skills Used:** `vialactee-choreographer` (read for the gate and its rules)
> **Skill Friction:** none

---

## 1. Context & Motivation

* Owner's request: "adapt all our modes to the new signals in our audio analyser if you feel like it can bring something".
* The slots really measured today are `kick`, `kick_present`, `no_beat` and the three band levels. The bridged slots copy signals the modes already had. The 16-band spectrum is richer than three band levels, so no spectrum driver was replaced.

---

## 2. Changes Made

### Shared helper
* **[NEW]** [`utils/heard.py`](../utils/heard.py): one `Heard` per mode. Punch envelope on a heard kick (at least 0.34 s between punches), eased "kick away" and "no beat" states, `pulse()` that replaces `Mode.beat_pulse()`. With an empty `kick` slot every mode behaves as before.

### Modes
* **[MODIFY]** `Middle_bar`, `Power_bar`, `Hyper_strobe`, `Chromatic_chaser`, `Metronome`, `Impact_shockwave`, `Extending_waves`, `Horizon_scanning_blade`: see section 1.1 of [`modes_catalog.md`](../docs/reference/modes_catalog.md).
* **[MODIFY]** `Cast_mode_base`: slow timer while there is no beat. `Tableaux`, `Bar_clock`, `Construction`, `Flip_flop`, `Mosaic`, `Negative_space`: file header only.
* **Left alone:** Rainbow, Proportion Rainbow, Shining Stars; Monolithic Beat Blast, Concentric Radial Ripple, Architectural VU Equalizer, Spectral Avalanche (their "kick" twins exist and the owner has not compared them yet); the four twins.
* **Tried and removed:** Coloured Middle Wave, Bary Rainbow, Opposite Sides, Stalagmites (no measurable gain); a kick-only pillar cut in Negative Space (better in some passages, worse in others).

### Tests and docs
* **[NEW]** [`tests/test_heard.py`](../tests/test_heard.py).
* **[MODIFY]** [`tests/governance/test_music_signals_contract.py`](../tests/governance/test_music_signals_contract.py): a mode that reads the record through `utils.heard` or `Cast_mode_base` counts as a reader.
* **[MODIFY]** mode catalog (section 1.1), authoring guide, `vialactee-mode-creator`, global mode contract (cast clock), mode contract (what the `transient` mute covers).
* **[MODIFY]** choreography README (which installation modes rule 4 can judge), choreography work list (C13, C14: what was tried) and [`OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md) (seven installation modes over the flash limit).

---

## 3. Verification & Testing

* **Command**: `.venv/Scripts/python.exe -m pytest -q tests research/tests` → 849 passed, 5 deselected, 513 subtests passed.
* **Empty record**: the 18 modes that were touched at any point draw frames identical to their originals when `listener.signals` is absent.
* **Choreography lab gate** (`research/choreography/check_mode.py`, three passages; the committed gate records were not written). Worst number of large flashes in one second, original → adapted: Hyper Strobe 13.5 → 3.0, Middle Bar 3.5 → 3.0, Horizon 5.5 → 4.5, Construction 8.0 → 7.5; Flip-Flop 4.0, Bar Clock 4.0 and Negative Space 7.0 unchanged. **The last five still fail flash safety (limit 3), as their originals did.** No adapted mode went from pass to fail.
* **Rule 4 (tied to the music)**: Hyper Strobe, Middle Bar, Power Bar and Impact Shockwave pass. Chromatic Chaser, Metronome and Horizon fail it; their originals could not be tested by it.
* **Extending Waves**, on the installation's analyzer: red crests that start on a true kick 35% → 79% (counted by a scratch script, not by the gate).
* **Hardware / Simulator Check**: not run. Nothing was watched live or on the Pi.

---

## 4. Architecture Decisions & Trade-offs

* No part of the beat tracker's pulse is kept between two heard kicks: it added a flash in one passage (Power Bar, 3.5 per second). A kick the analyzer misses therefore gives no pump.
* Hyper Strobe, Middle Bar and Impact Shockwave are dimmer on average (Hyper Strobe much so: it no longer flashes all the time).
* The declared LEAD of each mode was not changed: it describes the fallback. With the signals filled, the kick punch comes through the transient channel, so muting a `beat` lead may no longer flatten the mode (the mute tests feed no signals and do not see it).

---

## 5. Pitfalls & Lessons Learned

* The live detector hears some kicks in pairs 0.1 s apart, and `kick_present` flickers on some passages. Any new reader needs spacing and easing (`utils/heard.py` does both).
* Re-striking every fixture when the kick returned, and counting every second beat in breaks, were removed from the cast base: the re-strike added flashes (Flip-Flop 4 → 5 per second) and half time showed no steady gain.

---

## 6. Open Items & Next Steps

* [ ] Owner watches the adapted modes.
* [ ] Flash safety of Flip-Flop, Bar Clock, Construction, Negative Space and Horizon Scanning Blade (older than this session).
