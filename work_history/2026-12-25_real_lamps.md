# [2026-12-25] Real lamps by Art-Net

> **Date:** 2026-12-25  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Light Guard can feed any ready-made Art-Net controller, and one key shows if the lamps are connected right.  
> **Status:** IN PROGRESS (waits for a controller, a strip and the owner's yes)  
> **Commits:** on branch `claude/project-thread-41c4y4` (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

Task 6 of the January plan. Its test: red, green, blue, then one light that walks along the strip, right colour, right place, 30 minutes with no freeze, and the fake controller checks all 1,304 LEDs. There is no controller or strip yet, so only the fake controller part is done.

## 2. Changes Made

* **[NEW]** [`light_guard/wiring.py`](../light_guard/wiring.py): the only place that knows the number of connected lamps, the colour order (RGB or RGBW) and the universes.
* **[NEW]** [`light_guard/lamp_test.py`](../light_guard/lamp_test.py) and key `T`: the lamp test.
* **[MODIFY]** `light_guard/artnet.py`: universes of 170 RGB or 128 RGBW lamps, ArtSync if asked. `config/light_guard.json`: `connected_lamps`, `colour_order`, `sync_to`.
* **[NEW]** [`tools/lamp_test_trial.py`](../tools/lamp_test_trial.py): plays the lamp test on the fake controller and writes the result page.
* Manual: [`docs/manuals/light_guard.md`](../docs/manuals/light_guard.md), part "Real lamps".

## 3. Verification & Testing

* `python tools/lamp_test_trial.py` (30 minutes) and `python -m pytest -q`: results are given to the owner with the pull request.

## 4. Architecture Decisions & Trade-offs

* The lamps that are not connected are left out before everything else. So the lamp test walks only on real lamps, and the flash limit (task 9) will count only them.
* `first_universe` may now be 0, which was refused before: many controllers start there. The fake controller remarks on it, as the specification advises against it.
* White lamps: the part that red, green and blue share goes to the white LED, so a lamp is never brighter than asked.
* The address for ArtSync is written by hand. The computer cannot guess it safely when it has several network cards.

## 5. Open Items & Next Steps

* [ ] The same test on a real strip, 30 minutes, and what the controller does when the cable is pulled.
* [ ] The lamps of the lighting company (task 12), maybe with one colour order per output.
