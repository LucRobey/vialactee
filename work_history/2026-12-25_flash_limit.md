# [2026-12-25] Flash limit

> **Date:** 2026-12-25  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Light Guard never shows more than 3 flashes in any second on the whole picture.  
> **Status:** COMPLETED (merged with the owner's yes)  
> **Commits:** on branch `claude/project-thread-41c4y4` (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

Task 9 of the January plan. Its test: each allowed effect at full brightness on 20 songs, on the fake controller only, never more than 3 per second on the whole picture in any second, with the number of each strip shown too.

## 2. Changes Made

* **[NEW]** [`light_guard/flash_limit.py`](../light_guard/flash_limit.py): the limit. [`light_guard/light.py`](../light_guard/light.py): it is the last step, after Blackout.
* **[NEW]** [`tools/flash_trial.py`](../tools/flash_trial.py): counts every effect on 20 songs, with and without the limit. `tests/test_flash_limit.py`.
* Manual: [`docs/manuals/light_guard.md`](../docs/manuals/light_guard.md), part "Flash limit".
* **[NEW]** Two Storage Places for the January test day in [`config/storage_places.json`](../config/storage_places.json), agreed by the owner: `Test Day` (11 effects) and `Test Day Room` (14 room effects). Together they hold every effect except Spectral Avalanche, Concentric Radial Ripple, Extending Waves and Shining Stars, which lose the most light to the limit. Two places, because one place cannot mix room effects with the others.

## 3. Verification & Testing

* `python tools/flash_trial.py` and `python -m pytest -q`: results are given to the owner with the pull request.

## 4. Architecture Decisions & Trade-offs

* When 3 flashes are used up, the next rise is held back and falls are always allowed. The limit can only take light away, so it cannot add a flash, and Blackout stays immediate.
* Two counts on what is really shown: the average of all the lamps, and each lamp. Strips that flash one after the other fool the second, and a moving pattern with a steady average fools the first.
* A fifth of the lamps may pass 3 together. Limiting every lamp would damage every effect that runs along the strips, although only a small part of the picture changes at a time.
* The threshold follows the brightness in use: a dimmed strobe is still a strobe.
* A run of light counts as long as it still moved in the last second. The first count on 20 songs found 4 flashes in Spectral Avalanche and Construction: a change was noted too early, or a rise in two steps was seen as one.
* The window is 1.05 s, because messages reach the controller a few milliseconds early or late. So a regular strobe of exactly 3 per second is held back a little.

## 5. Open Items & Next Steps

* [ ] The limit counts on the light sent, not on the light seen: the shape of the lamps and the view of the public are not known.
* [ ] The brightness limit stays at 30% until the owner raises it.
