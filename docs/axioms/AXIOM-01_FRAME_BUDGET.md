# AXIOM-01: Real-Time Frame Budget & Execution Pacing

**Tier:** Tier 0 (Untouchable Golden Axiom)  
**Status:** Inviolable Law (budget recounted on 2026-11-28 by the owner's decision: the analyzer runs twice per display frame, in the audio task)  
**Enforcement:** `tests/governance/test_axiom_01_frame_budget.py`, `config/app_config.json`  

---

## 1. Specification

1. **Physical Visual Framerate Target:**
   The physical LED rendering pipeline targets **30.0 FPS** (33.33 ms per display frame).
2. **Two Tasks Share Each Display Frame:**
   - **The audio task** (the audio connector) steps the analyzer **60 times per second of music**, so **twice per display frame**. Each step (feature ingestion + rhythm analyzer + context) must complete in $\le \mathbf{3.5}\text{ ms}$ on ARM Cortex-A72 (Raspberry Pi 4B); the rhythm analyzer's own share of a step is capped at 3.0 ms (AXIOM-08).
   - **The display loop** (`core/Mode_master.py`: active mode rendering across all segments + spatial blending/transitions + UDP network packetization) must complete in $\le \mathbf{16.5}\text{ ms}$ per frame, and never exceed **20.0 ms** (the alert threshold).
3. **Execution Bound on Target Hardware:**
   Total compute per display frame across both tasks must stay $\le \mathbf{23.5}\text{ ms}$ on ARM Cortex-A72.
4. **Headroom Reserve:**
   A minimum timing margin of **9.83 ms (29.5%)** is permanently reserved for Linux kernel scheduling, ALSA audio buffer reads, thread context switches, and network I/O. (Until 2026-11-28 this axiom counted one audio step per frame and stated a 13.33 ms, 40% reserve. With an audio file the analyzer already ran twice per frame; on live sound it does since 2026-11-27.)
5. **ODF Sampling Decoupling:**
   The internal audio onset feature extractor in `music/MultiBandOnsetAudioAnalyzer.py` (and `music/DyadicMetricalAudioAnalyzer.py`, built on it) samples at **60.0 Hz** to preserve sub-millisecond temporal resolution for onset detection, while visual rendering paces at **30.0 FPS**. One-frame signals are held for the display loop (`docs/contracts/music_analyzer_contract.md` §1.1).
6. **Configuration Alignment:**
   `config/app_config.json` must declare `"target_fps": 30` and `"alert_threshold_ms": 20.0`. Contradictory settings (e.g. 60 FPS visual targets) violate this axiom.

---

## 2. Mathematical Budget Breakdown

$$\begin{aligned}
T_{\text{frame}} &= 33.33\text{ ms} \quad (30\text{ FPS}) \\
T_{\text{audio}} &\le 2 \times 3.5 = 7.00\text{ ms} \quad (\text{two analyzer steps}) \\
T_{\text{display}} &\le 16.50\text{ ms} \\
T_{\text{compute\_budget}} &\le 23.50\text{ ms} \\
T_{\text{margin}} &\ge 9.83\text{ ms} \quad (29.5\%)
\end{aligned}$$

Expected component allotments on ARM Cortex-A72, per display frame:
- **Audio DSP & Feature Extraction:** $\le 3.5\text{ ms}$ per analyzer step, two steps: $\le 7.0\text{ ms}$
- **Segment Modes Rendering (up to 11 segments):** $\le 10.0\text{ ms}$
- **Spatial Transitions & Blending:** $\le 3.5\text{ ms}$
- **Hardware Packaging & Network Push:** $\le 3.0\text{ ms}$
- **Total Compute:** $\le 23.5\text{ ms}$

None of these figures has been measured on the Raspberry Pi since the analyzer gained its six signals (2026-11-27). On a desktop PC one whole analyzer step takes about 0.3 ms to 0.6 ms.

---

## 3. Violation Conditions

- Any single analyzer step exceeding 3.5 ms, or any display-loop frame exceeding 20.0 ms, during steady-state rendering.
- `app_config.json` declaring `target_fps` other than 30 or `alert_threshold_ms` other than 20.0.
- Synchronous blocking calls (such as `time.sleep()`, file read/write, synchronous HTTP) occurring inside the visual rendering loop.
