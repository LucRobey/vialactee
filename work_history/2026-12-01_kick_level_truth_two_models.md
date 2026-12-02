# 2026-12-01 Kick level truth checked by two separation models

> **Date:** 2026-12-01  
> **Session ID:** `lab agent` (same session as the kick work of the day)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Make `kick_level` gradeable on checked truth, as the owner asked ("Yes, I would like the kick level"; "Yes, download it").  
> **Status:** COMPLETED (the truth is ready; no `kick_level` candidate yet)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** none (truth-building work, on the owner's ruling)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* `kick_level` is graded against `curves.kick_db`, the 30-150 Hz level of the Demucs drum stem: one tool (M1), so no run could be proposed.
* A download-free second method (HPSS percussive part of the mix) did not agree (correlation 0.28 to 0.79 on five open songs). The owner approved downloading a second separation model.

---

## 2. Changes Made

### Tool
* **[NEW]** [`research/analyzer_trials/run_openunmix.py`](../research/analyzer_trials/run_openunmix.py): Open-Unmix `umxhq`, drums only (plus the residual its Wiener step needs), in 30 s chunks with 2 s overlap -> `output/stems_umx/<id>/drums.wav` (not committed). Package `openunmix` 1.3.0 installed in `research/analyzer_trials/.venv` (no other dependency); weights `drums-9619578f.pth`, 35.6 MB, Zenodo record 3370489, in the torch hub cache.
* torchaudio is never loaded: this PC's application control policy blocks `libtorchaudio.pyd`. The policy was left as it is; a placeholder module stands in for torchaudio, which Open-Unmix uses only for file input / output.

### Truth
* **[MODIFY]** [`research/truth/measures.py`](../research/truth/measures.py): `kick_agreement()` and an optional second drum stem in `measure_track()`: curves `kick_db_2` and `kick_agree` (1 where the two kick levels are within `KICK_AGREE_DB` = 6 dB of their usual gap, music audible), and `info.kick_level_agreement`.
* **[MODIFY]** [`research/truth/build_truth.py`](../research/truth/build_truth.py): passes the Open-Unmix stem; `curves.level` now says `kick_db` is M2 where `kick_agree` is 1; `sources.stems` names the second model.
* All 20 truth files rebuilt: the only change on every track is the two new curves and the notes about them (checked against a copy taken before).

### Grading
* **[MODIFY]** [`research/scoreboard/scoreboard.py`](../research/scoreboard/scoreboard.py): `AGREED_CURVES = {"kick_db": "kick_agree"}`, `AGREED_MIN_SHARE = 0.25`: a stem curve two models agree on is graded as checked on the agreed moments, on tracks where they agree on at least a quarter of the audible time.

### Documents and tests
* `research/truth/README.md`, `research/scoreboard/README.md` (rules of the grading), `BACKLOG.md` (M06), `OWNER_QUESTIONS.md`.
* **[MODIFY]** `research/tests/test_truth_pipeline.py` (agreement rule), `research/tests/test_truth_contract_parity.py` (the two curves are evidence, not music).

---

## 3. Verification & Testing

* Agreement of the two models per song (correlation on audible moments, share agreed): from 0.40 / 40% (Pumped Up Kicks) to 0.93 / 59% (Palladium); 18 of 20 songs agree on at least 25% of the time. Sugar (23%) and Sucker for Pain (20%) are not graded: Open-Unmix reads their kick band 16 and 10 dB louder (a guess: more bass in its drum stem).
* Both stems of every song have the full length and a similar overall level (`check_stems.py`, session scratchpad).
* Scoreboard regraded (`--reuse`): only the 36 `kick_level` values changed (18 tracks, two models). The stand-in "kick_level <- lowest band" is now 61 on checked truth (18 tracks), from 44 (Come Together) to 76 (Palladium).
* **Command**: `.venv/Scripts/python.exe -m pytest -q` → 897 passed, 5 deselected, 513 subtests.

---

## 4. Architecture Decisions & Trade-offs

* Agreement moment by moment rather than per song: the two models agree well in shape (correlation 0.7 to 0.9 on most songs) but often differ in the quiet moments between kicks, where each has its own floor.
* 6 dB and 25% are proposals, like the other tolerances of the grading.

---

## 5. Pitfalls & Lessons Learned

* `pip install` succeeded but importing torchaudio fails on this PC (application control). Any tool that needs torchaudio's native library has to avoid it.

---

## 6. Open Items & Next Steps

* [ ] A music lab cycle on M06 (`kick_level`), now gradeable.
* [ ] `beat_strength` (M07) still has no checked truth.
