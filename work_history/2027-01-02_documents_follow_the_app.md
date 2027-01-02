# [2027-01-02] The documents follow the app

> **Date:** 2027-01-02  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Correct the six points found when the owner asked if the documentation is up to date.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-u3uu01`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

The detailed documents described the new app, but the front pages did not present it. Documents only: no program changed.

## 2. Changes Made

* **The app on the front pages:** `README.md`, `docs/README.md`, `docs/architecture/system_overview.md`, `.agents/AGENT.md` and the project skill present `app/` and `try_the_app.bat`. `docs/manuals/light_guard.md` says how to open it.
* **The old web page:** its two manuals say at the top that it is off by default and replaced.
* **Sound input:** the README starts with the sound of the computer or a cable. `"mic"` is still the value in `config/app_config.json`, and the README says so.
* **Transitions:** 30 to choose from, of which 19 come up by themselves. 5 more names are used only by the program.
* **Time for each picture:** 23.5 ms in total, as in AXIOM-01, in the README, the overview and the agent page.
* **`work_history/README.md`:** 10 notes were missing from the table.

## 3. Verification & Testing

* `python -m pytest -q tests/governance`, and a check that every link of the changed documents leads to a file.

## 6. Open Items & Next Steps

* [ ] The long technical documents were not read sentence by sentence.
