# 2026-12-02 Music lab cycle: a new `kick_level` (M06), proposed

> **Date:** 2026-12-02  
> **Session ID:** `lab agent` (same session as the kick work of 2026-12-01)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Fill the empty `kick_level` slot, now gradeable on checked truth, at the owner's request ("Yes, run it").  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: the "Speaker time" rule points to `music/BandKickSignals.py` as the working example, but its "at least look-ahead old" rule writes one tick late; for a fast level that cost 3.2 points here. The skill should point to the closest-tick rule of `music/BrightnessSignal.py`.

---

## 1. Context & Motivation

* The owner wants `kick_level`; its truth became checked on 2026-12-01 (Demucs and Open-Unmix agreeing, 18 of 20 songs).

---

## 2. Changes Made

* **[NEW]** [`research/experiments/models/KickLevelAudioAnalyzer.py`](../research/experiments/models/KickLevelAudioAnalyzer.py): `kick_level` = (excess of the three lowest bands above their bed within 0.25 s + 0.5 × a kick envelope falling 200 dB/s above a floor 60 dB under the loudest recent kick) / 60, clipped to 0..1, at the tick closest to speaker time.
* **[NEW]** [`research/scoreboard/runs/2026-12-02_kick_level_envelope/`](../research/scoreboard/runs/2026-12-02_kick_level_envelope/PROPOSAL.md): `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `PROPOSAL.md`, `run.json`, `tune_kick_level.py` (look, sweep, sweep2, sweep3, sweep_final, moment).
* **[NEW]** [`research/tests/test_candidate_kick_level.py`](../research/tests/test_candidate_kick_level.py): None before the speakers, 0..1, kicks peak and fall back, a held bass note reads lower, reset.
* **[MODIFY]** `research/scoreboard/BACKLOG.md` (M06 proposed); `STATUS.md`, `INBOX.md` rebuilt by the tools.

---

## 3. Verification & Testing

* Grade 1 (written "at least 5 s" late): 64.7. Grade 2 (closest tick): 67.9, equal to the offline replay song by song. Gate passed.
* Check: 68.1 (stand-in on the same check tracks, from the public scoreboard: 63.4). Gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` → 269 passed, 165 subtests.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music` → OK.

---

## 4. Architecture Decisions & Trade-offs

* The blend (+2 over the envelope alone) was kept: the "above its bed" part helps exactly where the kick finder misses kicks.
* The reference forgets 0.5 dB a second (costs 0.2 points) so a quiet song after a loud one is not read too low.

---

## 5. Pitfalls & Lessons Learned

* A spiky level is very sensitive to one tick of delay: the grader's 50 ms lag steps cannot absorb 17 ms.

---

## 6. Open Items & Next Steps

* [ ] Owner: promotion of `kick_level` into the main analyzer (a new produced slot: helper file, `MusicSignals.PRODUCED`, contract, governance test).
* [ ] The one-tick delay of the band levels and `kick` in `music/BandKickSignals.py` (standing owner question).
