# [2026-12-24] Clean base

> **Date:** 2026-12-24  
> **Agent / Model:** Claude  
> **Primary Goal:** One common starting point for the January plan: Storage Places joined with main, every test passing on a fresh copy.  
> **Status:** IN PROGRESS (waits for the owner's yes before it joins main)  
> **Commits:** on branch `claude/project-thread-4bt98d` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

Task 1 of the January plan. On 23 December, 5 tests failed on a fresh Linux copy. On the owner's Windows PC only the first one fails; the other 4 need Linux to show.

## 2. Changes Made

* **Join:** `claude/project-thread-j7jld2` (Storage Places, AUTO layers, fake app) merged with main, no conflict.
* **Song lookup, a real bug:** [`connectors/Local_AudioFile.py`](../connectors/Local_AudioFile.py). When the current song came from another folder, the search by part of a name looked only in that folder. It now looks there first, then in the assets.
* **Tests that assumed the owner's PC:**
  * [`tests/test_coherence_loader.py`](../tests/test_coherence_loader.py): `c:/...` is not an absolute path on Linux.
  * [`tests/test_fake_esp32_and_fake_leds.py`](../tests/test_fake_esp32_and_fake_leds.py): `ctypes.windll` is replaced by a stand-in, so the Windows timer check runs everywhere; the control panel check now says that there is a screen.
* **Docs:** [`docs/README.md`](../docs/README.md) no longer links to the playground folder, which git ignores.

## 3. Verification & Testing

* A partial name ("pallad") added to the song test fails on Windows without the code fix and passes with it.
* No test skipped, removed or deselected. Full-suite results are given to the owner with the branch.

## 4. Architecture Decisions & Trade-offs

* The current folder keeps priority in the song search, so names found before are still found first.

## 5. Pitfalls & Lessons Learned

* Windows ignores letter case in file names, which hid the song bug.
* On Linux, `libportaudio2` must be installed or 4 test files fail while loading.

## 6. Open Items & Next Steps

* [ ] The owner's yes, then join main.
