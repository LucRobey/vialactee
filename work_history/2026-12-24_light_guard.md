# [2026-12-24] Light Guard

> **Date:** 2026-12-24  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** A separate small program is the only one that sends light, so a stuck or dead app never leaves the lamps alone.  
> **Status:** IN PROGRESS (waits for the owner's yes before it joins `january`)  
> **Commits:** on branch `claude/project-thread-ozcmto` (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

Task 3 of the January plan. Its test: Blackout puts everything at zero in 0.1 s even with a stuck effect, and when the app dies the light never has a gap longer than 0.2 s.

## 2. Changes Made

* **[NEW]** `light_guard/`: the program. `pictures.py` (app to Light Guard), `light.py` (what the lamps show), `artnet.py`, `settings.py`, `keyboard.py`, `__main__.py`. Manual: [`docs/manuals/light_guard.md`](../docs/manuals/light_guard.md).
* **[NEW]** [`hardware/Light_Guard_Sender.py`](../hardware/Light_Guard_Sender.py): the engine's side. All strips share one picture.
* **[MODIFY]** [`hardware/HardwareFactory.py`](../hardware/HardwareFactory.py), [`hardware/Udp_Sender.py`](../hardware/Udp_Sender.py): mode `light_guard`; the panel launch and the pixel sending are now functions of their own, unchanged. [`Main.py`](../Main.py): option `--light-guard`.
* **[NEW]** [`tools/light_guard_trial.py`](../tools/light_guard_trial.py): plays the agreed test with real programs and writes the result page.

## 3. Verification & Testing

* `python tools/light_guard_trial.py` and `python -m pytest -q`: results are given to the owner with the pull request.
* The owner's Windows PC, fake controller only: the trial passed twice (Blackout 0.028 s, gap 0.040 s at worst), 113 tests of this area passed, and the keys worked in a real console window. The real app was not run there.
* The real `Main.py --mode Rainbow` was also played and killed under Light Guard on Linux (silent sound output): 10,395 messages accepted, 0 refused, 0 remarks, then plain light.

## 4. Architecture Decisions & Trade-offs

* The app is "gone" when no complete picture came for 2 s, which is also the time the picture is held. The same 2 s decide when a restarted app may take over.
* Everything that changes the source fades. Only Blackout is instant.
* The local address `127.0.0.1:9010` is also the lock against a second Light Guard.
* Parts of 390 lamps, not 400, keep messages under the 1,202 bytes of AXIOM-04 with a longer header.

## 5. Pitfalls & Lessons Learned

* A click in a Windows console can start a text selection that takes the next key, which could be Blackout. Light Guard turns this off as a precaution: a simulated click did not lose the key, with or without it.
* Without a sound output the engine plays dark, so test the real app on a PC with sound.

## 6. Open Items & Next Steps

* [ ] The owner's yes.
* [ ] Tasks 6 (real lamps), 7 (restart) and 9 (flash limit) build on it.
