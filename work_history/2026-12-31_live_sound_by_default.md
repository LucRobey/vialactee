# [2026-12-31] Live Sound by Default

> **Date:** 2026-12-31  
> **Session ID:** session_017gQnkh3HwBAuaCWk6pA15q  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** The program, the tools and the documents take live sound, with no look-ahead, as the normal case; the 5 s look-ahead stays as an option.  
> **Status:** COMPLETED  
> **Commits:** see the pull request (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* luc, 2026-12-30: "We want the system to run live, so we will never have this five-second look ahead. Or, we cannot fully delete it because maybe when we run it in bars, we might still do that. [...] So by default, we consider that there is no look ahead."
* The analyzer could already run live. The 5 s remained because the configuration started with the preset `spotify`, and because every fallback value was 5.0.

---

## 2. Changes Made

### Program
* **[MODIFY]** `config/app_config.json`, `config/Configuration_manager.py`: the default preset is `mic` (`DEFAULT_AUDIO_PRESET`). `spotify`, `spotify_aux` and `aux` still give 5 s, now also when the sound devices cannot be listed. `resolve_audio_config(..., plays_file=True)`: a song file keeps its output and that output's delay under `mic`, `live_aux` and `live_usb`.
* **[MODIFY]** `Main.py`: says whether a file is played before the preset is resolved.
* **[MODIFY]** `music/`, `core/TransitionBridge.py`, `transitions/`, `connectors/`: the fallback look-ahead is 0.0 instead of 5.0.
* **[MODIFY]** `connectors/Local_AudioFile.py`: with no look-ahead, the preparation of the analyzer read the 5 s *after* the position, and each window was centred on the sound heard now, so it held 46 ms of future. It now reads the 5 s before, the window ends at the sound heard now, and its age is given in `dynamic_audio_latency`. Nothing changes with 5 s.

### Tools
* **[MODIFY]** `tools/listener_config.py`: `build_listener_infos(..., lookahead_seconds=0.0)`. Mode Studio, Music Studio (`--lookahead 5` for the option), the choreography probe and the flash trial are live, with the same correction of the window.
* The scoreboard and the live trials set their look-ahead themselves: unchanged. The old scripts in `research/scoreboard/runs/` that took the default of `build_listener_infos()` would now run live.

### Documents
* **[MODIFY]** README, AXIOM-05 (live is the default case; no formula or bound changes), AXIOM-08 and the indexes, the architecture pages, the contracts, the configuration reference, the manuals, the skills `vialactee-project` and `vialactee-researcher`.

---

## 3. Verification & Testing

* `python -m pytest -q` (tests and research/tests): 1,527 passed, none failed (run in four parts at once, 59 s).
* Palladium and Nightcall, 100 s from 0:20, through `Local_AudioFile` with a simulated clock: the same number of beats live and with 5 s (188 and 145).
* Not checked: a real microphone, a real speaker, the lamps.

---

## 4. Architecture Decisions & Trade-offs

* **`mic` and not `live_computer`:** it is the only live preset that works on every computer without a cable or a setting, and it hears a band. `live_computer` hears only what a Windows computer plays.
* **What live sound loses:** `BUILDUP`, `DROP_IMPACT`, `drop_countdown` and the slots `drop` and `buildup` need the look-ahead. On the two songs above, one build-up and one drop each with 5 s, none live. The transitions and the mood colours tied to them do not play.

---

## 5. Pitfalls & Lessons Learned

* A tool that sets `fakeDelay` to 0 but centres its window on the current sample still hears 46 ms of future (`step_listener`). Take off `window_lag(listener)`.

---

## 6. Open Items & Next Steps

* [ ] The scoreboard still grades with 5 s: move it to live sound and grade everything again.
* [ ] A drop heard live: a detector that uses only the past.
* [ ] `led_latency` is 0 in the configuration: measure it, or the lights come that much late.
