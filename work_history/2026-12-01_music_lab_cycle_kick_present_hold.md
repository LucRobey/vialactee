# 2026-12-01 Music lab cycle: `kick_present` held where kicks are dense (M13), dropped

> **Date:** 2026-12-01  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Second cycle of the session: the hold variant of `kick_present` found at the end of run `2026-12-01_kick_present_strict`.  
> **Status:** COMPLETED (run archived)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: the rule "take the first open line" led to M06 and M07, whose truth cannot grade (M1 truth; `beat_strength` is never given a checked score by `scoreboard.py`). The work list does not say so; a line should be under "Blocked" when its truth cannot grade.

---

## 1. Context & Motivation

* The owner said "Continue" after the M05 cycle. The next open lines were M06 (`kick_level`, truth from one tool) and M07 (`beat_strength`, never graded on checked truth), which cannot be proposed. M08 (double tempo) is the hard one. M13, just added from the M05 findings, was taken instead.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/KickPresentHoldAudioAnalyzer.py`](../research/experiments/models/KickPresentHoldAudioAnalyzer.py): production's `kick_present` stretches kept only once a dense moment (5 kicks in 4 s on each side) is found in them, decided live by a probe 0.5 s ahead of the speakers.
* **[NEW]** [`research/scoreboard/runs/2026-12-01_kick_present_hold/`](../research/scoreboard/runs/2026-12-01_kick_present_hold/FINDINGS.md): `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `run.json`, `tune_hold.py`.
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M13 done (dropped).
* **[MODIFY]** [`research/OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md): whether to propose the hold rule anyway; M06 and M07 cannot be proposed as the truth stands.

---

## 3. Verification & Testing

* **Grade**: `kick_present` 89.2 on the open tracks (production 81.0), matches the replay track by track; gate passed.
* **Check**: 89.6 against production 89.1; gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` → 257 passed, 165 subtests passed.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music` → OK.

---

## 4. Architecture Decisions & Trade-offs

* Dropped by the plan's own threshold (at least 2 points on the check tracks), set before the check.
* The live version was preferred over the "whole stretch" one: it is computable and scores higher.

---

## 5. Pitfalls & Lessons Learned

* Two different `kick_present` rules land on the same 89.6 on the check tracks: the check set seems to have few of the passages they fix. More rules on these kicks are not useful until the owner answers.

---

## 6. Open Items & Next Steps

* [ ] Owner: propose the hold rule anyway, or measure the check differently for this signal?
* [ ] Owner: a second measurement or the ear for `kick_level` / `beat_strength` (M06, M07).
* [ ] Next lab cycle: M08 (double tempo) or M10 (false kicks of the kick finder, the root cause of M05 and M13).
