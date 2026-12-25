# [2026-12-24] The simple page

> **Date:** 2026-12-24  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** One simple page on a phone to run the light, which still works when the app is stuck.  
> **Status:** IN PROGRESS (the owner's own test on a phone is left)  
> **Commits:** on branch `claude/project-thread-vxrps0` (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

Task 11 of the January plan. Its test: the owner alone does 5 actions, each in less than 10 s, and when the lamp cable is out the page says so in 10 s.

## 2. Changes Made

* **[NEW]** `light_guard/page.html`, `page.py`, `pin.py`: the page and its PIN. `app_link.py`: questions to the app. `answers.py`: is the controller there (ArtPoll).
* **[NEW]** [`connectors/Light_Guard_Link.py`](../connectors/Light_Guard_Link.py): the app's side, started by [`Main.py`](../Main.py) with `--light-guard`.
* **[MODIFY]** `light_guard/__main__.py`, `artnet.py`, `settings.py` (`page_port`): the few lines that join them.
* **[MODIFY]** `Listener.tap_status()`, and an optional press time `at` in `live_deck/tap_beat`.
* Manual: [`docs/manuals/light_guard.md`](../docs/manuals/light_guard.md).

## 3. Verification & Testing

* `tests/test_simple_page.py`, and the whole suite: results are given to the owner with the pull request.
* The real app, Light Guard and the fake controller on Linux, driven by a script on an iPhone-sized Chromium, with a song given to the app as live sound: every button, silence, controller stopped (said after 4.6 and 7.0 s), app frozen, Light Guard frozen. Not tried on a real phone, on Wi-Fi or on Windows.

## 4. Architecture Decisions & Trade-offs

* UDP on this computer instead of the web app's `/ws`: Light Guard needs no extra package, and the web server without a PIN stays off.
* Buttons send the wanted state, not "the other way round", so two phones cannot undo each other.
* Wrong PINs are counted for everybody together (10, then 60 s): 4 digits would otherwise be guessed quickly. Phones already in are not slowed.

## 5. Pitfalls & Lessons Learned

* Up to Python 3.12 (the owner's PC), `future.cancel()` does not stop a question that waits for a stuck loop: it ran late. The question now checks its own age. Python 3.13 hid this.
* Art-Net only tells that the controller is there. A strip unplugged from it is not seen.

## 6. Open Items & Next Steps

* [ ] The owner's 5 actions on a phone.
* [ ] Use `listener.sound_heard` of task 8: the link reads it as soon as it exists.
