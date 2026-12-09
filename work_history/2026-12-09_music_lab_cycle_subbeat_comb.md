# 2026-12-09 Music lab cycle: sub-beats as evidence for the tempo (M23)

> **Date:** 2026-12-09  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Make hits on the half-beats count for a tempo instead of against it, and see whether `bpm` improves without losing beats.  
> **Status:** COMPLETED (dropped)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner (2026-12-09): hits on the eighth, quarter and sixteenth positions are normal and extra information; they must not make the tempo worse; but beware that positive sub-beat teeth may favour super slow tempos; never miss a beat (report beats found next to the score).
* Production's tempo comb (`music/comb_kernels.py`) is +1 on the beat and -1 elsewhere, so eighth notes vote for double tempo.

---

## 2. Changes Made

### Music lab
* **[NEW]** [`research/experiments/models/SubBeatCombAudioAnalyzer.py`](../research/experiments/models/SubBeatCombAudioAnalyzer.py): a second tempo B_m with a comb that has a half-beat tooth (0.5); reported raw; the planner follows it (brought to production's octave) only after 8 s of non-octave disagreement.
* **[NEW]** run folder [`research/scoreboard/runs/2026-12-09_subbeat_comb/`](../research/scoreboard/runs/2026-12-09_subbeat_comb/): PLAN, OPEN, CHECK, FINDINGS, TRACKS + `TRACKS_bpm.png`, `summarize.py`, `probe.py`, `worked.py`, `variants.txt`.
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M23 done (dropped), M25 added. STATUS.md and INBOX.md rebuilt.

---

## 3. Verification & Testing

* `cycle grade` x7 on the open songs; final: bpm 77.2 -> 85.6, beats found 91.9 -> 92.0, gate passed.
* `cycle check`: bpm 70.5 against production 89.8, gate passed. Dropped.
* `pytest -q research/tests tests/governance`: 304 passed. `research.guard check music`: OK.

---

## 4. Architecture Decisions & Trade-offs

* The new comb is kept out of the beats: planned at its slow tempo, Sucker for Pain's beats land on its off-beat 808 (found 98% -> 45%). Production's fast plan plus M20 keeps every beat.

---

## 5. Pitfalls & Lessons Learned

* The open and check sets differ in their mix of truly fast and doubled slow songs: a choice between "report raw" and "halve" fitted on the open side reversed on the check side.
* With the new comb, tempo against its double becomes a near tie (worked example in FINDINGS): sub-beats help, but they cannot say which level is the beat.

---

## 6. Open Items & Next Steps

* [ ] M25: use the new comb only for non-octave tempo errors (Plastic People 45 -> 99.6); first understand Nightcall 100 -> 0.3.
* [ ] M21 (bass chroma) remains the candidate to break the tempo/double tie.
