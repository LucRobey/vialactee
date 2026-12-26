# [2026-12-26] The Patch page

> **Date:** 2026-12-26  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Choose the controller and the LEDs on the phone, without editing a file.  
> **Status:** IN PROGRESS (waits for a real controller and strip)  
> **Commits:** on branch `claude/project-thread-zxwp20` (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

Part of task 12 of the January plan. The owner asked to choose the LEDs and the controller in the app. The company may use a MADRIX NEBULA (not confirmed). The LED chip and what happens without signal can only be set on the controller's own page.

## 2. Changes Made

* **[NEW]** `light_guard/patch.html`, `patch_desk.py`, `lamp_patch.py`, `patch_lists.py`, `patch_check.py`, `search.py`, `connection.py`. `shared.css` and `shared.js` come out of `page.html`.
* **[FIX]** Each output can have its own first universe. Before, output 2 followed output 1 at once, but a NEBULA gives universes 5 to 8 to its second port, so output 2 would have shown the wrong light.
* **[MODIFY]** Light Guard can change the controller, the lamps and the colour order while the light goes on.
* **[NEW]** `tools/simulated_strips.py` (to try the page without lamps) and `tools/patch_trial.py`.
* Manual: [`docs/manuals/light_guard.md`](../docs/manuals/light_guard.md), part "The Patch page".

## 3. Verification & Testing

* `python tools/patch_trial.py`, `python -m pytest -q`, and the page itself in a phone-sized browser on simulated strips: results are given to the owner with the pull request.

## 4. Architecture Decisions & Trade-offs

* The colour order is found from what a person sees, so it is right even if the controller also changes it.
* The first try of a patch is never written on the disk. A stop or a lost phone goes back to the old one.
* The choice is in `config/patch.json`, outside git, because it belongs to one computer.
* `light_guard.json` names the fake controller, and `--no-patch` makes the trials ignore the saved patch: a trial must never reach real lamps.
* The list of colour orders is only a starting point; it was not checked on real LEDs.

## 5. Open Items & Next Steps

* [x] The owner set up the simulated NEBULA from a phone on 2026-12-26, on Windows: "everything worked perfectly fine". `tools/patch_trial.py` also passes on that computer (18 of 18).
* [ ] A real NEBULA and strip: 30 minutes, then the cable is pulled. Is its universe 1 our 1 or our 0? Its manual does not say.
* [ ] Search on Windows with several network cards.
