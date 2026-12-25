# [2026-12-25] Automatic restart

> **Date:** 2026-12-25  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** When the app stops or an effect is stuck, Light Guard starts the app again with the same show, without the stuck effect.  
> **Status:** COMPLETED (merged with the owner's yes)  
> **Commits:** on branch `claude/project-thread-41c4y4` (pushed: yes)  
> **Skills Used:** `vialactee-project`  
> **Skill Friction:** none

---

## 1. Context & Motivation

Task 7 of the January plan. Its test: kill the app 20 times with a pause between, back in 10 s 20 times out of 20; an effect that never ends; after 3 crashes close together, plain light until the restart key.

Two findings on the owner's PC with the merged step 2: a killed app left its panel open, which kept port 9003 and broke the next panel; and an effect that blocks for 6 s was never left out, because the app had not died.

## 2. Changes Made

* **[NEW]** [`light_guard/app_keeper.py`](../light_guard/app_keeper.py): starts the app, sees that it stopped or sends no picture for 2 s, starts it again, gives up after 3 stops in 5 minutes. Key `R`.
* **[NEW]** [`light_guard/process_tree.py`](../light_guard/process_tree.py): kills the app with all that it opened (a job on Windows, a process group on Linux).
* **[NEW]** [`light_guard/show_memory.py`](../light_guard/show_memory.py), [`light_guard/keys_memory.py`](../light_guard/keys_memory.py), [`core/ShowKeeper.py`](../core/ShowKeeper.py): what is saved, and how it comes back.
* **[MODIFY]** [`core/EffectGuard.py`](../core/EffectGuard.py): tells which effect is working. `Main.py`: option `--show-memory`, added by Light Guard.
* **[NEW]** [`start_show.bat`](../start_show.bat): starts Light Guard again on Windows.
* **[NEW]** [`tools/restart_trial.py`](../tools/restart_trial.py), `tests/test_app_restart.py`.

## 3. Verification & Testing

* `python tools/restart_trial.py` and `python -m pytest -q`: results are given to the owner with the pull request.

## 4. Architecture Decisions & Trade-offs

* "Stuck" means no picture for 2 s, not "the process died". An app that is still loading has 30 s.
* The name of the running effect is in a file mapped in memory: a write costs about a microsecond, and it survives a killed process. A message or a thread inside the app would not work when an effect holds the whole interpreter.
* Only an effect that was stuck is left out. When the app is killed from outside, the effect that was drawing is innocent.
* `start_show.bat` and not a Windows service: the keys need a window, and the Task Scheduler waits at least one minute before it starts a program again.
* The show is saved only when Light Guard started the app, so `python Main.py` alone behaves as before.

## 5. Open Items & Next Steps

* [x] The trial on the owner's Windows PC, 2026-12-25: passed. It found two faults, both repaired: `start_show.bat` took the wrong Python, and the effects changed 1.4 s after a restart (false drop at the first sound, now ignored for 10 s).
* [ ] The simple page (task 11) can show the restart status and offer the restart key.
