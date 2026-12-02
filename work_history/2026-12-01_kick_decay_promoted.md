# 2026-12-01 Kick decay test promoted, Message In A Bottle kick truth corrected, kick_present re-tested

> **Date:** 2026-12-01  
> **Session ID:** `lab agent` (same session as the three music lab cycles of the day)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Act on the owner's answers: promote the M10 proposal, correct the kick truth of Message In A Bottle, re-test `kick_present`, start on `kick_level`.  
> **Status:** COMPLETED (kick_level waits for a download approval)  
> **Commits:** none (the supervisor commits)  
> **Skills Used:** `vialactee-research-manager` (section 5), `vialactee-researcher`  
> **Skill Friction:** `vialactee-research-manager`: section 5 assumes a new slot; for a change inside an existing helper, steps 1 to 3 shrink to editing the helper and its tests. PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM that breaks `tests/governance/test_lab_isolation.py`.

---

## 1. Context & Motivation

Owner, 2026-12-01: (1) "If the results are better than our current model, let's just use the better one." (2) Message
In A Bottle fade-out: "we can still hear the drums, that's basically all that's left." (3) "I accept the decision 1.
So let's just do some tests." (4) "Yes, I would like the kick level."

---

## 2. Changes Made

### Analyzer (promotion of run `2026-12-01_kick_false_alarms`)
* **[MODIFY]** [`music/BandKickSignals.py`](../music/BandKickSignals.py): a kick is confirmed 150 ms after its peak only if the three lowest bands fell to at most 70% of their level at the peak (`KICK_DECAY_AFTER_S`, `KICK_DECAY_MAX`; fixed ring of 8 waiting kicks). 262 lines.
* **[MODIFY]** [`tests/test_band_kick_signals.py`](../tests/test_band_kick_signals.py): the scripted kicks now thump in the lowest bands and fall back; two new tests (a held low end is not a kick; a dying one keeps its time).
* Lab records: decision recorded (`cycle decide`), `candidate_as_graded.py` kept in the run folder, `KickDecayAudioAnalyzer` is now an empty subclass, `research/tests/test_candidate_kick_decay.py` pinned to the numbers measured at grading.
* No slot list, contract or document changed: `kick` keeps its meaning. `modes/` unchanged.

### Truth (owner's ruling)
* **[MODIFY]** [`research/truth/labels/05.json`](../research/truth/labels/05.json): layer `kick_present`, one stretch 0.65 s to 286.69 s, level A (accepted by ear), with the owner's words. Rebuilt with `build_truth 05`: only that region changed (end 274.3 to 286.69 s, M2 to A).

### Lab
* Run `2026-12-01_kick_present_hold_new_kicks` (candidate `KickPresentHold2AudioAnalyzer`): dropped.
* Work list M10 done (promoted), M13 done; two answered questions removed from `OWNER_QUESTIONS.md`.

---

## 3. Verification & Testing

* **Scoreboard** (`PY -m research.scoreboard.scoreboard`, 20 tracks) after the promotion, compared with the scores before:
  * `kick` open 75.2 to 81.5, check 84.7 to 87.2: identical to the graded candidate, track by track on the open tracks.
  * `kick_present` open 80.7 to 88.4, check 89.1 to 91.6; `no_beat` open 84.0 to 86.1, check 88.0 to 88.2.
  * Every other signal identical, both models.
* **Scoreboard** after the truth correction (`--reuse`): only Message In A Bottle `kick_present` changed, 63.7 to 99.9 (both models).
* **Command**: `.venv/Scripts/python.exe -m pytest -q` after the promotion → 896 passed, 5 deselected, 513 subtests.
* **Command**: `.venv/Scripts/python.exe -m pytest -q research/tests tests/governance tests/test_band_kick_signals.py` at the end → 275 passed, 165 subtests.
* Memory test of the new per-tick code (AXIOM-02): `test_axiom_02_a_tick_allocates_nothing`, now with confirmed kicks, passes.
* Not run: the AXIOM-08 synthetic suite (beat and tempo untouched); flash gate of the modes reading `kick` (Avalanche_bands, Band_vu, Ripple_kick, Beat_blast_kick): fewer kicks can only lower their flash rate, not measured.

---

## 4. Architecture Decisions & Trade-offs

* Kicks are now known 150 ms later on the arrival side; the 5 s look-ahead absorbs it.
* `kick_level` truth: the HPSS percussive part of the mix was tried as a second, download-free method on five open tracks (`kick_level_feasibility.py`, session scratchpad): correlation with the drum-stem kick curve 0.28 to 0.79, worse than the plain mix on Plastic People and Genesis. Not usable. A second separation model needs a download (owner's approval).

---

## 5. Pitfalls & Lessons Learned

* After the kick fix, `kick_present` rules that helped in the morning now lose on the check tracks: fix the source signal first.

---

## 6. Open Items & Next Steps

* [ ] Owner: approve downloading a second separation model for the `kick_level` truth.
* [ ] Flash gate of the four kick-reading modes on the new kicks (expected lower, not measured).
* [ ] Cost on the Raspberry Pi.
