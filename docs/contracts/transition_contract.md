# Transition Sector Contract (`transition_contract.md`)

Sibling of [`music_analyzer_contract.md`](music_analyzer_contract.md) and [`mood_contract.md`](mood_contract.md). The transition sector lives in [`transitions/`](../../transitions/) and is a **sealed room**: it talks to the rest of the project only through the doors below, defined in code in [`transitions/api.py`](../../transitions/api.py).

## Part A: The Doors (authoritative)

**Wall rules** (enforced by [`tests/governance/test_transition_isolation.py`](../../tests/governance/test_transition_isolation.py))
1. Nothing in `transitions/` imports from `core/`, `music/`, `modes/`, `mood/`, `connectors/` or `hardware/`.
2. Nothing outside `transitions/` imports from it except `transitions.api`.
3. `api.py` uses only the standard library and `numpy`.
4. The front door is **synchronous**.

| # | Door | Dir | Shape (in `api.py`) | Notes |
| :-: | :--- | :-: | :--- | :--- |
| 1 | Music | in | `MusicSnapshot` | Read-only, speaker-time + lookahead triggers. Fields have defaults; the trust of each `music/` signal is stated only in [`music_analyzer_contract.md`](music_analyzer_contract.md). |
| 2 | Installation | in | `InstallationSnapshot`, `SegmentDescriptor`, `ModeProfile` | Segments (`id`, `orientation`, `tags`, `available_modes`, `active_mode`, `is_blocked`), `ModeProfile` (`name`, `dna`, `tags`), and `room_bounds`. |
| 3 | Requests | in | `configure`, `allocate_initial`, `request_next`, `request_drop`, `set_locked`, `set_style_choice`, `set_when`, `settle`, `set_auto_interval` | Policy configuration (`configure(policy)`), startup allocation (`allocate_initial(music)`), UI, and manual input. |
| 3b | Layers | in | `set_layers(layers, start)` with `LayerSpec` | The Storage Place being played: each segment belongs to one layer, with a named effect or AUTO and its allowed list. `()` removes the limits. A place that cannot play raises `PolicyError` and changes nothing. |
| 3c | Scene | in | `set_scene(source, start)` with `SceneSource`, `DrawnLook` | A scene made by a person ([`core/ScenePlay.py`](../../core/ScenePlay.py)) draws the looks in place of the policy. The room keeps the timing, the beat and the fades, inside the scene's limits: time between changes, which moments of the music count, allowed transitions. `set_layers` ends it. |
| 4 | Orders | out | `TransitionOrders` containing one `SegmentOrder` per segment | Each entry has its own mode, technique, duration, direction, `start_offset`, and `mode_handshake`. |
| 5 | Acknowledgement | in | `OrderAck` | The caller says which segments accepted (a segment already in transition refuses). |
| 6 | Blending | out | `blend(dest, incoming, progress, technique, coords)` | **In place**, returns nothing, zero allocation per frame. |
| 7 | Progress | out | `TransitionStatus.progress` | Used by the optional mode enter/exit hooks and the UI. |
| 8 | Status | out | `get_status()` → `TransitionStatus` | State, progress, locked, interval, current technique, `is_pending`, the style heard, whether it counts, and what it did to the modes of the last change (`style_summary()`). |
| 8b | Interval | in | `restart_interval()` | The time before the next AUTO change starts again: the scene has just come on stage. |
| 9 | Palette request | out | `TransitionOrders.palette` (`PaletteRequest`) | The mood sector (`mood/`, see [`mood_contract.md`](mood_contract.md)) stays **outside** the room; `TransitionBridge.apply_orders` forwards the request to `mood.api`. |

**Ownership.** The room owns: when to transition, what to play where, how it looks, and timing. The outside owns: segments and their buffers, modes, the palette manager, and the UI. Modes never decide when or how they are replaced; the `on_transition_enter/exit` hooks stay on the mode side and receive progress from the caller.

**Change policy.** Inside the room anything may change freely. Changing a door means editing `api.py`, `tests/transitions/test_api_contracts.py` and this section together.

### `MusicSnapshot` Field Table

`core/TransitionBridge.build_music_snapshot(listener)` freezes 24 fields from `Listener` and `listener.context` into `MusicSnapshot`. The trust rating of each source signal is defined by its producer in [`music_analyzer_contract.md`](music_analyzer_contract.md) (this table does not repeat it). Because several of these signals are only moderately or weakly trusted there, `transitions/` enforces internal **beat-quantization timeouts (`1.2 s`)** and **post-transition security cooldowns (`5.0 s`)** so noisy boundary flags cannot machine-gun mode changes:

| `MusicSnapshot` Field | Source | How `transitions/` Safeguards Consumption |
| :--- | :--- | :--- |
| `energy` | `context.energy` | Continuous weight in target DNA and technique selection. |
| `power` | `context.power` | Continuous acoustic power metric. |
| `is_silent` | `context.is_silent` | Schmitt-triggered silence state. |
| `beat_phase` | `listener.beat_phase` | Used for beat alignment (`beat_phase < 0.05`) only when `beat_trust >= 0.20`, with a `1.2 s` fallback timeout. |
| `is_beat` | `listener.is_beat` | Beat quantization trigger with `1.2 s` timeout fallback if the flywheel stalls. |
| `salience` | `context.salience` | Soft weight in target DNA (`punch`, `rhythm`) and technique selection. |
| `beat_trust` | `context.beat_trust` | Gates `beat_phase` quantization (`>= 0.20`) and weights `rhythm` DNA. |
| `is_locked` | `context.is_locked` | Soft probability weight in stagger selection. |
| `is_syncopated` | `context.is_syncopated` | Soft probability weight in complexity DNA. |
| `novelty` | `context.novelty` | Soft weight (`0.4 * novelty`) in target `complexity` DNA. |
| `tension` | `context.tension` | Soft weight (`0.3 * tension`) in target `complexity` DNA. |
| `scene` | `context.scene.value` | Soft probability bias in stagger pattern selection; pre-drop trigger gated by cooldown. |
| `is_rhythmic` | `context.is_rhythmic` | Selects `directional_wipe` vs `smooth_cosine_crossfade` when transition fires. |
| `is_drop_impact` | `context.is_drop_impact` | Triggers `drop_impact` transition (`explosion` `0.4 s`), resetting cooldown timer. |
| `is_drop_imminent` | `context.is_drop_imminent` | Pre-drop indicator from lookahead countdown. |
| `drop_countdown` | `context.drop_countdown` | Schedules `pre_drop_buildup` transition gated by `5.0 s` security cooldown. |
| `is_song_change` | `listener.is_song_change` | Speaker-time song boundary trigger, gated by `5.0 s` security cooldown and `TRANSITION_DUAL` lock. |
| `is_verse_chorus_change` | `listener.is_verse_chorus_change` | Speaker-time structural trigger, gated by `5.0 s` security cooldown and `TRANSITION_DUAL` lock. |
| `live_is_song_change` | `listener.live_is_song_change` | Starts `lookahead_seconds` countdown timer in `transitions/director.py`, gated by security cooldown. |
| `live_is_verse_chorus_change` | `listener.live_is_verse_chorus_change` | Starts `lookahead_seconds` structural countdown timer in `transitions/director.py`, gated by security cooldown. |
| `lookahead_seconds` | `analyzer.lookahead_seconds` | Lookahead horizon (`0.0 s` with live sound, the default; `5.0 s` as an option) used to initialize boundary countdowns. With `0.0 s` a boundary counts as arrived at once. |
| `bar_position` | `signals.bar_position` | 1 = first beat of the bar, 0 = not known. Times `one_strip_per_bar`; falls back to counting four beats. |
| `style` | `signals.style` | Changes the chance of each mode and of each transition, by their place on the map ([`transitions/when.py`](../../transitions/when.py)), at every change, also at a new song. Never starts a change, never forbids one. Pop, other and unknown change nothing. |
| `moment` | `Mode_master.moment` ([`core/Moment.py`](../../core/Moment.py)) | -1 calm, 0 normal, 1 strong: the last 8 s against the last 3 min. Used in the same way as `style`, with it. |
| `is_kick_away` | `signals.kick_present` is false | Makes `one_strip_per_bar` wait, 12 s at most. |

---

## Part B: Current internals (as built, 2026-10-30)

> This part describes the implementation inside the sealed room and its boundary glue. Sections marked **[GAP]** are not wired or not implemented yet.

Source files (first twelve inside the room, remaining outside):
[`transitions/api.py`](../../transitions/api.py) (doors & DTOs) ·
[`transitions/policy.py`](../../transitions/policy.py) (coherence policy compiler, static satisfiability & 200-cast feasibility probe) ·
[`transitions/casting.py`](../../transitions/casting.py) (joint transition caster & Gibbs refinement) ·
[`transitions/layers.py`](../../transitions/layers.py) (narrows the compiled policy to the layers of a Storage Place) ·
[`transitions/when.py`](../../transitions/when.py) (when each mode and transition comes up: style and energy of the music in the draw) ·
[`transitions/memory.py`](../../transitions/memory.py) (ring buffer & exponential variety decay) ·
[`transitions/manager.py`](../../transitions/manager.py) (decision & parameter rolling) ·
[`transitions/director.py`](../../transitions/director.py) (clock + trigger) ·
[`transitions/engine.py`](../../transitions/engine.py) (dispatcher & PNG fallback) ·
[`transitions/catalog/`](../../transitions/catalog/) (self-contained `1 transition = 1 file` shader & contract modules) ·
[`transitions/families.py`](../../transitions/families.py) (multi-family contracts & generative parameters) ·
[`transitions/stagger.py`](../../transitions/stagger.py) (tag-first staggered cohort configs) ·
[`transitions/service.py`](../../transitions/service.py) (front door) ·
[`config/modes.json`](../../config/modes.json) (mode DNA & vocabulary tags) ·
[`config/coherence_full.json`](../../config/coherence_full.json) & [`config/coherence_small.json`](../../config/coherence_small.json) (declarative coherence policies) ·
[`config/coherence_loader.py`](../../config/coherence_loader.py) (outside policy loader) ·
[`core/TransitionBridge.py`](../../core/TransitionBridge.py) (outside glue) ·
[`core/Segment.py`](../../core/Segment.py) (per-segment dual buffer + 3-layer mode handshake) ·
[`mood/api.py`](../../mood/api.py) (palettes, separate sealed sector) ·
[`modes/Mode.py`](../../modes/Mode.py) (lifecycle hooks & `transition_scale`)

---

## 1. Pipeline: how a transition happens

```
 TRIGGER                DECIDE (LocalTransitionManager + Casting)       EXECUTE
 ───────                ─────────────────────────────────────────       ───────
 Director timer   ─┐    1. evaluate_target_dna(music) → target DNA
 (20 s default)    │    2. cast_transition(policy, segs, dna, memory):
 Music triggers    ├──►    a. Zone grouping lottery (memory-decayed)
 request_next      │       b. Log-domain initial draw + Gibbs sweeps
 request_drop     ─┘       c. Anti-repeat guard → {segment: mode}
                        3. select_transition_technique(music) → {type, duration}
                        4. schedule_transition(): queue, wait for beat
                                      │
                                      ▼
                        _execute_transition(): for each non-blocked segment
                          emit SegmentOrder(segment, mode, technique, duration, mode_handshake, ...)
                          if at least 1 segment ordered:
                            memory.record(history_entry)
                            set_transition_params(roll_transition_params(primary_tech))
                            director.start_transition(cfg) → progress 0→1
                                      │
                                      ▼
                        TransitionBridge.apply_orders() → Segment.change_mode()
                        Segment.update() each frame:
                          if mode_handshake: call on_transition_exit(prog) / on_transition_enter(prog)
                          render old + new mode → TransitionService.blend()
                          at passation completion: copy dual_rgb_list → rgb_list, terminate old mode
```

Timing rules in `LocalTransitionManager.update(dt, music)`:
- A queued transition is held while the Director is already in `TRANSITION_DUAL`.
- It fires when `music.beat_phase < 0.05` (with `beat_trust >= 0.20`) **or** `music.is_beat` **or** after a 1.2 s timeout. (This is "next beat", not a true bar downbeat. The analyzer contract forbids bar assumptions.)
- `quantize_downbeat=False` (used by `request_drop` and music-driven boundary triggers) fires immediately.
- History is recorded into `TransitionMemory` **only** when `_execute_transition()` actually emits orders (or during `allocate_initial()`), never when a queued transition is overwritten before firing.
- If all segments are blocked (`is_blocked=True`) or no segments are installed, no `SegmentOrder` is emitted and `director.start_transition()` is not called (`state` remains `PASSATION`).

---

## 2. Inputs: what it needs (via `MusicSnapshot`, `InstallationSnapshot`, and `configure(policy)`)

| Decision | Variables read | How |
| :--- | :--- | :--- |
| **Target DNA** (what the music wants) | `energy`, `salience`, `beat_trust`, `novelty`, `tension`, `is_drop_impact`, `is_syncopated` | `energy = energy`; `punch = 1.0 if drop else 0.6·salience + 0.4·energy`; `rhythm = 0.7·beat_trust + 0.3·salience`; `complexity = 0.4·novelty + 0.3·tension + (0.3 if syncopated else 0.1)`. |
| **When it comes up** (modes and transitions) | `style`, `moment`, `set_when(effects, transitions)` | Each mode and each transition has a `When` (`style` -2 rock to 2 electronic, `moment` -1 calm to 1 strong, `techno` for techno alone). Its chance is multiplied by `exp(0.7 · (±style + moment_heard · moment))`. One alone never takes more than 18 % of what the music shares out, or 2.5 equal shares among few. Nothing is forbidden. `chances()` and `transition_shares()` give these numbers to the app. |
| **Zone Groupings & Rules** | `configure(policy)` (`settings`, `zones`, `rules`) | Compiled and validated by `transitions/policy.py` against `SegmentDescriptor` and `ModeProfile`. |
| **Technique** | `is_drop_impact`, `energy`, `is_rhythmic`, `salience` | See §3.3. |
| **Beat alignment** | `beat_phase`, `beat_trust`, `is_beat` | See §1. |
| **Musical triggers & lookahead** | `live_is_song_change`, `live_is_verse_chorus_change`, `is_song_change`, `is_verse_chorus_change`, `lookahead_seconds`, `drop_countdown`, `is_drop_imminent`, `scene`, `is_drop_impact` | Tracked by `director.update(dt, music)`, see §4. |
| **Mode Profiles** | `ModeProfile` (`name`, `dna`, `tags`) from `config/modes.json` | 4-float DNA tuple `(energy, punch, rhythm, complexity)` + vocabulary tags (`lead`, `axis`, `form`, `origin`, `color`, `layer`). |
| **Geometry & Tags** | `SegmentDescriptor` (`name`, `id`, `orientation`, `tags`, `available_modes`, `active_mode`, `is_blocked`) | Segment tags (`tier:*`, `half:*`, `pos:*`, `size:*`, plus implicit `orientation:*`) drive both policy rules and stagger ordering. |

**[GAP]** Analyzer gradients (`salience_gradient`, `power_gradient`, `is_structural_cut`) and `is_silent` are not consumed by the transition sector yet.

---

## 3. Decisions: what is chosen

### 3.1 Joint Transition Casting (`transitions/casting.py`)
Every transition (and startup `allocate_initial`) executes a 6-step joint cast over the compiled `CompiledPolicy`:
1. **Zone Grouping Lottery:** Each zone draws a grouping (partition of segments into unison groups $G_1, \dots, G_k$) with weights decayed by `TransitionMemory.grouping_weight()`.
2. **Blocked & Pinned Segments as Fixed Placements:** Any segment with `is_blocked=True` keeps its `active_mode`, counts toward `maxDifferentModes`, and participates in rule evaluation. When a **partial re-roll** is triggered (via `settings.partialRerollProb` or `max_reroll_groups`), all but 1–2 free groups are also pinned to their current `active_mode` and omitted from `orders_by_segment_name` so the installation evolves gradually.
3. **Initial Feasible Draw (Log-Domain) & Wildcard:** Groups are ordered randomly with retries. Candidate modes are scored in log space using $\log \text{musicFit}(m, \text{targetDNA}) + \log \text{ruleMultiplier} + \log \text{varietyFactor}$. With probability `settings.wildcardProb` (or `wildcard=True`), soft rules (`rule.weight`) are ignored for that cast so unexpected combinations can surface while **hard `forbid` rules remain strictly enforced**.
4. **Gibbs Refinement (`N_SWEEPS = 3`):** Each sweep resamples single groups and performs a **joint mode-class move** across all non-blocked/non-pinned groups sharing a mode so multi-group recipes remain reachable even when `maxDifferentModes` is full.
5. **Anti-Repeat Guard (`MAX_REDRAWS = 5`):** Redraws if the resulting assignment is identical to the immediately preceding transition.

### 3.2 Declarative Policy Compilation (`transitions/policy.py`)
`compile_policy(raw_dict, segments, modes)` validates:
- **Zone partitions:** Every grouping in a zone must be a disjoint, complete partition of the zone's segments.
- **Rule clauses (`when`):** Clauses match `at` (segment ID, zone name, `orientation:*`, or segment tag) and `mode` / `tag` with `match: "any"` (default) or `match: "all"`. Rules specify either `"effect": "forbid"` or a positive `"weight"`.
- **Static & Monte Carlo Feasibility:** Checks per-group non-empty allowed modes and runs a 200-cast seeded feasibility probe (`seed=0xC0FFEE`) per grouping. Raises `PolicyError` on any violation and emits `PolicyWarning` on neutral weights (`1.0`) or unused mode tags.

### 3.3 Which transition technique (one for the whole installation by default)

Deterministic baseline classifier (`select_transition_technique`), evaluated top to bottom:

| Condition | Technique | Engine `type` | Duration |
| :--- | :--- | :--- | :-: |
| `is_drop_impact` or `energy ≥ 0.85` | `transient_blip` | `explosion` | 2.4 s (`MIN_SHOWSTOPPER_DURATION >= 1.5 s`) |
| `is_rhythmic` (GROOVE/DROP_IMPACT) or `salience ≥ 0.50` | `directional_wipe` | `vertical_wipe` | 2.0 s |
| otherwise | `smooth_cosine_crossfade` | `fade_in_out` | 2.0 s |

When scheduling automatic transitions (`roll_auto_transition_technique`), `LocalTransitionManager` draws, never the same twice in a row, from the transitions that have a place on the map (`when=` in their file of `transitions/catalog/`), or from those the scene allows. The style and the energy of the music make some more likely ([`transitions/when.py`](../../transitions/when.py)). A change of some strips only leaves out the sharp ones and those drawn over the whole room. A transition without `when` plays only when a scene or a person names it.

Engine types available in `transitions/catalog/` (dispatched by `transitions/engine.py`):
- **3-Act Theatrical Showstoppers (`transitions/catalog/`):** `explosion` (2.4 s, inward implosion rings $\to$ blackout $\to$ radial shockwave), `supernova` (3.4 s, Doppler violet event horizon $\to$ strobing core singularity $\to$ dual-wave cyan + gold plasma detonation), `spiral` (3.2 s, multi-arm logarithmic vortex spin-up $\to$ eye of the storm $\to$ spiral shockwave unwind), `shatter_ice` (3.2 s, flash-freeze crystal $\to$ fault-line cracks $\to$ gravity shard collapse), `tesla_arc` (2.8 s, yellow spark drain $\to$ downward yellow-gold lightning strikes charging floor capacitor $\to$ vertical plasma surge), `liquid_geyser` (3.4 s, top-to-bottom meniscus drain $\to$ hydraulic splash bounce $\to$ rising tide fill), `pendulum_sweep` (3.2 s, stage dim $\to$ fiery eraser swing $\to$ prismatic painter return swing), `fuse_detonate` (3.0 s, dark silhouette $\to$ burning gunpowder fuse $\to$ backfire detonation).
- **Classic & Spatial 2D (with Dark-Trench Wipes):** `fade_in_out` (`fade_to_black`, `smooth_cosine_crossfade`, `cosine_fade`), `global_change`, `vertical_wipe` (2.0 s), `wipe_left_to_right` (2.2 s), `wipe_right_to_left` (2.2 s), `box_wipe` (2.2 s), `gravity_drop` (2.8 s), `weird_glitch` (2.2 s), plus PNG-mask fallback.
- **Photonic & Organic Dissolves:** `ember_dissolve` (2.2 s, per-LED spatial noise threshold + blackbody gold/amber spark edge), `luma_melt` (2.0 s, luminance-keyed takeover where bright pixels break through first), `breath_dip` (2.4 s, parabolic breath valley with suspense blackout).
- **1D Strip-Intrinsic Sweeps:** `silk_wipe`, `silk_wipe_reverse` (1.8 s, 1D smoothstep wipe along index $u \in [0, 1]$ with specular leading crest), `iris_open`, `iris_close` (1.8 s, symmetric center-out / edges-in aperture along each strip), `zipper_merge` (2.8 s, 3-Act mechanical unzip to black sockets $\to$ interlocking teeth slide $\to$ seam lock flash).
- **Kinetic & Physics:** `collider` (3.0 s, 3-Act vacuum drain + twin cyan/magenta energy packets accelerating from opposite ends $\to$ trembling white-violet core criticality $\to$ dual shockwave eruption), `prism_sweep` (2.0 s, chromatic RGB phase-split wave), `flash_cut` (0.8 s, instant mode swap masked by an exponential photographic flash).
- **Rhythmic & DJ Cuts:** `staccato_shutter` (1.2 s, accelerating rhythmic square-wave gate between old and new modes), `transformer_cut` (1.4 s, turntablist chop stutter cut).
- **Musical walk:** `one_strip_per_bar` (`transitions/walk.py`, 0.4 s a strip): one strip passes to the new look on the first beat of each bar, in a walk around the room (11 bars). Waits up to 12 s while the kick is away; counts four beats when the bar is not known. The timer picks it for one timed change in five, on a groove whose bar is known; a song change, drop, request, HOLD or Storage Place ends it, a new part or the timer does not. Each step is its own one-segment `TransitionOrders`; `is_pending` stays true until the last one.

All selectable names are exported in `transitions.api.AVAILABLE_TRANSITIONS`.

### 3.4 Multi-Family Transition Contracts & Generative Parameters (`transitions/families.py`)

Each transition in `TRANSITION_FAMILIES` belongs to a `frozenset` of one or more abstract `TransitionFamily` contracts. Family memberships govern both **generative parameter rolling** (`roll_transition_params(technique)`) and **choreography compatibility** (`is_staggerable(technique)`, `get_allowed_stagger_patterns(technique)`):

| Family (`TransitionFamily`) | Contract Meaning & Rolled Parameters | Member Transitions |
| :--- | :--- | :--- |
| `ROOM_EPI_2D` | 2D room-space radial/angular transition around an architectural epicenter inside the chandelier core (`epicenter_x ∈ [0.46, 0.78]`, `epicenter_y ∈ [0.38, 0.64]`, `spiral_sign ∈ {-1, +1}`, `spiral_arms ∈ {2, 3}`). Always `SIMULTANEOUS` across segments. | `explosion`, `transient_blip`, `supernova`, `spiral`, `tesla_arc`, `pendulum_sweep`, `box_wipe`, `weird_glitch` |
| `ROOM_SWEEP_2D` | 2D room-space plane, pendulum, fluid, or gravity sweep (`beam_thickness ∈ [0.10, 0.24]`, `trench_width ∈ [0.12, 0.22]`). Non-staggerable except `vertical_wipe` / `directional_wipe`. | `shatter_ice`, `liquid_geyser`, `pendulum_sweep`, `vertical_wipe`, `directional_wipe`, `wipe_left_to_right`, `wipe_right_to_left`, `gravity_drop` |
| `STRIP_SWEEP_1D` | 1D strip-intrinsic directional wipe or mechanical interlock (`edge_width ∈ [0.10, 0.22]`, `teeth_count ∈ {3, 4, 5}`, `reverse`). | `silk_wipe`, `silk_wipe_reverse`, `prism_sweep`, `zipper_merge`, `fuse_detonate` |
| `STRIP_FOCAL_1D` | 1D strip-intrinsic focal/aperture/collider transition around a dynamic strip coordinate (`focal_u ∈ [0.28, 0.72]`). | `iris_open`, `iris_close`, `collider`, `fuse_detonate` |
| `STAGGERABLE` | Eligible for per-segment stagger offsets (`CASCADE_DOWN/UP`, `CENTER_OUT`, `ALTITUDE_CASCADE_DOWN/UP`, `BAY_WAVE_LR/RL`, `COHORT_COMPLEMENTARY`). | All 1D strip, organic, and rhythmic cut transitions + `vertical_wipe` |
| `STOCHASTIC_ORGANIC` | Per-LED or 2D cell spatial hash permutation (`seed ∈ [0, 99.9]`, `spark_intensity ∈ [0.85, 1.25]`). | `shatter_ice`, `tesla_arc`, `fuse_detonate`, `ember_dissolve`, `luma_melt`, `weird_glitch`, `global_change` |
| `RHYTHMIC_CHOP` | Beat/sub-beat stutter, arc jump, & flash parameters (`chop_count ∈ {3, 4, 5}`, `flash_decay ∈ [4.5, 7.5]`). | `flash_cut`, `staccato_shutter`, `transformer_cut`, `explosion`, `supernova`, `tesla_arc` |
| `MODE_COOPERATIVE` | Activates `SegmentOrder.mode_handshake = True` so outgoing/incoming modes physically wind down and bloom in via `on_transition_exit` / `on_transition_enter`. | Organic dissolves, soft 1D wipes (`silk_wipe`, `prism_sweep`, `iris_*`), and 2D wipes (`vertical_wipe`, `wipe_*`, `box_wipe`, `gravity_drop`); disabled on 3-Act blackouts/showstoppers (`explosion`, `supernova`, `spiral`, `shatter_ice`, `tesla_arc`, `liquid_geyser`, `pendulum_sweep`, `collider`, `zipper_merge`, `fuse_detonate`) and hard cuts |

---

## 4. Triggers: what starts one

| Source | Path | Quantized to beat | Technique |
| :--- | :--- | :-: | :--- |
| Director timer (`auto_transition_time`, default 20 s), skipped if `locked` (locking also withdraws any queued, not-yet-started transition; a running one finishes) | `update()` (reason: `timer`) | yes | auto |
| Song change countdown arrival at speakers (`upcoming_song_change_countdown <= 0.0`) | `update()` (reason: `song_change`) | no | auto |
| Structural change countdown arrival at speakers (`upcoming_structural_change_countdown <= 0.0`) | `update()` (reason: `structural_change`) | no | auto |
| Pre-drop lookahead alignment (`drop_countdown > 0` or `scene == BUILDUP`), only with the look-ahead | `update()` (reason: `pre_drop_buildup`) | no | `explosion` ($D = \text{lookahead} / 0.80$) |
| Real-time drop impact transient (`is_drop_impact = True`), only with the look-ahead: `DROP_IMPACT` follows `BUILDUP` | `update()` (reason: `drop_impact`) | no | `explosion` 0.4 s (snaps active explosion to $\ge 0.80$) |
| UI `go_to_next_configuration` / Simulator Transition Tester | `request_next(technique=..., duration=...)` (reason: `request_next`) | yes (1.2 s beat window) | auto or explicit `technique` & optional `duration` ($N$ s) |
| UI `manual_drop` | `request_drop()` (reason: `request_drop`) | no | forced `explosion` 0.4 s |
| UI `select_transition` | retired | n/a | n/a |

Music-driven triggers execute immediately at the speaker boundary time without waiting for downbeat quantization, deferring the periodic fallback timer to avoid collisions.

---

## 5. Outputs: what it provides and what it touches

| Area | Effect |
| :--- | :--- |
| `Segment.change_mode` | Invoked by `TransitionBridge.apply_orders()`. Zero-fills `dual_rgb_list` (preventing stale buffer ghosting), starts the target mode in the secondary buffer with local timing (`duration`, `start_offset`, `technique`, `mode_handshake`), and on completion copies `dual_rgb_list → rgb_list` so stateful trails survive handoff. |
| `transitions/director.py` | `state` (`PASSATION` or `TRANSITION_DUAL`), `transition_progress` [0..1], `transition_type`, `transition_duration`, `is_in_transition`, `cooldown_remaining`. Exposed via `TransitionService.get_status()` (which also exposes `is_pending`). |
| Modes (3-Layer Cooperative Handshake) | When `mode_handshake=True`, `Segment.update()` calls `activ_mode_obj.on_transition_exit(prog)` before updating the outgoing mode and `target_mode.on_transition_enter(prog)` before rendering the incoming mode. `Mode` exposes `transition_scale` (combining quadratic exit wind-down with ease-out enter bloom) and accelerates `fade_to_black` during exit. |
| `mood.api.MoodService` | Cosine palette crossfade (default 2 s) and scene modifier smoothing (`create_mood_service(auto_scene=True)`, bound via `Mode.bind_mood_colors` and `Mode.bind_mood_modifiers`), ticked by `Mode_master` (outside the room). |

### Invariants
- One transition at a time installation-wide. The Director holds a single `state` and `transition_progress` spanning the maximum `(start_offset + duration)` of the emitted orders.
- Every non-blocked segment is retargeted on a full transition; on a partial re-roll (`partialRerollProb > 0` or `max_reroll_groups` set), only the 1–2 retargeted groups receive orders while kept groups act as fixed constraints. If all segments are blocked, no transition starts.
- The Director clock advances by `dt` in `Director.update(dt, music)`.
- Hot path: `transitions/manager.py` `update` must satisfy AXIOM-01 (≤ 0.01 ms) and AXIOM-02 (zero allocation). It is covered by `tests/transitions/test_manager.py`.

---

## 6. State of implementation

| Area | State |
| :--- | :--- |
| Mode matchmaking & Coherence Casting | Done, tested. Driven by `config/modes.json` (`dna` + `tags`), `config/segments_*.json` (`tags`), and `config/coherence_*.json` (`zones`, `rules`, `settings`) via `transitions/policy.py`, `transitions/casting.py`, and `transitions/memory.py`. |
| Zone groupings & Stagger tags | Done, tested. Zone groupings partition segments declaratively; `transitions/stagger.py` resolves tiers (`tier:*`) and halves (`half:*`) from segment tags with legacy suffix fallback. |
| Technique selection, Families & Effects | Done. 30 transitions that a person can choose (19 of them also come up by themselves, each with its place on the map) and 5 names used only by the program, all mapped across 8 `TransitionFamily` contracts (`transitions/families.py`) with dynamic generative parameter rolling (`roll_transition_params`) and the `Fake_leds.py` / `VisualizerHud.py` Transition Tester UI + left-side `SEGMENT MODES` table (`ShowControlPanel.py`). |
| Beat quantization | Done (`beat_phase < 0.05` gated by `beat_trust >= 0.20`, or `is_beat`, or 1.2 s timeout). |
| Music-driven triggers | Done (`song_change`, `structural_change`, `pre_drop_buildup`, `drop_impact`). |
| Lookahead / pre-drop scheduling | Done (`live_is_song_change`, `live_is_verse_chorus_change` countdowns and `pre_drop_buildup` duration scaling $D = \text{lookahead} / 0.80$). |
| Per-mode enter/exit behavior | Done. `Mode.py` implements `_exit_progress`, `_enter_progress`, `transition_scale`, and accelerated exit trail decay across all active modes (`Power_bar_mode`, `Middle_bar_mode`, `Extending_waves_mode`, `Shining_stars_mode`, `Impact_shockwave_mode`, etc.). |
| Per-cohort or per-segment technique or staggering | Done. Includes `SIMULTANEOUS`, `CASCADE_DOWN`, `CASCADE_UP`, `CENTER_OUT`, `COHORT_COMPLEMENTARY`, physical $Y$-altitude cascades (`ALTITUDE_CASCADE_DOWN`, `ALTITUDE_CASCADE_UP`), and horizontal bay waves (`BAY_WAVE_LR`, `BAY_WAVE_RL`), gated by `is_staggerable(technique)`. |
| Automatic palette change on transitions | **[GAP]** `PaletteRequest` door exists on `TransitionOrders`, and `TransitionBridge.apply_orders` forwards it to the mood sector, but transitions do not emit palette changes yet. Outside the transition room, `Mode_master` instantiates `create_mood_service(auto_scene=True)` and binds `Mode.bind_mood_colors` and `Mode.bind_mood_modifiers` (plus manual UI `select_mood`). |
| Dwell and cooldown policy between transitions | Done. Minimum security cooldown of 5.0 seconds enforced post-transition across timer and musical triggers; urgent drop impacts and manual UI requests bypass and reset. |
| Silence and standby behavior | **[GAP]** `MusicSnapshot.is_silent` crosses the door, but no silence/standby policy is implemented in the transition sector yet (dead `silence_*` / `is_in_standby` fields removed from `transitions/director.py`). |
| Tests | `tests/transitions/` (`test_api_contracts`, `test_policy`, `test_casting_and_memory`, `test_families_and_handshake`, `test_manager`, `test_transition_engine`, `test_transition_director`, `test_stagger`, `test_sandbox`), `test_coherence_loader`, `test_transition_bridge`, and `governance/test_transition_isolation`. |

## 7. Open design questions
1. Which musical events should trigger a transition (drop, structural cut, song change, scene change) versus the timer?
2. Should technique vary per cohort, or by `scene`, instead of one global choice?
3. Minimum dwell time between transitions, and the policy for silence.
4. Should transitions drive palette changes?
