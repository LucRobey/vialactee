# AXIOM-08: Research Integrity (Truth, Scoreboard, Owner's Decision)

**Tier:** Tier 0 (Untouchable Golden Axiom)  
**Status:** Inviolable Law (rewritten on 2026-11-28 by the owner's decision: research now runs in the two labs; the earlier text is section 4, "The old way")  
**Enforcement:** `research/scoreboard/cycle.py`, `research/guard.py`, `tests/governance/test_lab_isolation.py`, `tests/governance/test_music_signals_contract.py`, `research/tests/test_lab_cycle.py`, `research/tests/test_truth_contract_parity.py`  

---

## 1. Specification

1. **Research never edits the truth.**
   The source of truth is `research/truth/` (one file per track, built by tools, with a level of evidence on every value). No researcher, human or agent, may change a truth value, a level, or the owner's corrections (`research/truth/labels/`) to make a candidate score higher.
   - Correcting the truth is a separate piece of work, **truth building**, done on the owner's ruling (2026-11-22): the tools are rerun, or the owner corrects by ear in the review tool, and the truth is rebuilt. It is never part of a research run.
   - Only truth that is strong enough may grade: timed or accepted by the owner's ear (`H`, `A`), two tools agreeing (`M2`), or an exact measurement (`X`). One tool alone (`M1`) is indicative. Weak truth (`W`) never counts.
2. **Grading goes through the real path.**
   A candidate is graded by the scoreboard (`research/scoreboard/`): inside the production `Listener`, with the 5 s look-ahead (the default of the installation until 2026-12-31; live sound is now its default, and the scoreboard has not been moved to it yet), each signal read at speaker time and compared with the truth value it mirrors (`config/music_signals.json`). A run may not change the grading tools, the signal list or the track split.
3. **Tune on the open tracks, check once on the others.**
   The tracks are split in two (`research/scoreboard/split.json`; the list is the owner's). A candidate may be tuned on the open tracks as often as needed. It is checked on the other tracks **once**, gets one number per signal, and the run is then frozen: a new idea is a new run.
4. **The per-signal gate.**
   A candidate may not make worse any signal the main analyzer already produces: no such signal may lose more than the margin (1 point out of 100, provisional) on average, on the open tracks and on the check tracks. A better beat that breaks the tempo, or a new signal that costs an old one, does not pass.
5. **Only the owner promotes.**
   Nothing goes from a lab into `music/` or `modes/` without the owner's decision on a proposal written in plain words, which says what is not verified. After a promotion:
   - the promoted code scores exactly what the candidate scored (the scoreboard is rebuilt and compared);
   - **Real-time cost:** one analyzer step stays $\le \mathbf{3.0\text{ ms}}$ on ARM Cortex-A72 ($< 1.0\text{ ms}$ on desktop x86_64), see AXIOM-01;
   - when the beat or the tempo code changed, or the main analyzer is replaced, the synthetic suite of the older benchmark shows no regression (section 4).
6. **Everything is recorded.**
   Each run has its folder under `research/scoreboard/runs/` with its plan, its scores, its check, its verdict and the owner's decision (`run.json`), and the candidate as it was graded. `research/scoreboard/STATUS.md` is rebuilt from them. A dropped idea is recorded with its reason.
7. **The two labs stay apart.**
   The music lab and the choreography lab never import each other; they meet through the signal list. In the choreography lab there is no truth to grade against: a gate removes what clearly fails (`research/choreography/check_mode.py`) and the owner's choice between clips decides. A lab agent changes only what its lab allows (`research/guard.py`) and does not commit.

---

## 2. How a Signal Is Scored

Scores go from 0 to 100, averaged over the tracks (`research/scoreboard/README.md`):

- **A moment** (beat, kick, drop): hits, misses and false alarms within a tolerance (50 ms for a hit), as one number (F1).
- **A stretch** (silence, no beat, kick present): the average of "right while on" and "right while off", so a signal stuck on one answer gets 50.
- **A level** (loudness, a band): how well it follows the truth curve.
- **Tempo:** the share of the time at the right tempo; double and half tempo are counted apart.

---

## 3. Violation Conditions

- Editing a truth file, a level, or the owner's corrections inside a research run.
- Changing the grading tools, the signal list or the track split in the same piece of work as a candidate.
- Tuning after the check, or checking the same idea twice.
- Proposing or promoting a candidate that failed the per-signal gate.
- Changing `music/` or `modes/` from a lab result without the owner's decision.
- Promoting an analyzer change that exceeds the 3.0 ms step cap, or replacing the main analyzer without the synthetic check of section 4.

---

## 4. The Old Way (history, until 2026-11-27)

Until the labs existed, research meant beat tracking only. Candidates lived in `research/experiments/models/`, were scored by `research/benchmarks/run_benchmark.py` on reference beat files in `research/benchmarks/ground_truth/`, and were logged in `research/experiments/LEADERBOARD.md`, with `RESEARCH_HISTORY.md` and `RESEARCH_IDEA_TREE.md`. The gate was "no loss of beat F1 on the synthetic suite, and 3.0 ms per step".

It was replaced because, measured on 2026-11-22, that bench did not match the installation (no look-ahead, a simplified audio front end) and some of its references were wrong: correcting twelve of them reversed the ranking of the models. On the real path, the oldest analyzer scores as well as the ones that followed it.

What remains of it:

- **The synthetic suite, as a safety net.** `python -m research.benchmarks.run_benchmark --model <Name> --suite synthetic` plays made-up tracks whose beats are known exactly. A change to the beat or tempo code, or a replacement of the main analyzer, must not lose F1@50ms there. Its terms: **F1@50ms** is the balance of found and invented beats within 50 ms; **CMLt** the share of the track followed at the right tempo level without a break; **AMLt** the same when half and double tempo are accepted; **phase jitter** the spread of the timing error.
- **The records.** The leaderboard, the history and the idea tree are kept as they are. They are not the current state: the current measure is `research/scoreboard/SCOREBOARD.md`.
- **The reference beat files** of `research/benchmarks/ground_truth/` are still not to be edited by research.
