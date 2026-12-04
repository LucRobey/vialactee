# [2026-12-04] Music lab cycle: tempo octave (M08)

> **Date:** 2026-12-04  
> **Session ID:** lab agent  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** One music lab cycle on the tempo read at double speed (work list M08).  
> **Status:** COMPLETED (proposal waiting for the owner)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** `vialactee-researcher`: "take the first open line" led to M07 (`beat_strength`), whose truth cannot grade (still waiting on the owner, `research/OWNER_QUESTIONS.md`). It should sit under "Blocked" in `BACKLOG.md`; I left the line as it is (only my line may be edited) and took M08.

---

## 1. Context & Motivation

* `/music-cycle` without arguments. The first open line, M07, cannot be proposed (indicative truth only), so the run took M08: production reads slow songs (about 84 BPM) at double tempo.
* Read: `research/scoreboard/STATUS.md`, `BACKLOG.md`, `SCOREBOARD.md`, `music/MultiBandOnsetAudioAnalyzer.py` (tempo judge).

---

## 2. Changes Made

### Candidate and run
* **[NEW]** [`research/experiments/models/OctaveJudgeAudioAnalyzer.py`](../research/experiments/models/OctaveJudgeAudioAnalyzer.py): reports half of production's tempo (`effective_bpm`) when it is 140 BPM or more and the judge's match at half tempo is above 55% of its match at the tempo. Beats untouched (`DROP_BEATS = False`).
* **[NEW]** [`research/scoreboard/runs/2026-12-04_octave_backbeat/`](../research/scoreboard/runs/2026-12-04_octave_backbeat/): `PLAN.md`, `OPEN.md`, `CHECK.md`, `FINDINGS.md`, `PROPOSAL.md`, `tune_octave.py` (capture, look, look_judge, replay; open tracks only).
* **[NEW]** [`research/tests/test_candidate_octave_judge.py`](../research/tests/test_candidate_octave_judge.py): reported tempo is production's or its half, only fast tempos are halved, range, production's tempo and beats untouched.

### Lists
* **[MODIFY]** `research/scoreboard/BACKLOG.md`: M08 proposed; new lines M14 (tell fast songs from doubled slow ones) and M15 (halve the beats too).
* **[MODIFY]** `research/OWNER_QUESTIONS.md`: Sucker for Pain, the truth's beats fall on the weaker onsets.
* `STATUS.md`, `INBOX.md` rebuilt by the tools.

---

## 3. Verification & Testing

* **Grades**: 1 and 2 (beats halved too) bpm 77.3, gate failed on `beat` (76.4 -> 72.1); 3 (tempo only) bpm 77.4 against 71.3, gate passed.
* **Check**: bpm 89.8 against production 77.9, gate passed.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance` -> 273 passed, 165 subtests passed.
* **Guard**: `research.guard check music` -> OK.

---

## 4. Architecture Decisions & Trade-offs

* Production's tempo follower is left untouched: the candidate only decides what tempo to report, through `effective_bpm`, which the `Listener` already reads. While halved, `beat` flashes at twice the reported tempo.
* The tempo floor of 140 was chosen as "fast", not fitted (155 replays 1.3 points higher on the open tracks).

---

## 5. Pitfalls & Lessons Learned

* Drum-stream measures (every-other-beat weakness, kick-snare backbeat) do not separate Come Together (84, read 166) from Piece of My Heart (162). The judge's own half-tempo score separates them a little.
* On Sucker for Pain the truth's beats sit on the weaker onsets, so keeping the louder half of the beats picks the wrong half.

---

## 6. Open Items & Next Steps

* [ ] Owner: decide on the proposal (`research/INBOX.md`).
* [ ] Owner: Sucker for Pain question (unlocks M15).
* [ ] M14: a measure beyond onsets (bass note changes?) to stop halving really fast songs.
