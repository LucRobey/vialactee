# The 9 Untouchable Golden Axioms of Vialactée (Tier 0)

This directory defines the **Tier 0 Untouchable Golden Axioms** of the Vialactée system. These axioms represent the foundational physical, temporal, mathematical, and architectural laws governing the entire repository.

---

## 🏛️ Axiom Governance & RFC Procedure

1. **Immutable Core**:
   These axioms are **barred from autonomous AI modification**. An AI agent may never relax, weaken, bypass, or delete an axiom or its corresponding verification test.
2. **Human Architectural RFC Required**:
   Modifications to any axiom require a formal Human Architectural Request for Comments (RFC) signed and approved by the project lead.
3. **Automated Enforcement**:
   Every axiom is backed by automated tests located in `tests/governance/`. CI pipelines strictly reject any commit that violates these invariants.

---

## 📋 Master Axiom Index

| Axiom ID | Title | Summary Invariant | Primary Enforcement |
|:---|:---|:---|:---|
| [**AXIOM-01**](./AXIOM-01_FRAME_BUDGET.md) | Real-Time Frame Budget & Pacing | 30.0 FPS target; two analyzer steps per display frame ($\le 3.5\text{ ms}$ each) in the audio task, display loop $\le 16.5\text{ ms}$; $\le 23.5\text{ ms}$ total compute budget | `tests/governance/test_axiom_01_frame_budget.py` |
| [**AXIOM-02**](./AXIOM-02_ZERO_ALLOCATION.md) | Zero Dynamic Heap Allocations | 0 heap allocations in render loop & PortAudio callback; decoupled WS telemetry | `tests/governance/test_axiom_02_zero_allocation.py` |
| [**AXIOM-03**](./AXIOM-03_HARDWARE_GEOMETRY.md) | Any Chandelier, Wired Either Way | One reader of the drawings, `config/chandeliers.py`; nothing is written for one chandelier; LED 0 is the lowest or the leftmost one | `tests/governance/test_axiom_03_geometry.py` |
| [**AXIOM-04**](./AXIOM-04_NETWORK_PROTOCOLS.md) | Network Transport & UDP MTU Bounds | UDP chunks $\le 1,202\text{ B}$ (MTU safe); telemetry rate-limited to $\le 10\text{ Hz}$ | `tests/governance/test_axiom_04_network_limits.py` |
| [**AXIOM-05**](./AXIOM-05_LOOKAHEAD_SYNC.md) | Predictive Lookahead & Speaker Sync | $< 50\text{ ms}$ AV synchronization. Live sound is the default: no delay, beats predicted ahead; 5 s look-ahead with speaker cone back-projection ($T_{\text{speaker}}$) as an option | `tests/test_listener.py`, `tests/test_oracle_analyzer.py`, `tests/test_live_beat_planner.py` |
| [**AXIOM-06**](./AXIOM-06_PERCEPTUAL_RHYTHM.md) | Perceptual Invariance & Real-Beat Gating | Graceful decay on low confidence; strobe & hard transitions gated by `is_real_beat` | `tests/test_all_modes_musical_context.py`, `tests/test_mode_helpers.py` |
| [**AXIOM-07**](./AXIOM-07_CODE_GOVERNANCE.md) | Code Governance & The 500-Line Ratchet | 500-line hard cap, strict ratchet on grandfathered files, fast headless tests | `tests/governance/test_axiom_07_code_governance.py` |
| [**AXIOM-08**](./AXIOM-08_RESEARCH_REGRESSION.md) | Research Integrity | Research never edits the truth; grading on the real path (scoreboard); tune on open tracks, check once; per-signal gate; only the owner promotes. The older beat benchmark is history, its synthetic suite kept as a safety net | `research/scoreboard/cycle.py`, `research/guard.py`, `tests/governance/test_lab_isolation.py` |
| [**AXIOM-09**](./AXIOM-09_PLATFORM_AGNOSTIC_DSP.md) | Scoped DSP Math & Invariance | Pure math in `core/`, `music/`, and `modes/`; zero OS/hardware branching outside `hardware/` | `tests/governance/test_axiom_09_platform_invariance.py` |
