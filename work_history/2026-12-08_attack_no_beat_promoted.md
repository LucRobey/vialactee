# [2026-12-08] Attack share promoted into `no_beat`

> **Date:** 2026-12-08  
> **Session ID:** lab agent (same session as the M11 cycle)  
> **Agent / Model:** Claude Opus 5.5  
> **Primary Goal:** Move the attack-share rule of run `2026-12-08_no_beat_pulse` into production, on the owner's word.  
> **Status:** COMPLETED  
> **Commits:** none (not asked)  
> **Skills Used:** `vialactee-research-manager` (section 5, promoting an approved music result)  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The M11 cycle ([log](2026-12-08_music_lab_cycle_no_beat_pulse.md)): `no_beat` 86.1 -> 93.3 on the open tracks,
  88.2 -> 88.3 on the check tracks, gate passed. Wrong "no beat" on Come Together (ungraded) 1% -> 9%.
* The owner (2026-12-08): "Yes, promote it". Recorded with `cycle decide ... --decision approved`.

---

## 2. Changes Made

### Analyzer
* **[NEW]** [`music/LowAttackShare.py`](../music/LowAttackShare.py): ring of the rise and the level of the three lowest
  bands per tick; `share(instant, dt)` = mean rise / mean level over ±1 s, with running sums.
* **[MODIFY]** [`music/BandKickSignals.py`](../music/BandKickSignals.py): raw "no beat" = kick gap > 2 s AND (judge
  confidence < 0.45 OR attack share < `ATTACK_BELOW` = 0.08). Nothing else it computes changed.

### Tests
* **[MODIFY]** `tests/test_band_kick_signals.py`: the old "sure judge, no kick, flat low end -> beat" test now
  expects "no beat" (a flat low end has no attack); a new test keeps "beat" for a sure judge over a low end that is
  hit; the memory test also watches `LowAttackShare.py`.
* **[MODIFY]** `research/tests/test_candidate_attack_no_beat.py`: now tests the production code.

### Documentation
* **[MODIFY]** the contract (§6 list), `docs/architecture/audio_pipeline.md`, the DSP skill.

### Lab records
* **[MODIFY]** `research/experiments/models/AttackNoBeatAudioAnalyzer.py` is now an empty subclass; the code as
  graded is `runs/2026-12-08_no_beat_pulse/candidate_as_graded.py`.
* **[MODIFY]** the run's `run.json` (approved), `BACKLOG.md` (M11 done), `STATUS.md`, `INBOX.md`, `SCOREBOARD.md`,
  `scores.json` rebuilt by their tools.

---

## 3. Verification & Testing

* See the scoreboard comparison and the full test run in the final report of this session.

---

## 4. Pitfalls & Lessons Learned

* None new.

---

## 5. Open Items & Next Steps

* [ ] "A lot of attack cancels no beat": Roadgame 113–131 s, Genesis 152–170 s, where the kick finder misses kicks.
* [ ] Bohemian Rhapsody lost 6.4 points; not looked into.
* [ ] Raspberry Pi cost not measured (+4% on this PC).
