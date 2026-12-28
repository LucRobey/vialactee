# [2026-12-29] The Device Manager page: sound in, light out

> **Date:** 2026-12-29  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** One page of the full app to see and choose the sound input, the LED controller and the LEDs.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-4bts5k`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner could not find these choices. The sound input was at the bottom of the Music Analyser page, and the Patch page had no button in the full app.
* The owner accepted a mock-up and its 8 tests first. "Device Manager" is the word of MADRIX.

## 2. Changes Made

* **[NEW]** `app/pages/devices.js`, `devices_input.js`, `devices_output.js`, `devices_check.js`, `app/sound.js`, `app/devices.css`.
* **[DELETE]** `light_guard/patch.html`: `/patch` leads to the new page. `patch_desk.py`, the search, the check and `config/patch.json` stay.
* **[MODIFY]** `app/pages/music.js`: only says which input is used, with **Change**. The delay correction stays there.
* **[MODIFY]** `light_guard/patch_lists.py`: "Simulated lamps, no controller".
* **[MODIFY]** `tools/try_app.py`: opens with the controller that was chosen. Before, it refused to start with a real one.
* **[NEW]** `tools/devices_trial.py`, `tests/test_try_app.py`.

## 3. Verification & Testing

* `python tools/devices_trial.py`: living room 10 of 10, invented chandelier 13 of 13, on Linux with the simulated NEBULA.
* `patch_trial`, `chandelier_trial --quick` (16 of 16) and `app_trial` (19 of 19) pass. `music_trial`: 11 of 12, then 12 of 12 with the same code. The miss was the song Sugar, which varies from run to run (known since 2026-12-28).
* Full automatic tests: 1,756 passed.
* Not tested here: "What this computer plays" (Windows only), a real phone, a real controller.

## 4. Architecture Decisions & Trade-offs

* **The two halves know nothing of each other:** the light can be repaired while the engine is stopped.
* **Only the screen that does a check keeps it alive.** Before, any open Patch page did, and opening a second one ended the check of the first.

## 5. Pitfalls & Lessons Learned

* Two trials can run at once on Linux, each in its own network and process namespace.
