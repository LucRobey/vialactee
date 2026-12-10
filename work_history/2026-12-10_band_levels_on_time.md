# [2026-12-10] The band levels and the kick reach the lights on time

> **Date:** 2026-12-10  
> **Session ID:** desktop session (state of the music analysis)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Remove the one-tick (17 ms) delay of `band_bass`, `band_mid`, `band_high` and `kick`.  
> **Status:** COMPLETED  
> **Commits:** one, on main, pushed (the owner asked for it)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Known since 2026-11-29 and waiting in `research/OWNER_QUESTIONS.md`. The owner (2026-12-10): "Yes, start the fix".
* The delay line released an entry once it was at least the look-ahead old. Rounding of the clock makes 300 ticks a hair
  less than 5 s, so it waited for the 301st. With uneven ticks the same rule is half a tick late on average.

## 2. Changes Made

* **[MODIFY]** [`music/BandKickSignals.py`](../music/BandKickSignals.py): an entry is released from look-ahead minus half
  a tick (the rule of `BrightnessSignal.py`). `kick` shares the delay line; `kick_present` follows the same instant.
* **[MODIFY]** [`tests/test_band_kick_signals.py`](../tests/test_band_kick_signals.py): two tests, both failed before the fix.
* **[MODIFY]** [`research/tests/test_candidate_kick_decay.py`](../research/tests/test_candidate_kick_decay.py): the counted
  window ended exactly on a kick (tick 750, now 749); it ends at 12.4 s. The same 12 kicks are found before and after.
* **[MODIFY]** scoreboard, `STATUS.md`, `audio_pipeline.md`, `music_analyzer_contract.md`, the DSP skill; the answered question removed from `OWNER_QUESTIONS.md`.

## 3. Verification & Testing

* Scoreboard, 20 songs, before -> after: `band_bass` 80.0 -> 82.8, `band_mid` 85.8 -> 88.6, `band_high` 90.1 -> 93.4
  (all 20 songs up on each); `kick` 84.4 -> 84.5, typically 21 -> 4 ms late (Sugar loses 0.9); `kick_present`
  91.98 -> 91.91. No other signal moved.
* `.venv/Scripts/python.exe -m pytest -q`: 983 passed.

## 4. Open Items & Next Steps

* [ ] Not measured on the installation with live sound, nor on the Raspberry Pi.
