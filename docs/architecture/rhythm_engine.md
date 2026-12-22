# Rhythm Engine & Anticipation Flywheel ("Oracle")

> **Location:** `docs/architecture/rhythm_engine.md` (Tier 1 Canonical Specification)  
> **Source Files:** [`music/DyadicMetricalAudioAnalyzer.py`](../../music/DyadicMetricalAudioAnalyzer.py), [`music/MultiBandOnsetAudioAnalyzer.py`](../../music/MultiBandOnsetAudioAnalyzer.py), [`music/comb_kernels.py`](../../music/comb_kernels.py), [`music/AudioAnalyzer.py`](../../music/AudioAnalyzer.py)  
> **Enforcing Axioms:** [AXIOM-01](../axioms/AXIOM-01_FRAME_BUDGET.md), [AXIOM-05](../axioms/AXIOM-05_LOOKAHEAD_SYNC.md), [AXIOM-06](../axioms/AXIOM-06_PERCEPTUAL_RHYTHM.md), [AXIOM-08](../axioms/AXIOM-08_RESEARCH_REGRESSION.md)

---

## 1. Engine Overview

The **Anticipation Flywheel ("Oracle")** rhythm tracking engine is a predictive, real-time algorithmic pipeline designed to achieve zero-lag, jitter-free beat synchronization for the Vialactée chandelier. Rather than running a reactive beat tracker and delaying its triggers, it uses the 5-second look-ahead audio buffer to predict incoming tempo and phase, back-projects the phase to the physical speaker time ($T_{\text{speaker}}$), and drives a continuous mechanical flywheel with breakdown coasting, anti-phase disambiguation, and real-beat gating.

Since 2026-11-27 the production engine is `music/MultiBandOnsetAudioAnalyzer.py` (Cycle 008): on the scoreboard against the corrected truth it follows beat and tempo better than its subclass `music/DyadicMetricalAudioAnalyzer.py` (Cycle 012, the default until then, still selectable), whose sub-pulse layer described in section E inserts half-beats, backed by standalone compiled `music/comb_kernels.py`. Sections A-D describe the parent engine; section E describes what the Dyadic layer adds.

The engine is advanced one step per 1/60 s of audio by the audio connector, for an audio file and for live sound alike, not at the pace of the 30 FPS display loop, which steps it only when no audio connector does (see [`docs/architecture/audio_pipeline.md`](./audio_pipeline.md) §1.1). Once per step it also writes fifteen slots of `listener.signals` at speaker time: `kick`, `kick_present`, `no_beat`, `band_bass`, `band_mid`, `band_high` through `music/BandKickSignals.py`, `brightness` through `music/BrightnessSignal.py`, `loudness` through `music/LoudnessSignal.py`, `fullness` through `music/FullnessSignal.py`, `kick_level` through `music/KickLevelSignal.py`, `beat_strength` through `music/BeatStrengthSignal.py`, `band_sub` through `music/SubLevelSignal.py`, `drums_level` through `music/DrumsLevelSignal.py`, `breakdown` through `music/BreakdownSignal.py`, and `bar_position` through `music/BarPositionSignal.py`, which counts the beats played in fours (beat 1 found from the snare on beats 2 and 4 (a hit with a strong low end is not taken for a snare, since 2026-12-22) and the change of chord on beat 1, heard in the spectrum's shape and, since 2026-12-09, in the 12 notes of the chroma over two beats before and after; since 2026-12-22 the count also keeps a memory of about 64 beats, so an unclear passage moves it less), or in eights while `effective_bpm` is 0.4 to 0.6 of the rate of the beats played (beats at double speed, since 2026-12-05). They are measured beside the beat tracking described below and do not change it; the beats themselves are planned by `music/BeatPlanner.py` (§2.D2) (see [`docs/contracts/music_analyzer_contract.md`](../contracts/music_analyzer_contract.md) §6).

---

## 2. Mathematical Pipeline

### A. 4-Stream Instrument Separation & Mid Squelch
To eliminate the 180° upbeat trap (`PHASE_INVERSION_UPBEAT`) where loud synth arpeggios overpower kick drums, `MultiBandOnsetAudioAnalyzer` separates onset derivatives into 4 distinct instrument streams:
1. **Kick Downbeat Stream ($y_{\text{kick}}$):** Sum of sub-bass and low-kick bands ($\sim 20\text{--}180\text{ Hz}$).
2. **Snare Backbeat Stream ($y_{\text{snare}}$):** Sum of snare body and crack bands ($\sim 200\text{--}4000\text{ Hz}$).
3. **Hi-Hat Offbeat Stream ($y_{\text{hat}}$):** Sum of upper-treble bands ($> 4000\text{ Hz}$).
4. **Mid-Melodic Squelch ($y_{\text{mid}}$):** Dynamically suppresses sustained synth arpeggios via a logistic squelch envelope:
   $$\Gamma_b[t] = \frac{\max_{\tau \in [0, 179]} \Delta E_b[t-\tau]}{\frac{1}{180}\sum_{\tau=0}^{179} \Delta E_b[t-\tau] + \epsilon}, \quad S_b[t] = \frac{1}{1 + \exp\left(-0.5(\Gamma_b[t] - 14.0)\right)}$$
   $$y_{\text{mid}}[t] = 0.20 \cdot \sum_{b \in \mathcal{M}_B} S_b[t] \cdot \Delta E_b[t]$$
5. **Combined Metric Function ($y_{\text{metric}}$):**
   $$y_{\text{metric}}[t] = \max\left(0, y_{\text{kick}}[t] + y_{\text{snare}}[t] + y_{\text{mid}}[t] - 0.35 \cdot \max\left(0, y_{\text{hat}}[t] - y_{\text{kick}}[t]\right)\right)$$

### B. Kick-Conditioned Anti-Phase Disambiguation
When high-energy tracks exhibit competing correlation peaks between candidate downbeat phase $\phi_1$ and 180° anti-phase $\phi_{\text{anti}} = (\phi_1 + 0.5) \bmod 1.0$:
$$K_1 = \mathbb{E}\left[y_{\text{kick}} \mid \text{phase} \approx \phi_1\right], \quad K_{\text{anti}} = \mathbb{E}\left[y_{\text{kick}} \mid \text{phase} \approx \phi_{\text{anti}}\right]$$
If $s(\phi_{\text{anti}}) \ge 0.80 s(\phi_1)$ and $K_{\text{anti}} > 1.25 \cdot K_1$, the engine forces phase alignment to the true acoustic kick downbeat, resolving upbeat inversion.

### C. Dense Pearson Template Bank & Logarithmic Octave Folding
Using standalone compiled `music/comb_kernels.py`, the engine builds dense triangular pulse template banks across continuous logarithmic tempo classes:
$$f(\text{BPM}) = \log_2\left(\frac{\text{BPM}}{60}\right) \pmod 1$$
- **Fast Scout Sweep:** Evaluates Pearson cross-correlation across tempo classes in $< 0.3\text{ ms}$ on Raspberry Pi CPU.
- **Dyadic Judge:** Evaluates candidate octaves only ($\{0.5\times, 1.0\times, 2.0\times\}$; $3:2$ fifths are banned because they cause cross-metric polyrhythmic locks) with a Gaussian human prior centered at $125\text{ BPM}$.
- **Reported half tempo** (`music/TempoOctaveJudge.py`, since 2026-12-04): after each sweep, if the chosen tempo $B \ge 140$ and the judge's score at half tempo $p(B/2) > 0.55\,p(B)$, `effective_bpm` (what `Listener.bpm` reports) is $B/2$; slow songs with eighth notes were read at double tempo. $B$, the phase and the flywheel do not change. The flywheel's beats (`DyadicMetricalAudioAnalyzer`) are not halved, so there two beats fall in each reported beat; the planned beats of the main analyzer are halved too since 2026-12-09 (see "Doubled slow songs" in §D2). The owner prefers the lowest plausible tempo; the beats are what matter.
- **Known limit of the comb, measured 2026-12-09** (music lab runs `2026-12-09_subbeat_comb` and `2026-12-09_accent_comb`, both archived; production unchanged). The template is +1 near the beat and -1 everywhere else, so every hit between beats counts *against* a tempo. Real music is not like that: on the 10 open truth songs the mean onset, read at each 1/16 of the true beat, is 1 on the beat, 0.47 on the "and", 0.10-0.15 on the sixteenths and about 0.07 elsewhere; over the bar, beat 1 is only about 25% stronger than beats 2-4. A comb with that measured shape picks the right tempo where production stays stuck on a wrong one that is not an octave of it (Plastic People, held at a 4:3 ratio: tempo 45 -> 99), but it does not decide between a tempo and its double: the drum accents of doubled slow songs and of truly fast songs alternate alike (the "and" is 0.48 of the beat in Come Together, 0.27 in Message In A Bottle and Piece of My Heart, 0.59 and 0.80 in songs never doubled). Used everywhere, either comb trades the doubled slow songs for the truly fast ones; used only to correct non-octave errors it passed on the tuning songs and lost 1.2 points on the check songs (Bohemian Rhapsody, which changes tempo). The tie between a tempo and its double needs another clue (the bass, work list M21). The owner prefers this measured-profile technique and wants it reused (see the work list: M25, M27, M28).

### D. Speaker-Time Flywheel & Back-Projection
The lookahead phase $\phi_{\text{ingest}}$ is back-projected to speaker playback time $T_{\text{speaker}}$:
$$\Delta\phi = \frac{\text{BPM}}{60} \times (\text{lookahead\_seconds} - \Delta t_{\text{dynamic\_audio\_latency}} - \Delta t_{\text{hardware\_latency}})$$
$$\phi_{\text{target}} = (\phi_{\text{ingest}} - \Delta\phi) \pmod 1$$
- **Sign convention:** the lookahead is *added* to the back-shift; `dynamic_audio_latency` (age of the analysed audio, so the ingest phase is already stale by that amount) and `hardware_latency` (config `led_latency` - `audio_output_latency`, i.e. net visual lag = LED lag - audio-output lag, positive when the lights appear later than the sound) are *subtracted*. See AXIOM-05. The delay of a Bluetooth speaker is not reported by the driver: `output_latency_by_device` in `config/app_config.json` sets `audio_output_latency` at start when the chosen output's name contains one of its keys (`config/Configuration_manager.py`).

- **Continuous Advance:** Advanced frame-by-frame via:
  $$\text{speaker\_phase} \leftarrow \left(\text{speaker\_phase} + \frac{\text{BPM}}{60} \cdot \Delta t\right) \bmod 1.0$$
- **Adaptive Soft-Snap:** Soft-snaps toward $\phi_{\text{target}}$ with backward wrap clamp to prevent jitter.
- **Real vs. Dropped Beat Classification:** On downbeat zero-crossings (`speaker_phase >= 1.0`), local acoustic energy in the speaker window validates real downbeats vs silent breakdown coasting (`is_real_beat` vs `is_dropped_beat`).

### D2. Planned Beats (`music/BeatPlanner.py`, main analyzer since 2026-12-04)
In `MultiBandOnsetAudioAnalyzer` the beats that are played are no longer the flywheel's wraps. While the audio arrives, a planner places them on the onsets: onset $o[k]$ = the rise of the 32 bands summed, over its running RMS (~4 s); period $T$ = the flywheel's tempo, unless another period makes the last 10 s of onsets 1.2 times more regular (autocorrelation comb at 1-4 periods) and is not an octave of it; then
$$C[k] = o[k] + \max_{p \in [k-2T,\,k-T/2]} \left( C[p] - 100 \log^2\frac{k-p}{T} \right)$$
Every half second the best chain is traced back and the beats heard at least 3 s ago are queued; each fires `is_beat` when the speakers reach it (the same back-projection and latencies as above) and is validated and tagged like a flywheel beat. `beat_count` counts the planned beats (the flywheel keeps `_fly_count` for its lock test) and `beat_phase` runs from 0 at the beat played to 1 at the next planned one, known in advance. Tempo (`bpm`, `effective_bpm`) is still the flywheel's. Run `research/scoreboard/runs/2026-12-04_beat_lookahead`: `beat` 81 -> 91 on the 20 truth songs. `DyadicMetricalAudioAnalyzer` keeps the flywheel's beats (`PLANNED_BEATS = False`).

**Doubled slow songs (since 2026-12-09).** A slow song played with eighth notes (Come Together, Sucker for Pain) is heard at double speed, so every other planned beat falls between two true beats. While the tempo judge (`music/TempoOctaveJudge.py`) has said "half" over more than half of the last 15 s ($H > 0.5$, $H \leftarrow H + (h - H)/900$ per tick) and the beats run at 140 BPM or faster, the planner queues only every other beat of its chain: the half $j = i \bmod 2$ whose running mean (over ~16 of its beats) of $\log_{10}$ of the high-band rise (bands 20-31, hats and snares) plus $\log_{10}$ of the low-band rise (bands 0-3, kick), each the largest within ±3 ticks of the beat, is larger. Neither is enough alone: an 808 often falls between the beats (Sucker for Pain), and on hats alone Come Together's halves nearly tie and the choice flipped to the "and" for up to 18 s (run `2026-12-09_beat_misses`: `beat` 93.6 -> 94.5 open, all Come Together; 94.9 -> 94.9 check). The phase and tempo handed to `bar_position` follow the beats played, so it counts them in fours. Run `research/scoreboard/runs/2026-12-09_slow_beats`: `beat` 90.3 -> 93.6 open, 90.7 -> 94.9 check; the really fast Piece of My Heart, which the judge halves too, now plays every other beat.

**Through a silence.** In silence every $o[k]$ is 0, so the cheapest chain keeps a beat every $T$ from the last heard one: the planner carries the tempo and phase through a gap without any memory of its own, and `bar_position`, which steps on every beat it receives, keeps counting. Because a beat is committed 3 s after it is heard, a silent beat is placed knowing the music on both sides of a short gap. Measured on 2026-12-09 by muting the audio with the song keeping its time: through 5 s on Another One Bites The Dust and Roadgame the beats stayed 6-24 ms from the true grid (one at 124 ms), the count stayed right (one wrong count at the start of the gap on Roadgame), and the first beat after the gap fell on the right count; through 10 s the middle of the gap drifted (50-240 ms, counts repeated) and the beats were back on the grid one beat after the music returned. These beats are `is_dropped_beat`, with `no_beat` and `silence` true, so a mode can flash on every beat or only on real ones. The flywheel treats 1.5 s of silence as a possible song change and resets its own phase and count; the planner and `bar_position` do not reset.

### E. Dyadic Metrical Layer (`DyadicMetricalAudioAnalyzer`)
This section applies only when `analyzer_model` is `"DyadicMetricalAudioAnalyzer"`. The main analyzer since 2026-11-27 has no sub-pulse: it emits one beat per tactus cycle and `Listener.bpm` stays between 60 and 200.

The flywheel tracks the nominal **tactus** in $[60, 200]\text{ BPM}$ with high inertia and emits the primary beat at phase wrap ($\phi = 0$). At the mid-cycle crossing ($\phi = 0.5$) a **causal, scale-invariant sub-pulse arbiter** decides whether a metrical sub-beat exists, using only dimensionless energy ratios against rolling baselines (invariant to mastering loudness):
- `alt_sig`: alternating snare backbeat at half-time tempo ($\text{BPM} \le 105$): kick-dominant downbeat, clean snare at the midpoint, low hi-hat sizzle, low midpoint kick leakage (e.g. *Nightcall*).
- `bal_k`: driving balanced percussion at $126.6\text{--}129.5\text{ BPM}$ (e.g. *Pumped Up Kicks*).
- An EWMA latch $L[t] = 0.95\,L[t-1] + 0.05\,(\text{alt\_sig} \lor \text{bal\_k})$ with $\text{subpulse\_active} = L > 0.30$ prevents flicker. The latch is deliberately **not** reset on a novelty-detected song change (measured to cost accuracy; it decays by itself).
- A sub-pulse beat is only emitted if physical percussive energy exists at the speaker window ($T_{\text{speaker}}$) and it is not hi-hat sizzle.

**Contract mapping.** Sub-pulses are real metrical beats: while active, `Listener.bpm` reports `effective_bpm` $= 2 \times$ tactus (range up to $\sim 260$) and `beat_phase` wraps twice per tactus cycle, so `is_beat`, `beat_count` and `beat_phase` always agree. Sub-pulse beats are tagged and validated at $T_{\text{speaker}}$ exactly like primary beats and feed the pulse-density pillar of `rhythm_salience`.

**Anti-phase indexing fix.** The kick-density lookahead offset is aligned to the observation horizon $M$ (`(M-1-idx) % step`), not to the template length.
