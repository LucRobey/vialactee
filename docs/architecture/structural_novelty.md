# Structural Novelty & Music Event Detection

> **Location:** `docs/architecture/structural_novelty.md` (Tier 1 Canonical Specification)  
> **Source Files:** [`music/StructuralNoveltyDetector.py`](../../music/StructuralNoveltyDetector.py), [`music/RhythmConfig.py`](../../music/RhythmConfig.py)  
> **Enforcing Axioms:** [AXIOM-01](../axioms/AXIOM-01_FRAME_BUDGET.md), [AXIOM-06](../axioms/AXIOM-06_PERCEPTUAL_RHYTHM.md)

---

## 1. Overview

The `StructuralNoveltyDetector` module analyzes audio streams to understand musical macro-structures in real time. It autonomously identifies **Verse/Chorus transitions**, **Song Changes** (both sharp cuts and seamless DJ crossfades), and **Acoustic Silence Drops**.

It achieves this by continuously tracking the mathematical tension between Short-Term Memory (STM) and Long-Term Memory (LTM) across both **timbral texture** and **instantaneous power**.

---

## 2. Core Novelty Metrics

### Timbre Novelty
Calculated across the 16 Mel frequency bands (`AudioIngestion.band_proportion`):
- **STM (`stm_retention_base = 0.98`):** Represents immediate sonic texture (~0.5s half-life).
- **LTM (`ltm_retention_base = 0.9985`):** Represents recent baseline texture (~8.0s half-life).
- **Novelty:** Euclidean distance between normalized STM and LTM vectors.

### Power Novelty
Calculated from smoothed total volume (`AudioIngestion.smoothed_total_power`):
- Percentage difference between STM energy and LTM energy. Detects both sudden explosive energy bursts and dramatic breakdowns.

### Combined Novelty Function
$$\text{Novelty}_{\text{combined}} = \text{Novelty}_{\text{timbre}} + 0.20 \times \text{Novelty}_{\text{power}}$$

---

## 3. Dynamic Asserved Envelopes & Event Classification

To guarantee robust event detection across varying genres and production volumes without hardcoded thresholds, the engine normalizes the combined novelty inside **Local Max (LM)** and **Global Max (GM)** tracking envelopes:

1. **New part (`is_verse_chorus_change = True`):**
   - Fires when the normalized asserved novelty breaches `section_novelty_asserved_th` (0.80): the sound of the last second differs clearly from the last 11 s.
   - At least 20.0 s after the last new part or new song (`structural_cooldown_seconds`).
   - Multiplies Global Max by 1.5x (`gm_shock_multiplier`) to absorb subsequent drop shocks.
   - Changes two groups of segments, not the whole chandelier (`PART_REROLL_GROUPS` in `transitions/service.py`). A room effect covers everything, so there everything changes.
   - The start of another song mixed over this one looks the same, so a DJ mix gives new parts and no new song. Until 2026-12-26 this event was called a new song: 310 false ones in 69 songs.
2. **New song (`is_song_change = True`):**
   - Fires when the sound input stays under `silence_db` (-55 dB) for 1.0 s (`silence_threshold_seconds`), once per silence. Inputs that have no level use `silence_power_threshold` (5.0) on the audio power.
   - Triggers `CHILL` scene / mode transition and resets beat phase.
