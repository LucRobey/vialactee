# [2026-12-24] A broken effect cannot stop the show

> **Date:** 2026-12-24  
> **Agent / Model:** Claude  
> **Primary Goal:** Task 5 of the January plan: when an effect breaks, replace it with a safe one and go on.  
> **Status:** IN PROGRESS (waits for the owner's yes before it joins `january`)  
> **Commits:** on branch `claude/project-thread-6oten1` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

One failing effect stopped the whole program. Values above 255 wrapped around: 300 showed as 44.

## 2. Changes Made

* **[NEW]** [`core/EffectGuard.py`](../core/EffectGuard.py): what broken means, the Safe Light, the list of effects left out, the guard for the other steps of a frame.
* **[MODIFY]** [`core/Segment.py`](../core/Segment.py): every call into an effect is guarded; values are clipped before the LEDs.
* **[MODIFY]** [`core/Mode_master.py`](../core/Mode_master.py), [`core/TransitionBridge.py`](../core/TransitionBridge.py), [`core/PanelCommands.py`](../core/PanelCommands.py), [`core/CommandRouter.py`](../core/CommandRouter.py): a broken effect is no longer drawn or picked, Storage Places included; `brokenEffects` in the state snapshot.
* **[MODIFY]** [`Main.py`](../Main.py): web server and web app are optional; exit code 1 after a crash.
* **[NEW]** [`tests/test_broken_effects.py`](../tests/test_broken_effects.py). Docs: [`core_orchestrator.md`](../docs/architecture/core_orchestrator.md) section 5.

## 3. Verification & Testing

* The owner's check: an error, an impossible number, a number too big, a wrong size, each while playing and on both sides of a transition.
* No false alarm: all 29 effects on 12 songs, silence and noise, then the whole engine on 24 excerpts of songs (13 minutes of show). No effect left 0..255, made a NaN, or was left out.
* Cost: 0.12 ms more per frame on the cloud computer (0.61 to 0.73 ms). Not measured on the Raspberry Pi.
* `Main.py` with port 8080 taken and no `npm`: the show goes on. Before, it ended at once.
* Linux only. Not run on the owner's Windows PC.

## 4. Architecture Decisions & Trade-offs

* Outside 0..255 is broken, not only clipped: no healthy effect does it, and it is the check agreed with the owner.
* An effect that breaks on one strip is left out everywhere, so that it cannot fail strip after strip.
* Left out until restart: no second chance during an evening.

## 5. Pitfalls & Lessons Learned

* NaN becomes a huge negative number in an integer buffer on a PC, but 0 on ARM: checking the range alone would miss it on a Raspberry Pi.
* Describing the installation to the transition sector in the middle of a change loses that change.

## 6. Open Items & Next Steps

* [ ] The owner's yes, then join `january`.
* [ ] An effect that never returns: task 7, the automatic restart.
* [ ] The live sound stopping: task 8.
