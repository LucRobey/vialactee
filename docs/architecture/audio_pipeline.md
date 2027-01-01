# Audio Pipeline & Feature Extraction Architecture

> **Location:** `docs/architecture/audio_pipeline.md` (Tier 1 Canonical Specification)  
> **Source Directory:** [`music/`](../../music/) (Front Door: [`music/api.py`](../../music/api.py), Contract: [`docs/contracts/music_analyzer_contract.md`](../contracts/music_analyzer_contract.md))  
> **Audio Connector:** [`connectors/Local_Microphone.py`](../../connectors/Local_Microphone.py)  
> **Enforcing Axioms:** [AXIOM-01](../axioms/AXIOM-01_FRAME_BUDGET.md), [AXIOM-02](../axioms/AXIOM-02_ZERO_ALLOCATION.md), [AXIOM-05](../axioms/AXIOM-05_LOOKAHEAD_SYNC.md), [AXIOM-09](../axioms/AXIOM-09_PLATFORM_AGNOSTIC_DSP.md)

---

## 1. Pipeline Overview

The audio pipeline transforms raw acoustic PCM stream data into mathematically structured, frequency-separated energy features for both visual animation modes and rhythm analysis.

```mermaid
graph LR
    PCM["Raw PCM Stream<br/>(44.1 kHz, Mono/Stereo)"] --> FFT["Vectorized rFFT<br/>(np.fft.rfft, 4096 pts)"]
    FFT --> DualMel["Dual-Resolution Mel Filterbanks"]
    DualMel --> Bands16["16 Mel Bands<br/>(Visual Modes)"]
    DualMel --> Bands32["32 Mel Bands<br/>(Rhythm Onsets)"]
    FFT --> Chroma["12-Note Chromagram<br/>(Pitch Analysis)"]
    Bands16 --> ADSR["Vectorized ADSR Envelopes<br/>(Attack/Decay Smoothing)"]
    ADSR --> DelayQueue["Delay Queue: empty with live sound,<br/>5.0s with the look-ahead (Listener Facade)"]
    DelayQueue --> VisualModes["Visual Modes (Segment.rgb_list)"]
    Bands32 --> MultiBand["MultiBandOnsetAudioAnalyzer (main analyzer)"]
```

### 1.1 Who Advances the Analyzer: the Audio, Never the Display Loop

The rhythm analyzers count time in ticks of 1/60 s (`odf_fps = 60.0`): their memory of the last seconds, their tempo templates and the place of each beat assume exactly 60 ticks per second of music. The display loop ([`core/Mode_master.py`](../../core/Mode_master.py)) runs at `target_fps` (30) and must not be what ticks them.

* **Audio file** ([`connectors/Local_AudioFile.py`](../../connectors/Local_AudioFile.py)): `advance_ingest_frame` makes one tick (`process_raw_audio` + `listener.update(fixed_dt=1/60)`) per 735 samples of playback.
* **Live sound: Spotify, aux, microphone** ([`connectors/Local_Microphone.py`](../../connectors/Local_Microphone.py)): `step_analyzer` makes one tick per 735 samples received from the sound card, on the window ending at that sample, and adds the audio received after the window to `dynamic_audio_latency`.
* **The computer's own sound** ([`connectors/Computer_sound.py`](../../connectors/Computer_sound.py), preset `live_computer`): recorded by WASAPI loopback, brought to 44,100 Hz, and handed to `Local_Microphone` as if from a sound card. Windows sends nothing while nothing plays, so silence is sent instead: the analyzer never stands still.
* All set `listener.is_externally_clocked = True`, which tells `Mode_master` not to call `listener.update()` itself. When no connector clocks the listener (no audio device), `Mode_master` ticks it once per loop.

**When the sound stops (live sound, since 2026-12-25).** The clock never stops. After 0.25 s without data from the sound card, `Local_Microphone` gives the analyzer silence instead, in real time, whether the music is paused (Windows sends nothing for the computer's own sound), the cable is out or the card is gone. Another task watches the input: when it stops, or gives nothing for 1 s, it is closed and opened again every second, with the list of devices read again and the same device found by its name, never another one in its place. All of this happens on one thread of its own ([`connectors/AudioThread.py`](../../connectors/AudioThread.py)), so the lights never wait for the sound card. `listener.sound_heard` turns `False` and the calm look comes ([`core_orchestrator.md`](./core_orchestrator.md) §2.2). Test: `python tools/no_sound_trial.py`.

Until 2026-11-27 the live connector left the ticking to the display loop; measured offline on 20 tracks, beats scored 22 instead of 77 (`research/scoreboard/runs/live_path/LIVE_PATH.md`). Guarded by `tests/test_local_microphone_clock.py`.

One-frame signals (`is_beat`, `is_real_beat`, `is_dropped_beat`, the structural change flags, `context.is_drop_impact`, the event slots of `listener.signals`) are raised for a single 1/60 s tick. A 30 FPS reader would see about half of them, so the `Listener` holds them: the display loop calls `listener.begin_display_frame()` once per frame, before the modes draw, and each event is then visible for exactly one display frame (contract §1.1, `music/MusicSignals.py` `DisplayHold`, `tests/test_listener_display_hold.py`).

---

## 2. Ingestion & Dual-Resolution Mel Filterbanks

Implemented in `music/AudioIngestion.py`:
1. **Windowing & FFT:**
   - Real FFT (`np.fft.rfft`) computed on 4096-sample audio frames (`buffer_size = 4096`, yielding 2049 frequency bins) with Hanning windowing.
   - Vectorized matrix multiplications map power spectrum bins into Mel frequency bins.
2. **Dual-Resolution Mel Filterbanks:**
   - **16 Bands (`fft_band_values`):** Default visual Mel filterbank fed into lighting modes in `modes/` (Sub-bass through Air).
   - **32 Bands (`multiband_fft_values`):** Fed into `MultiBandOnsetAudioAnalyzer` (the main analyzer) to isolate fine-grained transients:
     - Sub-bass: 20–80 Hz
     - Kick fundamental: 60–120 Hz
     - Snare body and crack: 200–4000 Hz
     - Hi-hat shimmer: 8–16 kHz
3. **12-Tone Chromagram:**
   - Pre-computed pitch matrix maps spectral bins ($f > 30\text{ Hz}$) to the 12 chromatic semitones (C, C#, D, ..., B), smoothed with fast-attack/slow-release ADSR (`smoothed_chroma_values`).
   - Exposed on `Listener` for pitch-aware consumers and developer studio visualization (`music_studio.py`, `mode_studio.py`).

---

## 3. The Delay Queue (Option: 5.0-Second Lookahead)

**Live sound is the default:** `fakeDelay` is 0, the queue holds nothing back, $T_{\text{ingest}}$ and $T_{\text{speaker}}$ are the same instant, and beats and kicks are guessed ahead from the past (`rhythm_engine.md` §2.D3). A song file played live is fed so that the analyzer's window ends at the sound heard now.

With the presets `spotify`, `spotify_aux` and `aux`, implemented in `music/Listener.py`:
- Ingested audio is held in a 5.0-second FIFO circular queue.
- Rhythm tracking and novelty detection operate on the incoming live head of the audio ($T_{\text{ingest}}$).
- Visual animations receive the delayed audio features ($T_{\text{ingest}} - 5.0\text{ s}$), aligning visual animations with physical speaker output cone arrival time ($T_{\text{speaker}}$).
- Adheres strictly to **AXIOM-05 (Audio-Visual Latency Bound $< 50\text{ ms}$)**.

---

## 4. Sealed Sector Modules (`music/`)

`music/` is a sealed sector governed by [`docs/contracts/music_analyzer_contract.md`](../contracts/music_analyzer_contract.md) and enforced by `tests/governance/test_music_isolation.py`. Production code outside `music/` imports **only** from [`music.api`](../../music/api.py).

| Module | Role |
| :--- | :--- |
| [`music/api.py`](../../music/api.py) | **Front Door:** Re-exports `Listener`, `ANALYZER_REGISTRY`, `DEFAULT_ANALYZER_MODEL`, `resolve_analyzer_class`, `MusicalScene`, `MusicalContextEngine`, `MusicSignals`, `ListenerProtocol`, and `MusicalContextProtocol`. |
| [`music/Listener.py`](../../music/Listener.py) | Lookahead delay ring buffer + speaker-time facade + `ANALYZER_REGISTRY`. |
| [`music/AudioIngestion.py`](../../music/AudioIngestion.py) | Vectorized 4096-pt rFFT, 16-band & 32-band Mel filterbanks, 12-bin chromagram, energy from 20 to 60 Hz (`sub_mean_square`) and power of the eleven frequencies from 54 to 162 Hz (`bass_powers`), 120 fine bands, quarter tones from 180 to 4070 Hz and wider ones up to 12 kHz (`note_bands`), the first two since 2026-12-22, ADSR & GM/LM normalization. |
| [`music/SoundPresence.py`](../../music/SoundPresence.py) | `sound_heard` of the `Listener`: is there any music at all, or only silence or the hum of an unplugged cable. |
| [`music/BaseAudioAnalyzer.py`](../../music/BaseAudioAnalyzer.py) | Abstract base contract for all rhythm analyzers. |
| [`music/MusicSignals.py`](../../music/MusicSignals.py) | Truth-mirrored signal record (`listener.signals`): one slot per value of the source of truth, `None` until produced. |
| [`music/DyadicMetricalAudioAnalyzer.py`](../../music/DyadicMetricalAudioAnalyzer.py) | Selectable, the default until 2026-11-27: `MultiBandOnsetAudioAnalyzer` plus a dyadic metrical hierarchy + causal sub-pulse arbiter on top of the 32-band engine. |
| [`music/BandKickSignals.py`](../../music/BandKickSignals.py) | Band levels (`band_bass`, `band_mid`, `band_high`), `kick`, `kick_present` and `no_beat` of `listener.signals`, measured when the audio arrives and written at speaker time, on the tick closest to the look-ahead (`no_beat` reads the attack share of the lowest bands from [`music/LowAttackShare.py`](../../music/LowAttackShare.py)); called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/LiveKick.py`](../../music/LiveKick.py) | The same `kick` and `kick_present` when the sound is live (look-ahead under 1 s): the next kick is guessed from the kicks 2, 4, 8 and 16 beats before (`rhythm_engine.md` §2.D3). |
| [`music/LiveSnare.py`](../../music/LiveSnare.py) | The same `snare` when the sound is live: guessed ahead like the kick. |
| [`music/LiveBreakdown.py`](../../music/LiveBreakdown.py) | The same `breakdown` when the sound is live: the deep sound of the kick says at once that it left or came back. |
| [`music/BrightnessSignal.py`](../../music/BrightnessSignal.py) | `brightness` of `listener.signals` (where the weight of the sound sits between low and high frequencies, from the 32 bands), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/FullnessSignal.py`](../../music/FullnessSignal.py) | `fullness` of `listener.signals` (share of eight octaves that are busy, each against its own usual loud level learned while listening), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/KickLevelSignal.py`](../../music/KickLevelSignal.py) | `kick_level` of `listener.signals` (how loud the kick drum is: how far the three lowest bands stand above their bed, plus an envelope that jumps at each confirmed kick and falls 200 dB a second), measured when the audio arrives and written at the tick closest to speaker time; called once per tick after the kick finder (contract §6). |
| [`music/BeatStrengthSignal.py`](../../music/BeatStrengthSignal.py) | `beat_strength` of `listener.signals` (how hard the drums hit around now: the rise of the four lowest bands, its largest value within 67 ms either side, under the 95th percentile of the heard level, which fades over a minute; 0 at 12 dB under it since 2026-12-22, 1 at 3 dB under), measured when the audio arrives and written at the tick closest to speaker time; called once per tick after the onset flux (contract §6). |
| [`music/BeatPlanner.py`](../../music/BeatPlanner.py) | The beats the main analyzer plays (`is_beat`, `beat_count`, `beat_phase`, since 2026-12-04): planned while the audio arrives on the summed rise of the 32 bands by dynamic programming, with the flywheel's tempo unless another period is clearly more regular over 10 s; committed 3 s after they are heard and fired when the speakers reach them; on slow songs the tempo judge halves (beats at 140 BPM or more), every other beat only, the half with the most hats, snares and kick together (since 2026-12-09); called once per tick right after the flywheel (`rhythm_engine.md` §2.D2). |
| [`music/LiveBeatPlanner.py`](../../music/LiveBeatPlanner.py) | The same beats when the sound is live (preset `mic`, look-ahead under 1 s): the next beat is guessed from the ones heard and fired early enough for the lamps to light on it (`rhythm_engine.md` §2.D3). |
| [`music/TapTempo.py`](../../music/TapTempo.py) | The Tap key: period and position of the beats someone taps, pulled by the music near them; used by `LiveBeatPlanner` until Auto or a silence. |
| [`music/BarPositionSignal.py`](../../music/BarPositionSignal.py) | `bar_position` of `listener.signals` (where the latest beat sits in a bar of four: the beats played counted in fours, beat 1 found by a four-state tracker from the snare rise on beats 2 and 4 (less a strong low hit, since 2026-12-22) and the change of the spectrum's shape and, since 2026-12-09, of the 12 notes on beat 1, with a memory of about 64 beats since 2026-12-22, looking at the beats predicted in the look-ahead; where the tempo judge reports half the rate of the beats played, an eight-state count holds each position over two beats), band onsets measured when the audio arrives, the count kept at speaker time and switched 3 ticks before each beat; called once per tick after the flywheel (contract §6). |
| [`music/TempoOctaveJudge.py`](../../music/TempoOctaveJudge.py) | The tempo reported as `bpm`: half of the analyzer's tempo when it is 140 BPM or more and half of it fits the onsets nearly as well (the judge's own score); decided after each tempo sweep by `MultiBandOnsetAudioAnalyzer`. Beats are not touched. |
| [`music/LoudnessSignal.py`](../../music/LoudnessSignal.py) | `loudness` of `listener.signals` (level of the whole mix on a fixed dB scale, from the 32 bands), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/SubLevelSignal.py`](../../music/SubLevelSignal.py) | `band_sub` of `listener.signals` (level under 60 Hz on a fixed dB scale, from `AudioIngestion.sub_mean_square`), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/DrumsLevelSignal.py`](../../music/DrumsLevelSignal.py) | `drums_level` of `listener.signals` (the sudden rises of the 32 bands, held and falling 55 dB a second), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/BreakdownSignal.py`](../../music/BreakdownSignal.py) | `breakdown` of `listener.signals` (no steady kick for 4 s or more once one has been heard, from the confirmed kicks of `BandKickSignals`), written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/BassLevelSignal.py`](../../music/BassLevelSignal.py) | `bass_level` of `listener.signals` (the low notes that are held, on a fixed dB scale, from `AudioIngestion.bass_powers`), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/OtherLevelSignal.py`](../../music/OtherLevelSignal.py) | `other_level` of `listener.signals` (the held part of bands 3 to 12, less what the moving shape of the spectrum says is a voice), measured when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/VocalPresentSignal.py`](../../music/VocalPresentSignal.py) | `vocal_present` of `listener.signals` (is someone singing: two small networks with memory listen 20 times a second, one to the 32 bands, one to `AudioIngestion.note_bands`, weights in `music/VocalPresentNet.npz` and `music/VocalPresentNotesNet.npz`; since 2026-12-29 they vote with the two networks of `music/FamilyEar.py`), decided when the audio arrives and written at speaker time; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/DrumsPresentSignal.py`](../../music/DrumsPresentSignal.py) | `drums_present` of `listener.signals` (are drums playing: kicks less than 2 s apart, the drums level up, and not `no_beat`), written at speaker time from the kicks and the level already heard; called once per tick, after them, by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/SnareSignal.py`](../../music/SnareSignal.py) | `snare` of `listener.signals` (a snare or a clap is hit, with its strength): a small network with memory reads the 32 bands on each tick (weights in `music/SnareNet.npz`); written at the instant of the hit with the look-ahead, 83 ms after it with live sound; called once per tick by `MultiBandOnsetAudioAnalyzer` and the models built on it (contract §6). |
| [`music/HatSignal.py`](../../music/HatSignal.py) | `hat` of `listener.signals` (a hi-hat is hit, with its strength): read from the memory of the snare network, so almost no extra work (weights in `music/HatNet.npz`); same instants as the snare: at the hit with the look-ahead, 83 ms after it with live sound; called after `SnareSignal` (contract §6). |
| [`music/BassPresentSignal.py`](../../music/BassPresentSignal.py) | `bass_present` of `listener.signals` (a bass line is playing, yes or no): the mean of the bass level over 0.5 s, yes above 0.54, no below 0.42, unchanged in between; 0.3 s late with live sound; called after `BassLevelSignal` (contract §6). |
| [`music/ChordSignal.py`](../../music/ChordSignal.py) | `chord` of `listener.signals` (the major or minor chord playing, or N): one small network used for each of the 12 roots on the 80 `semitone_bands` of `AudioIngestion`, 20 times a second; 0.3 s late with live sound; called after `LoudnessSignal` (contract §6). |
| [`music/VocalLevelSignal.py`](../../music/VocalLevelSignal.py) | `vocal_level` of `listener.signals` (how loud the singer is, 0 to 1): the fifth answer of [`music/FamilyEar.py`](../../music/FamilyEar.py), one small network that hears voice, bass, drums and the others together, 20 times a second, and also gives `bass_present` a small push. Since 2026-12-29 it is the mean of that answer and of a second copy of the network (`music/StrictEarNet.npz`), trained to fear voices that are not there; 0.2 s late with live sound (contract §6). |
| [`music/LayersSignal.py`](../../music/LayersSignal.py) | `other_present` (guitars, synths or keyboards are playing) and `layers` (how many of drums, bass, voice and others are playing, 0 to 4) of `listener.signals`: the mean of `other_level` over 1 s with two limits, then the count of the four `*_present`; 0.5 s late with live sound; called after every other `*_present` (contract §6). |
| [`music/RiserSignal.py`](../../music/RiserSignal.py) | `riser` of `listener.signals`: the middle pitch of the sound above 300 Hz has been climbing steadily for 3.5 s; 3.5 s late with live sound (contract §6). |
| [`music/BeatsPerBarSignal.py`](../../music/BeatsPerBarSignal.py) | `beats_per_bar` of `listener.signals`: 3 when the accents of the beats repeat every three beats, else 4; reads the accents of `music/BarPositionSignal.py`, so it is called after it (contract §6). |
| [`music/SectionChangeSignal.py`](../../music/SectionChangeSignal.py) | `section_change` of `listener.signals`: the eleven levels of the last 1.6 s are far from those of the 7 s before, for this song; about 1.5 s late; called after every level (contract §6). |
| [`music/StyleSignal.py`](../../music/StyleSignal.py) | `style` of `listener.signals`: rock and roll, pop, electro, techno or other, from a ready-made network of 400 styles that runs on a side thread every 2 s (`onnxruntime`; file in `~/.vialactee`, put there by [`tools/get_style_network.py`](../../tools/get_style_network.py); `None` without them). It reads the samples of the tick, `AudioIngestion.latest_audio` (contract §6). |
| [`music/MultiBandOnsetAudioAnalyzer.py`](../../music/MultiBandOnsetAudioAnalyzer.py) | **Main analyzer** (`DEFAULT_ANALYZER_MODEL` since 2026-11-27). 32-band 4-stream onset engine (`kick`, `snare`, `hat`, `mid`) + Anticipation Flywheel (stable fallback / parent engine). |
| [`music/AudioAnalyzer.py`](../../music/AudioAnalyzer.py) | Legacy single-ODF baseline analyzer. |
| [`music/comb_kernels.py`](../../music/comb_kernels.py) | Compiled NumPy pulse-template bank for Pearson tempo correlation. |
| [`music/StructuralNoveltyDetector.py`](../../music/StructuralNoveltyDetector.py) | STM/LTM structural novelty, verse/chorus change, and song-cut detection. |
| [`music/MusicalContextEngine.py`](../../music/MusicalContextEngine.py) | 3-tier visual conductor synthesizing raw DSP into `MusicalContext` (`energy`, `tension`, `scene`, badges). |
| [`music/RhythmConfig.py`](../../music/RhythmConfig.py) | Centralized DSP and flywheel constants. |
