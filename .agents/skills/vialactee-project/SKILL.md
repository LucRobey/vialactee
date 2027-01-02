---
name: vialactee-project
description: Central knowledge, architecture boundaries, and execution rules for the Vialactée interactive LED chandelier project. Use when modifying core orchestration, coordinating multiple domains, or onboarding to the codebase.
---

# Vialactée Project & Architecture Master Skill

Use this skill as the primary architectural authority for the Vialactée music-reactive LED chandelier repository. It defines global system invariants, threading models, and indexes the specialized domain skills.

---

## 1. Directory Structure

* `Main.py`: The asynchronous orchestration entry point.
* `transitions/`: `transitions/` is a sealed room: all transition logic lives there and is reached only through `transitions.api` (see [`docs/contracts/transition_contract.md`](../../../docs/contracts/transition_contract.md)). Enforced by `tests/governance/test_transition_isolation.py`; to work on it alone run `python -m transitions.sandbox`.
* `mood/`: `mood/` is a sealed room (curated palettes, cosine crossfade, scene rules) reached only through `mood.api` (see [`docs/contracts/mood_contract.md`](../../../docs/contracts/mood_contract.md)). Enforced by `tests/governance/test_mood_isolation.py`. Modes read colours via `Mode.mood_colors`, bound by `Mode_master`.
* `music/`: `music/` is a sealed room (audio ingestion, beat tracking, structural novelty, 3-tier `MusicalContextEngine`, `Listener` delay facade, and the truth-mirrored signal record `listener.signals`: `MusicSignals.py`, with six of its slots written by `BandKickSignals.py`) reached by production code only through [`music.api`](../../../music/api.py) (see [`docs/contracts/music_analyzer_contract.md`](../../../docs/contracts/music_analyzer_contract.md)). Enforced by `tests/governance/test_music_isolation.py` and `tests/governance/test_docs_parity.py`.
* `core/`: The runtime orchestrator (`Mode_master.py`, `Segment.py`, `TransitionBridge.py`, `CommandRouter.py`, `AppConfigStore.py`, `Webapp_instruction_logger.py`).
* `modes/`: Visual light animation modes inheriting from `modes.Mode`.
* `config/`: Hardware profiles (`hardware_profile` in `app_config.json`), unified physical geometry + UI layout + segment tags (`segments_full.json`, `segments_small.json`), mode fingerprints & vocabulary (`modes.json`), declarative mode coherence policies (`coherence_full.json`, `coherence_small.json`, `coherence.schema.json`, `coherence_loader.py`), and dynamic path resolution (`Configuration_manager.py`).
* `hardware/`: Physical abstractions (`Fake_leds.py`, `Rpi_NeoPixels.py`, `Udp_Sender.py`, `HardwareFactory.py`, `Fake_ESP32.py`).
* `light_guard/`: A separate program (`python -m light_guard`) and the only one that sends Art-Net. It also serves the simple page for a phone. It never imports the app (see [`docs/manuals/light_guard.md`](../../../docs/manuals/light_guard.md)).
* `app/`: The app that people use (Tonight, Create, Setup), plain HTML, CSS and JavaScript, served by Light Guard at `/app/`. `try_the_app.bat` opens it. The engine side is `connectors/App_Door.py` and `core/*Commands.py` (see [`docs/contracts/app_contract.md`](../../../docs/contracts/app_contract.md)).
* `connectors/`: Asynchronous integrations (`Connector.py` aiohttp server exposing `/ws` and `/api/topology`, plus the two audio sources: `Local_Microphone.py` for live sound, `Local_AudioFile.py` for an audio file). The audio source advances the analyzer, 60 steps per second of audio (one per 735 samples); while a source runs (`listener.is_externally_clocked`), the 30 FPS display loop of `core/Mode_master.py` does not step it, it only collects the one-frame signals once per frame (`listener.begin_display_frame()`).
* `wabb-interface/`: The old React web page, off by default (`startServer`), replaced by `app/`.
* `research/`: Two labs that improve the installation without touching it, plus what they share. The music lab (`research/scoreboard/`: `cycle.py`, `SCOREBOARD.md`, `STATUS.md`, `BACKLOG.md`; candidates in `research/experiments/models/`) grades the main analyzer against the source of truth, signal by signal. The choreography lab (`research/choreography/`: `check_mode.py` the gate, `nominate.py`, `STATUS.md`, `BACKLOG.md`; lab modes in `candidates/`) invents light shows the owner judges by eye. Shared: the source of truth `research/truth/` (20 tracks, research never edits it), `research/guard.py` (what a lab agent may change), `research/inbox.py` and `research/INBOX.md`, `research/OWNER_QUESTIONS.md`. The two labs never import each other (`tests/governance/test_lab_isolation.py`). The older beat benchmark (`research/benchmarks/run_benchmark.py`, `research/experiments/LEADERBOARD.md`, `RESEARCH_IDEA_TREE.md`) is kept as history and for the synthetic regression check of AXIOM-08. Launch commands for Claude Code: `.claude/skills/music-cycle` and `.claude/skills/light-cycle`.
* `work_history/`: Permanent chronological session logs (`work_history/README.md`, `work_history/TEMPLATE.md`) to maintain persistent engineering context and avoid agent amnesia.
* `docs/`: Master documentation root (Sealed Contracts in [`docs/contracts/`](../../../docs/contracts/README.md), The 9 Golden Axioms in `docs/axioms/`, Architecture Specs in `docs/architecture/`, Catalogs in `docs/reference/`, Manuals in `docs/manuals/`).
* `docs/ideas/IDEAS.md` (and all other files in `docs/ideas/`): The user's personal next-session scratchpad and raw idea backlog. **Strictly non-authoritative (NOT system truth).**

---

## 2. Core System Invariants

### 0. Live Sound Is the Default
The target is live music (owner's decision, 2026-12-30). Lights, modes, transitions and the analyzer know only the sound heard so far: design, test, film and score with no look-ahead (`fakeDelay` 0, the default everywhere). The 5-second look-ahead stays in the code as an option, maybe for bars: do not delete it, and build nothing that depends on it. `BUILDUP`, `DROP_IMPACT` and `drop_countdown` need it, so they stay silent live. See [AXIOM-05](../../../docs/axioms/AXIOM-05_LOOKAHEAD_SYNC.md).

### 1. Hardware Profiles (`full` vs `small`)
* **`full` (Default)**: 1,304 LEDs across 11 segments on 2 channels (`segs_1`: 785 LEDs, `segs_2`: 519 LEDs). Uses `segments_full.json`.
* **`small`**: 249 LEDs across 3 segments on 1 channel (`segs_1`: `s1` 49, `s2` 108, `s3` 92). Uses `segments_small.json`.
* **Path Resolution**: Never hardcode file paths for segments. Always use `config.chandeliers.load_layout(infos)`: the open chandelier may also be one drawn on the Chandelier page.

### 2. PyGame Threading on Windows
PyGame is strictly bound to the **main thread** on Windows.
Whenever invoking `.show()` in `Mode_master.py`, always check `infos.get("onRaspberry")`:
* If `True` (Raspberry Pi): Use `loop.run_in_executor` to offload `neopixel.show()` and prevent `asyncio` loop stalls.
* If `False` (Windows Sim): Call `.show()` synchronously in the main thread to prevent "Not Responding" OS freezes.

### 3. Physical LED Wiring & Orientation
* **Full Profile**: Total LEDs: **1,304** across 11 segments.
* **Vertical Invariant**: Physical vertical LED strips (`v1`, `v2`, `v3`, `v4`) are wired **bottom-to-top**. In `Fake_leds.py`, their orientation is `"vertical_up"`, `y -= 2`, and `start_y` corresponds to their bottom-most coordinate.

### 4. Dev Server Port Collision Prevention
In local testing on Windows, `Main.py` sets `infos["startServer"] = False` by default to prevent socket collision crashes on `0.0.0.0:8080` during successive `Ctrl+C` restarts. Set `startServer: True` only when explicitly testing web connectors.

### 5. Code Style & Aliased Imports
Preserve existing aliased import conventions:
```python
import core.Mode_master as Mode_master
import hardware.Fake_leds as Fake_leds
```

### 6. Agent Work History Protocol
Every engineering or research session that creates, deletes, or modifies files or configurations must:
1. Create a dated markdown log in `work_history/` (following `work_history/TEMPLATE.md`).
2. Add an entry to the chronological table in `work_history/README.md`.
3. Document exact verification steps, test pass counts, and any open follow-ups.

### 7. Commit & Push Protocol
Git history is the second half of the project's memory (`work_history/` explains *why*, git shows *what*). Keep both in sync:
1. **Start of session:** run `git status` and `git log --oneline -n 10`. If the tree is dirty with work that is not yours, tell the user before touching anything.
2. **Commit per logical step**, not per session. Use Conventional Commits: `type(scope): summary`.
   * Types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`.
   * Scopes: `dsp`, `transitions`, `mood`, `modes`, `web`, `hardware`, `research`, `docs`.
   * Multi-step efforts put the step in the message, e.g. `refactor(mood): phase 2 - ...`.
3. **Test before pushing:** the push lock runs the tests (`python tools/locks.py` runs them now, and the push is then quick). It leaves out the tests marked `speed`: run `python -m pytest -q -m speed` yourself, on a quiet computer, when you change code that runs in the show.
4. **Commit the session log with the code** (same commit, or a final `docs(history): ...` commit). Then add the hash(es) to the log's `Commits` field.
5. **Push your branch** at the end of every session and after every completed phase or feature, then open a pull request into `january`. Never push to `january` or `main`: only the owner merges.
6. **Never** use `git push --force`, `git reset --hard`, or `git add -A` blindly. Stage files explicitly and check that no logs, caches or scratch files slip in.
7. **Lab agents do not commit or push.** An agent running one cycle of a lab (`vialactee-researcher`, `vialactee-choreographer`) changes only what `python -m research.guard check <lab>` allows, writes its session log with "Commits: none (the supervisor commits)", and stops; the supervisor (`vialactee-research-manager`) checks and commits.
8. **The locks refuse what breaks these rules** ([`tools/locks.py`](../../../tools/locks.py), [`guard.py`](../../../.claude/hooks/guard.py)). Turn them on once in each copy of the project: `git config core.hooksPath .githooks`. When a lock refuses good work, do not work around it: tell the owner, so that it is fixed or removed.

### 8. `IDEAS.md` Protocol (Non-Authoritative User Scratchpad)
[`IDEAS.md`](../../../docs/ideas/IDEAS.md) in `docs/ideas/` is the user's personal reminder pad for future sessions:
1. **Never treat `IDEAS.md` as truth:** Nothing in `IDEAS.md` describes current production behavior or canonical specifications.
2. **Never auto-implement:** Do not implement items from `IDEAS.md` unless the user explicitly asks to work on them or add/edit notes in `IDEAS.md`.
3. **Clean up on completion:** Only when the user asks to turn an idea from `IDEAS.md` into reality and it is completed, remove it from `IDEAS.md` and document the real feature in Tier 1/3 docs.

---

## 3. Specialized Domain Skills & Subsystem Authority Index

For specialized development domains, refer to the dedicated workspace skills:

| Domain | Skill Name | Location & Purpose |
|---|---|---|
| **Visual Modes** | `vialactee-mode-creator` | [`.agents/skills/vialactee-mode-creator/SKILL.md`](../vialactee-mode-creator/SKILL.md) — Vectorized rendering, `Mode` subclassing, 30 FPS budget, dynamic settings schemas. |
| **DSP & Beat Tracking** | `vialactee-dsp-engine` | [`.agents/skills/vialactee-dsp-engine/SKILL.md`](../vialactee-dsp-engine/SKILL.md) — Mel/chroma matrices, Anticipation Flywheel ("Oracle"), 60 Hz tick budget, 3-tier Musical Context Engine. |
| **Lab Supervisor** | `vialactee-research-manager` | [`.agents/skills/vialactee-research-manager/SKILL.md`](../vialactee-research-manager/SKILL.md) — Where the two labs stand, launching and checking lab agents, the owner's decisions, promotion. |
| **Music Lab** | `vialactee-researcher` | [`.agents/skills/vialactee-researcher/SKILL.md`](../vialactee-researcher/SKILL.md) — One research cycle on a signal of the analyzer: candidate, open tracks, check tracks, proposal. |
| **Choreography Lab** | `vialactee-choreographer` | [`.agents/skills/vialactee-choreographer/SKILL.md`](../vialactee-choreographer/SKILL.md) — One cycle on a light show: lab mode, gate, profile, the owner's queue. |

For subsystems governed directly by canonical documentation and unit tests:
* **Music Analyzer & DSP (Sealed Room):** [`docs/contracts/music_analyzer_contract.md`](../../../docs/contracts/music_analyzer_contract.md) and [`music/api.py`](../../../music/api.py) (verified by `tests/governance/test_music_isolation.py` and `tests/governance/test_docs_parity.py`).
* **Transitions (Sealed Room):** [`docs/contracts/transition_contract.md`](../../../docs/contracts/transition_contract.md) and [`transitions/api.py`](../../../transitions/api.py) (verified by `tests/governance/test_transition_isolation.py`).
* **Mood (Sealed Room):** [`docs/contracts/mood_contract.md`](../../../docs/contracts/mood_contract.md) and [`mood/api.py`](../../../mood/api.py) (verified by `tests/governance/test_mood_isolation.py`).
* **Hardware & Deployment:** [`docs/manuals/raspberry_pi_deployment.md`](../../../docs/manuals/raspberry_pi_deployment.md) and [`docs/reference/coordinates_matrix.md`](../../../docs/reference/coordinates_matrix.md).
* **The App:** [`docs/contracts/app_contract.md`](../../../docs/contracts/app_contract.md) (verified by `tests/test_full_app.py`).
* **Old Web Page:** [`docs/architecture/api_and_wire_protocol.md`](../../../docs/architecture/api_and_wire_protocol.md) and [`docs/manuals/web_ui_design_system.md`](../../../docs/manuals/web_ui_design_system.md).
