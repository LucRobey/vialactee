# [2026-12-27] Rehearsal of the failure evening, without lamps

> **Date:** 2026-12-27  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Cause every failure of the January plan that needs no lamp, twice, and check what the light does.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-abaaeu` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

The company confirmed 25 January. The failure evening with a real strip is planned for 17 January; this finds faults of the programs earlier.

## 2. Changes Made

* **[NEW]** [`tools/rehearsal.py`](../tools/rehearsal.py), [`tools/rehearsal_hooks.py`](../tools/rehearsal_hooks.py): the test. The app is not changed: it works on a copy.
* **[MODIFY]** [`docs/manuals/light_guard.md`](../docs/manuals/light_guard.md): how to run it.

## 3. Verification & Testing

On the owner's Windows PC, 2026-12-26: failure evening 146 of 146 checks, 3-minute show 51 of 51.

| Failure | Back to the show (two rounds) | Limit |
|---|---|---|
| App killed | 2.3 s, 2.4 s | 10 s |
| Effect that never ends | 4.1 s, 3.4 s | 10 s |
| Light Guard killed | 4.1 s, 3.0 s | 10 s |
| Sound paused or unplugged | 1.1 to 3.0 s | 5 s |
| Network cable or controller | 0.1 to 0.4 s | 2 s |

## 4. Architecture Decisions & Trade-offs

* The music comes from a simulated USB input: the live road that January will use, but silent.
* The first round simulates a controller that keeps the last picture without signal, the second one that goes dark. The NEBULA's own first setting is not known.

## 5. Open Items & Next Steps

* [ ] The 4-hour show on the owner's PC.
* [ ] The same failures with a real NEBULA and strip. A pulled real cable also makes Windows report an error, which is not simulated here.
