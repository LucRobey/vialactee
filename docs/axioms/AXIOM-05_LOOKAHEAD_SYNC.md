# AXIOM-05: Predictive Lookahead & Speaker Back-Projection

**Tier:** Tier 0 (Untouchable Golden Axiom)  
**Status:** Inviolable Law  
**Enforcement:** `tests/test_listener.py`, `tests/test_oracle_analyzer.py`, `tests/test_analyzer_contract_compliance.py`, `tests/test_live_beat_planner.py`, `music/Listener.py`, `music/DyadicMetricalAudioAnalyzer.py`, `music/MultiBandOnsetAudioAnalyzer.py`, `music/LiveBeatPlanner.py`  
**Amended:** 2026-12-24, with luc's approval: live sound added (clause 5). The rule for delayed sound and the 50 ms bound are unchanged. 2026-12-31, on luc's decision of 2026-12-30: live sound is the default case and the 5-second look-ahead an option; no formula or bound changes.  

---

> **The default is live sound: no look-ahead (clause 5).** Lights, modes, transitions and the analyzer know only the sound heard so far, and everything is designed, tested, filmed and scored that way. The 5-second look-ahead (clause 2) stays in the code as an option, for places where the program plays the music itself, such as a bar. Nothing may depend on it.

## 1. Specification

1. **Audio-Visual Latency Bound:**
   Perceptual audio-visual alignment tolerance between physical speaker sound wave emission and chandelier optical flash is strictly bounded:
   $$\Delta t_{\text{AV}} < \mathbf{50.0\text{ ms}}$$
2. **Predictive Lookahead Ring Buffer (option):**
   When the program plays the sound itself and delays it (presets `spotify`, `spotify_aux`, `aux`), audio ingestion maintains a 5.0-second non-causal circular lookahead buffer. Feature extraction, onset detection, and beat tracking execute ahead of time within this lookahead horizon.
3. **Speaker Time ($T_{\text{speaker}}$) Back-Projection Formula:**
   Visual animations must never align to the raw ingest timestamp $T_{\text{ingest}}$. Phase ($\theta$) and beat arrival timestamps must be mathematically back-projected to real-world speaker cone emission time:
   $$T_{\text{speaker}} = T_{\text{ingest}} - D_{\text{net}}, \qquad D_{\text{net}} = 5.0\text{ s} - \Delta t_{\text{dynamic\_latency}} - \Delta t_{\text{hardware\_latency}}$$
   where:
   - $5.0\text{ s}$: Fixed lookahead delay buffer (the speakers emit each sample 5.0 s after capture). **Added** to the back-shift.
   - $\Delta t_{\text{dynamic\_latency}}$: **Age of the analysed audio** (`now - newest sample time` from PortAudio `inputBufferAdcTime`, plus the half-FFT-window delay). The ingest phase is already stale by this amount, so it **reduces** the back-shift.
   - $\Delta t_{\text{hardware\_latency}}$ (config keys `led_latency` and `audio_output_latency`): **Net visual lag** $= L_{\text{LED}} - L_{\text{audio out}}$, i.e. how much later the lights appear than the sound is heard (positive = lights late, so we lead). It **reduces** the back-shift. $L_{\text{audio out}}$ is not measured by the program: a Bluetooth speaker's delay is not reported by the driver, so it is given by hand, either in `audio_output_latency` or per output device in `output_latency_by_device` (`config/Configuration_manager.py` then sets `audio_output_latency` at start when the chosen output's name contains one of its keys).
   - Derivation: the sound heard at time $t$ is the music from $t - 5.0 - L_{\text{audio out}}$, the LEDs show at $t + L_{\text{LED}}$, and the ingest phase describes the music at $t - \Delta t_{\text{dyn}}$; hence $D_{\text{net}} = 5.0 - \Delta t_{\text{dyn}} + L_{\text{audio out}} - L_{\text{LED}}$.
4. **Phase Continuity Invariant:**
   The continuous phase variable $\theta \in [0.0, 1.0)$ presented to modes via `listener.beat_phase` must continuously advance relative to $T_{\text{speaker}}$ without abrupt discontinuities.
5. **Live Sound (the default: presets `mic`, `live_computer`, `live_aux`, `live_usb`):**
   The room hears the music directly, so it cannot be delayed: `lookahead_seconds` is $0$. The formula of clause 3 holds with $0$ in place of $5.0\text{ s}$, so $D_{\text{net}}$ is negative:
   $$D_{\text{net}} = -(\Delta t_{\text{dynamic\_latency}} + \Delta t_{\text{hardware\_latency}})$$
   - Each beat **must be predicted ahead**, by at least $-D_{\text{net}}$, from past sound only (`music/LiveBeatPlanner.py`) or from the operator's Tap. A flash triggered by the sound of the beat itself is always late.
   - The bound of clause 1 stays: $\Delta t_{\text{AV}} < 50.0\text{ ms}$.

---

## 2. Synchronization Pipeline

Live sound, the default:

```
Live Sound (T_ingest = T_speaker) ──► Beat Tracking on Past Sound ──► Next Beat Predicted (Δt_dyn + Δt_hw) Ahead ──► Physical LED Flash
```

With the 5-second look-ahead, as an option:

```
Raw Audio Ingestion (T_ingest)
        │
        ▼
5.0s Lookahead Ring Buffer (DSP & MIR Beat Tracking Ahead of Time)
        │
        ▼
Back-Projection Equation: T_speaker = T_ingest - (5.0s - Δt_dyn - Δt_hw)
        │
        ▼
Physical LED Flash ◄── <50ms AV Sync ──► Speaker Acoustic Waveform
```

---

## 3. Violation Conditions

- Visual modes rendering beats timed to $T_{\text{ingest}}$ rather than $T_{\text{speaker}}$.
- Audio-visual skew exceeding 50.0 ms.
- Hard phase snapping causing visible visual stutter when adjusting beat estimates.
- Delaying live sound's visuals by the 5.0 s buffer, or flashing on a live beat only after it was heard.
- A light, mode, transition or signal that works only with the look-ahead.
