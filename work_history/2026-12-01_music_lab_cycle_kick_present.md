# 2026-12-01 Music lab cycle: a stricter `kick_present` (M05), dropped

> **Date:** 2026-12-01  
> **Session ID:** `lab agent`  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** One cycle of the music lab on work list line M05: make `kick_present` stop staying on after the kick stops.  
> **Status:** COMPLETED (run archived)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: a candidate's `reset()` override is not called at construction (the analyzer does not call `reset()` in `__init__`), so state set only in `reset()` is missing on the first tick; class-level defaults fixed it. Worth one line in the skill.

---

## 1. Context & Motivation

* Work list line M05: production's `kick_present` is right 99% of the time while the kick is there, but only 71% while it is not, because a few false kicks keep it alive.
* Read: `.agents/skills/vialactee-researcher/SKILL.md`, `research/scoreboard/STATUS.md`, `BACKLOG.md`, `README.md` (rules of the grading), `music/BandKickSignals.py`, the `2026-11-27_no_beat` run.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/KickPresentStrictAudioAnalyzer.py`](../research/experiments/models/KickPresentStrictAudioAnalyzer.py): main analyzer; rewrites only `kick_present` as "at least 3 kicks in the 3 s before and 3 in the 3 s after", from production's kick times (private `_band_kick._k_times`, read only).
* **[NEW]** [`research/scoreboard/runs/2026-12-01_kick_present_strict/`](../research/scoreboard/runs/2026-12-01_kick_present_strict/FINDINGS.md): `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `run.json`, and `tune_kick_present.py` (offline replay of every variant on production's recorded kicks; `look`, `sweep`, `sweep2`, `sweep3`, `after_check`).
* **[MODIFY]** [`research/scoreboard/BACKLOG.md`](../research/scoreboard/BACKLOG.md): M05 done (dropped, with what was learned); new line M13 (hysteresis variant).
* **[MODIFY]** [`research/OWNER_QUESTIONS.md`](../research/OWNER_QUESTIONS.md): question on the truth of the Message In A Bottle fade-out (274 s to 290 s).
* `STATUS.md` and `INBOX.md` rebuilt by the tools.

---

## 3. Verification & Testing

* **Command**: `PY -m research.scoreboard.cycle grade 2026-12-01_kick_present_strict --candidate KickPresentStrictAudioAnalyzer`
  * **Result**: `kick_present` 86.9 on the open tracks (production 81.0), offline replay 87.3; gate passed.
* **Command**: `PY -m research.scoreboard.cycle check ...`
  * **Result**: 89.6 on the check tracks, production 89.1; gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance`
  * **Result**: 257 passed, 165 subtests passed.
* **Command**: `.venv/Scripts/python.exe -m research.guard check music`
  * **Result**: OK.

---

## 4. Architecture Decisions & Trade-offs

* **Dropped rather than proposed**: the check gain is half a point, bought with 9 points of "right while on" and edges 0.6 s earlier. Not worth the owner's time.
* No test file added: the skill asks for one only for a proposed candidate.

---

## 5. Pitfalls & Lessons Learned

* False kicks look as strong as real ones because the kick finder's "recent loud peak" falls back in quiet passages: a strength filter on that scale cannot separate them.
* The open tracks hold most of the songs with long passages of false kicks; production is already at 89 on the check tracks. A big open gain on a stretch signal can vanish on the check set for that reason alone.

---

## 6. Open Items & Next Steps

* [ ] M13: hysteresis variant (production's stretches kept whole when the strict rule holds inside them), 85.6 offline on the open tracks with production's edges.
* [ ] Owner's answer on the Message In A Bottle fade-out truth.
