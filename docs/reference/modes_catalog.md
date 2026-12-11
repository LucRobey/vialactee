# Modes Visual Catalog (All 13 Active Modes)

> **Location:** `docs/reference/modes_catalog.md` (Tier 1 Canonical Specification)  
> **Registry:** [`config/modes.json`](../../config/modes.json) (`standard_modes`: the 13 mounted active modes of sections 1 to 4; `global_modes`: the 31 Global Modes of section 5)  
> **Source Directory:** [`modes/`](../../modes/)  
> **Sector Contract:** [`docs/contracts/mode_contract.md`](../contracts/mode_contract.md)

This catalog provides the canonical visual description, orientation support, lead/secondary choreographic drivers (Law 7), behavioral characteristics, and live-tunable parameter schemas for all 13 active mounted modes in Vialactée (the modes drawn segment by segment). The 31 Global Modes, which draw on the whole chandelier at once, are listed in section 5; their rules are in [`docs/contracts/global_mode_contract.md`](../contracts/global_mode_contract.md).

---

## 1. Active Mounted Modes Table

| # | Mode Name | Python Class | Orientation | Lead | Secondary | Visual Description & Dynamics |
|:---:|:---|:---|:---:|:---:|:---:|:---|
| 1 | **Rainbow** | [`Rainbow_mode`](../../modes/Rainbow_mode.py) | Omnidirectional | `spectrum` | `none` | Continuous smooth rainbow spectrum covering the strip. Per-LED brightness follows the interpolated FFT band energy only (no beat or level term); hue drift via `mood_pace` and warmth via `mood_accent` are macro. |
| 2 | **Bary Rainbow** | [`Bary_rainbow_mode`](../../modes/Bary_rainbow_mode.py) | Both / Horizontal | `spectrum` | `beat` | Symmetrical rainbow gradient mirrored outward from the segment center. Center hue pivot is driven by `ctx.vertical_center` and radial brightness interpolates `asserved_fft_band` from center (bass) to tips (treble), with a subtle `self.beat_pulse()` breath and gentle macro drift (`mood_pace`). |
| 3 | **Middle Bar** | [`Middle_bar_mode`](../../modes/Middle_bar_mode.py) | Horizontal | `beat` | `spectrum` | Solid colored bar growing symmetrically outward from the exact center. Bar length follows `self.beat_pulse()` (rhythm-locked pump, acoustic breathing when the flywheel is lost); bass FFT energy lights the two outer cap LEDs in pure white. |
| 4 | **Shining Stars** | [`Shining_stars_mode`](../../modes/Shining_stars_mode.py) | Omnidirectional | `transient` | `spectrum` | Ambient dark canvas where glowing stars twinkle into existence on dominant band-flux onsets (`band_flux`), scaling star count per sub-segment (`1..2`) and core punch with onset flux while matching mood palette color (`palette_lut`) and brightness to the triggering band's energy (`asserved_fft_band`), with a gentle unlocked fallback when beat lock is low. |
| 5 | **Proportion Rainbow** | [`Proportion_rainbow_mode`](../../modes/Proportion_rainbow_mode.py) | Omnidirectional | `spectrum` | `none` | Full rainbow gradient spanning the strip where the width of each color slice expands or contracts with `band_proportion`, and per-LED brightness follows the interpolated FFT band energy (slow macro hue drift via `mood_pace`). |
| 6 | **Opposite Sides** | [`Opposite_sides_mode`](../../modes/Opposite_sides_mode.py) | Horizontal | `spectrum` | `transient` | Bass-vs-treble tug-of-war: two mood-colored VU bars grow outward from a fixed luminance-safe central core with fractional anti-aliased tips. Per-wing band energy (normalised by a slow-peak AGC) sets bar reach, `ctx.spectral_tilt` drives a competitive push on the winning side, and staggered 1-LED pure-white firework crackle sparks (with a 1-LED dark contrast collar) pop and snap off on `beat_phase` wraps (when locked), `ctx.is_real_beat`, `self.drop_hit`, and `band_flux` onsets. |
| 7 | **Hyper Strobe** | [`Hyper_strobe_mode`](../../modes/Hyper_strobe_mode.py) | Omnidirectional | `transient` | `none` | Kinetic strobe and pulse gated on verified acoustic beats (`ctx.is_real_beat` with `beat_trust > 0.4`), `self.drop_hit`, or spectral flux peaks (`band_flux`), flashing `highlight_color` blended with `mood_colors[2]`. Smoothly crossfades to an acoustic breathing glow when `rhythm_lock` is low. |
| 8 | **Chromatic Chaser** | [`Chromatic_chaser_mode`](../../modes/Chromatic_chaser_mode.py) | Horizontal / Both | `beat` | `level` | Twin laser runners sweeping symmetrically from the strip ends to collide at the center on every beat (`beat_phase` `0 -> 1`, or outward when `bounceEnabled=False`), leaving an exponential decay trail (`mood_trail`). Runner and collision brightness scale with `self.beat_pulse()`, while `ctx.energy` scales the leading spark halo and center collision burst radius. |
| 9 | **Metronome** | [`Metronome_mode`](../../modes/Metronome_mode.py) | Omnidirectional | `beat` | `none` | Pulses rhythmically with the Anticipation Flywheel (`beat_phase`, `beat_count`) when confident (`rhythm_lock`), alternating between `highlight_color` on downbeats and `mood_colors[2]` / configurable accent color on sub-beats, and smoothly crossfading into acoustic breathing when beat tracking is lost. |
| 10 | **Coloured Middle Wave** | [`Coloured_middle_wave_mode`](../../modes/Coloured_middle_wave_mode.py) | Horizontal | `spectrum` | `beat` | Strip divided symmetrically into frequency bands. Center represents bass (red/orange), edges treble (blue/purple). Sections pulse outward with band volumes. |
| 11 | **Impact Shockwave** | [`Impact_shockwave_mode`](../../modes/Impact_shockwave_mode.py) | Horizontal / Both | `beat` | `level` | Center-outward expanding ripple waves whose speed scales to BPM. Spawns kinetic shockwaves on beat phase wraps and drop hits; suppresses flashes on ghost beats. |
| 12 | **Power Bar** | [`Power_bar_mode`](../../modes/Power_bar_mode.py) | Vertical | `level` | `beat` | Classic audio VU peak meter. Solid colored column rises vertically with instantaneous power. Persistent peak-hold white dot floats at maximum crest and descends under gravity. |
| 13 | **Extending Waves** | [`Extending_waves_mode`](../../modes/Extending_waves_mode.py) | Horizontal | `spectrum` | `transient` | Continuous center-outward scrolling wavelength wave stream: colors match the dominant playing frequency band (`0.00` Red for bass/drums -> `0.82` Violet for treble) balanced by rolling-mean deviation, onset flux boosting, and anti-stagnation fatigue so drum hits regularly inject vivid Red peaks that extend outward at a steady pace. |


### 1.1 The heard kick (added 2026-11-29)

The table above, and section 5, say what a mode does while `listener.signals.kick` is empty. The modes below also read `kick`, `kick_present` and `no_beat` through [`utils/heard.py`](../../utils/heard.py), and do the following while the analyzer fills them. The owner has not rated these three slots and has not yet watched these changes.

| Mode | While the analyzer fills the three slots |
|:---|:---|
| **Middle Bar** | The bar is pumped by the heard kick (nothing between two kicks), softly while the kick is away, and holds a steady share of the loudness without a beat. |
| **Power Bar** | The beat part of the column height follows the same pump as Middle Bar. |
| **Hyper Strobe** | Strobes on the heard kick or a drop, no longer on predicted beats; half-strength flashes on sound onsets while the kick is away; flashes at least 0.34 s apart. |
| **Chromatic Chaser** | Runners still ride `beat_phase`; their brightness and the centre burst follow the heard kick; no burst on a predicted beat without a beat. |
| **Metronome** | Ticks are softer while the kick is away; without a beat it breathes with the loudness. |
| **Impact Shockwave** | One ring per heard kick or drop; only soft ghost rings (setting Ghost Ripples) while the kick is away. |
| **Extending Waves** | The red drum crest starts on the heard kick instead of a guess from the bass. |
| **Horizon Scanning Blade** | The tip flare and the pump follow the heard kick; without a beat the sweep follows the loudness. |
| **Tableaux, Bar Clock, Construction, Flip-Flop, Mosaic** | Through `Cast_mode_base`: while there is no beat to follow, the clock leaves the beat tracker for a slow timer. Negative Space reads the same base class but takes no steps from the clock, so it looks as before. |

* **Hyper Strobe settings:** while `kick` is filled, Trigger Threshold and Trigger Band only act on the flashes made while the kick is away.
* **Mutes:** the kick punch is muted with the `transient` driver ([`utils/driver_mute.py`](../../utils/driver_mute.py)), also in a mode whose declared lead is `beat` or `level`. The declared lead and secondary describe the mode while `kick` is empty. `kick_present` and `no_beat` are states and are never muted.

---

## 2. Live Web UI Configurable Settings (`get_settings_schema()`)

Seven of these 13 modes override `Mode.get_settings_schema()` to expose live-tunable parameters to the Web UI (`ModeSettings.tsx`) and `tools/mode_studio.py` (persisted under `mode_settings` in `config/app_config.json`):

| Mode | Schema Key (`key`) | Attribute (`attr`) | `infos` Startup Key | Label | Control | Default | Range / Options |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Rainbow** ([`Rainbow_mode`](../../modes/Rainbow_mode.py)) | `smoothRatio` | `smooth_ratio` | `rainbow_smooth_ratio` | Smoothing | `slider` | `0.5` | `0.0 .. 1.0` (step `0.05`) |
| | `intensityBase` | `intensity_base` | `rainbow_intensity_base` | Base Intensity | `slider` | `0.1` | `0.0 .. 1.0` (step `0.05`) |
| | `intensityMultiplier` | `intensity_mult` | `rainbow_intensity_mult` | Intensity Boost | `slider` | `0.9` | `0.0 .. 2.0` (step `0.05`) |
| **Shining Stars** ([`Shining_stars_mode`](../../modes/Shining_stars_mode.py)) | `threshold` | `threshold` | `stars_threshold` | Activation Threshold | `slider` | `10.0` | `1.0 .. 100.0` (step `1.0`) |
| | `fade_ratio` | `fade_ratio` | `stars_fade_ratio` | Star Fade Speed | `slider` | `0.1` | `0.02 .. 0.5` (step `0.02`) |
| | `sub_segment_size` | `sub_segment_size` | `stars_sub_segment_size` | Constellation Spacing | `slider` | `40` | `5 .. 100` (step `5`, integer) |
| **Opposite Sides** ([`Opposite_sides_mode`](../../modes/Opposite_sides_mode.py)) | `sparkCount` | `spark_count` | `opposite_sides_spark_count` | Spark Count | `slider` | `5` | `0 .. 12` (step `1`, integer) |
| **Hyper Strobe** ([`Hyper_strobe_mode`](../../modes/Hyper_strobe_mode.py)) | `fluxThreshold` | `flux_threshold` | `strobe_flux_threshold` | Trigger Threshold | `slider` | `0.7` | `0.0 .. 1.0` (step `0.05`) |
| | `decayRatio` | `decay_ratio` | `strobe_decay_ratio` | Decay | `slider` | `0.3` | `0.01 .. 1.0` (step `0.05`) |
| | `listenBand` | `listen_band` | `strobe_listen_band` | Trigger Band | `list` | `1` | `0 .. 15` (`Band 1`..`Band 16`) |
| **Chromatic Chaser** ([`Chromatic_chaser_mode`](../../modes/Chromatic_chaser_mode.py)) | `speed` | `speed` | `chaser_speed` | Travel Speed | `slider` | `2.0` | `0.2 .. 8.0` (step `0.2`) |
| | `fadeRatio` | `fade_ratio` | `chaser_fade_ratio` | Trail Fade | `slider` | `0.05` | `0.01 .. 0.5` (step `0.01`) |
| | `bounceEnabled` | `bounce_enabled` | `chaser_bounce_enabled` | Bounce At Edges | `switch` | `True` | `True`, `False` |
| **Metronome** ([`Metronome_mode`](../../modes/Metronome_mode.py)) | `brightnessMultiplier` | `brightness_multiplier` | `metronome_brightness` | Brightness | `slider` | `1.0` | `0.2 .. 2.0` (step `0.1`) |
| | `alternateSubBeats` | `alternate_sub_beats` | `metronome_alternate_sub_beats` | Alternate Sub-Beats | `switch` | `True` | `True`, `False` |
| | `accentColor` | `accent_color` | `metronome_accent_color` | Accent Color | `list` | `"blue"` | `"blue"`, `"purple"`, `"red"`, `"green"` |
| **Impact Shockwave** ([`Impact_shockwave_mode`](../../modes/Impact_shockwave_mode.py)) | `color_mode` | `color_mode` | `shockwave_color_mode` | Color Mode | `list` | `"vibrant_cycle"` | `"vibrant_cycle"`, `"neon_palette"`, `"single_hue"` |
| | `color_saturation` | `color_saturation` | `shockwave_saturation` | Color Saturation | `slider` | `1.0` | `0.5 .. 1.0` (step `0.05`) |
| | `base_hue` | `base_hue` | `shockwave_base_hue` | Base Hue | `slider` | `0.55` | `0.0 .. 1.0` (step `0.05`) |
| | `wave_width` | `wave_width` | `shockwave_width` | Wavefront Width | `slider` | `2.2` | `0.5 .. 4.0` (step `0.2`) |
| | `enable_ghost_ripples` | `enable_ghost_ripples` | `shockwave_ghost_ripples` | Ghost Ripples in Breakdowns | `switch` | `True` | `True`, `False` |
| | `damping` | `damping` | `shockwave_damping` | Wave Damping | `slider` | `0.02` | `0.005 .. 0.15` (step `0.005`) |

---

## 3. Mood-Modulated Autonomous Modes (`modes/*_mode.py`)

All remaining modes of the 13 (`Bary_rainbow_mode`, `Middle_bar_mode`, `Proportion_rainbow_mode`, `Coloured_middle_wave_mode`, `Power_bar_mode`, `Extending_waves_mode`) self-tune their internal physics, speeds, and trails via the continuous `Mode` scene modifiers (`self.mood_pace`, `self.mood_sharpness`, `self.mood_trail`, `self.mood_accent`) and mood palette (`self.mood_colors`, `self.palette_lut`, `self.highlight_color`).

---

## 4. Mode Fingerprints: `dna` & Vocabulary `tags` ([`config/modes.json`](../../config/modes.json))

| Mode Name | `dna` `(energy, punch, rhythm, complexity)` | `tags` |
| :--- | :---: | :--- |
| **Rainbow** | `(0.35, 0.10, 0.20, 0.30)` | `lead:spectrum`, `form:field`, `origin:global`, `color:own-hue`, `layer:bed` |
| **Bary Rainbow** | `(0.40, 0.15, 0.30, 0.35)` | `lead:spectrum`, `form:field`, `origin:center`, `color:own-hue`, `layer:bed` |
| **Middle Bar** | `(0.55, 0.60, 0.50, 0.30)` | `lead:beat`, `axis:horizontal`, `form:bar`, `origin:center`, `color:palette`, `layer:pulse` |
| **Shining Stars** | `(0.30, 0.20, 0.25, 0.40)` | `lead:transient`, `form:sparkle`, `origin:scatter`, `color:palette`, `layer:accent` |
| **Proportion Rainbow** | `(0.45, 0.25, 0.35, 0.40)` | `lead:spectrum`, `form:field`, `origin:global`, `color:own-hue`, `layer:bed` |
| **Opposite Sides** | `(0.65, 0.55, 0.65, 0.45)` | `lead:spectrum`, `axis:horizontal`, `form:bar`, `origin:center`, `color:palette`, `layer:meter` |
| **Hyper Strobe** | `(0.95, 0.95, 0.85, 0.40)` | `lead:transient`, `form:flash`, `origin:global`, `color:palette`, `layer:accent` |
| **Chromatic Chaser** | `(0.70, 0.60, 0.80, 0.50)` | `lead:beat`, `form:head`, `origin:sweep`, `color:palette`, `layer:pulse` |
| **Metronome** | `(0.65, 0.85, 0.95, 0.30)` | `lead:beat`, `form:flash`, `origin:global`, `color:palette`, `layer:pulse` |
| **Coloured Middle Wave** | `(0.60, 0.55, 0.60, 0.50)` | `lead:spectrum`, `axis:horizontal`, `form:wave`, `origin:center`, `color:palette`, `layer:meter` |
| **Impact Shockwave** | `(0.90, 0.95, 0.85, 0.60)` | `lead:beat`, `form:wave`, `origin:center`, `color:palette`, `layer:accent` |
| **Power Bar** | `(0.70, 0.75, 0.60, 0.35)` | `lead:level`, `axis:vertical`, `form:bar`, `origin:bottom`, `color:palette`, `layer:meter` |
| **Extending Waves** | `(0.60, 0.50, 0.60, 0.50)` | `lead:spectrum`, `axis:horizontal`, `form:wave`, `origin:center`, `color:own-hue`, `layer:meter` |

---

## 5. Global Modes (`global_modes` in [`config/modes.json`](../../config/modes.json))

The 31 Global Modes (`IS_GLOBAL = True`) draw one picture on the whole chandelier instead of one animation per segment. Their contract, the three families and their laws are in [`docs/contracts/global_mode_contract.md`](../contracts/global_mode_contract.md); their tests are `tests/test_global_modes.py`, `tests/test_cast_modes.py`, `tests/test_ensemble_modes.py` and `tests/test_christmas_modes.py`. A class without a `FAMILY` attribute is a field mode.

| # | Mode Name | Python Class | Family | Lead | Secondary | Settings (`key`) |
|:---:|:---|:---|:---:|:---:|:---:|:---|
| 1 | **Monolithic Beat Blast** | [`Monolithic_beat_blast_mode`](../../modes/Monolithic_beat_blast_mode.py) | field | `beat` | `transient` | `wave_speed`, `wave_width` |
| 2 | **Architectural VU Equalizer** | [`Architectural_vu_equalizer_mode`](../../modes/Architectural_vu_equalizer_mode.py) | field | `level` | `spectrum` | `gain`, `decay_rate` |
| 3 | **Concentric Radial Ripple** | [`Concentric_radial_ripple_mode`](../../modes/Concentric_radial_ripple_mode.py) | field | `beat` | `level` | `ring_speed` |
| 4 | **Horizon Scanning Blade** | [`Horizon_scanning_blade_mode`](../../modes/Horizon_scanning_blade_mode.py) | field | `beat` | `transient` | `sweep_speed`, `blade_width` |
| 5 | **Spectral Avalanche** | [`Spectral_avalanche_mode`](../../modes/Spectral_avalanche_mode.py) | field | `spectrum` | `beat` | `gravity` |
| 6 | **Tableaux** | [`Tableaux_mode`](../../modes/Tableaux_mode.py) | cast | `beat` | `level` | `look`, `bars_per_pose` |
| 7 | **Bar Clock** | [`Bar_clock_mode`](../../modes/Bar_clock_mode.py) | cast | `beat` | `transient` | `look`, `show_rungs` |
| 8 | **Construction** | [`Construction_mode`](../../modes/Construction_mode.py) | cast | `beat` | `transient` | `look`, `blackout_steps` |
| 9 | **Flip-Flop** | [`Flip_flop_mode`](../../modes/Flip_flop_mode.py) | cast | `beat` | `transient` | `look`, `checker` |
| 10 | **Negative Space** | [`Negative_space_mode`](../../modes/Negative_space_mode.py) | cast | `transient` | `level` | `look`, `cut_beats` |
| 11 | **Mosaic** | [`Mosaic_mode`](../../modes/Mosaic_mode.py) | cast | `beat` | `none` | `look` |
| 12 | **Stalagmites** | [`Stalagmites_mode`](../../modes/Stalagmites_mode.py) | ensemble | `transient` | `spectrum` | `gain`, `fall_rate`, `smoothness`, `sparkle_density`, `mood_palette` |
| 13 | **Beat Blast Kick** | [`Beat_blast_kick_mode`](../../modes/Beat_blast_kick_mode.py) | field | `transient` | `spectrum` | `wave_speed`, `wave_width` |
| 14 | **Ripple Kick** | [`Ripple_kick_mode`](../../modes/Ripple_kick_mode.py) | field | `transient` | `spectrum` | `ring_speed` |
| 15 | **Band VU** | [`Band_vu_mode`](../../modes/Band_vu_mode.py) | field | `spectrum` | `transient` | none |
| 16 | **Avalanche Bands** | [`Avalanche_bands_mode`](../../modes/Avalanche_bands_mode.py) | field | `transient` | `spectrum` | `gravity` |
| 17 | **Christmas Street** | [`Christmas_street_mode`](../../modes/Christmas_street_mode.py) | ensemble | `transient` | `beat` | none |
| 18 | **Santa Train** | [`Santa_train_mode`](../../modes/Santa_train_mode.py) | field | `level` | `none` | none |
| 19 | **Santa Sleigh** | [`Santa_sleigh_mode`](../../modes/Santa_sleigh_mode.py) | field | `level` | `none` | none |
| 20 | **Grinch** | [`Grinch_mode`](../../modes/Grinch_mode.py) | field | `level` | `none` | none |
| 21 | **Snowball Fight** | [`Snowball_fight_mode`](../../modes/Snowball_fight_mode.py) | field | `level` | `none` | none |
| 22 | **Snow Globe** | [`Snow_globe_mode`](../../modes/Snow_globe_mode.py) | field | `level` | `none` | none |
| 23 | **Christmas Trees** | [`Christmas_trees_mode`](../../modes/Christmas_trees_mode.py) | field | `level` | `none` | none |
| 24 | **Fireplace** | [`Fireplace_mode`](../../modes/Fireplace_mode.py) | field | `level` | `none` | none |
| 25 | **Northern Lights** | [`Northern_lights_mode`](../../modes/Northern_lights_mode.py) | field | `level` | `none` | none |
| 26 | **Advent Calendar** | [`Advent_calendar_mode`](../../modes/Advent_calendar_mode.py) | field | `level` | `none` | none |
| 27 | **Christmas Party** | [`Christmas_party_mode`](../../modes/Christmas_party_mode.py) | field | `level` | `none` | none |
| 28 | **Christmas Stars** | [`Christmas_stars_mode`](../../modes/Christmas_stars_mode.py) | field | `transient` | `spectrum` | none |
| 29 | **Christmas Tree Meter** | [`Christmas_tree_meter_mode`](../../modes/Christmas_tree_meter_mode.py) | field | `level` | `beat` | none |
| 30 | **Candles** | [`Candles_mode`](../../modes/Candles_mode.py) | field | `level` | `none` | none |
| 31 | **Rudolph** | [`Rudolph_mode`](../../modes/Rudolph_mode.py) | field | `level` | `none` | none |

Rows 13 to 16 were added on 2026-11-27 at the owner's request, before the owner had watched the lab clips. They are Monolithic Beat Blast, Concentric Radial Ripple, Architectural VU Equalizer and Spectral Avalanche adapted to the analyzer's new outputs: they read slots of `listener.signals` (among `kick`, `kick_present`, `no_beat`, `band_bass`, `band_mid`, `band_high`, `drop` and `loudness`; the exact list is at the top of each file), each with a fallback for when the slot is empty (`None`). The originals are unchanged. The lab copies they come from stay in `research/choreography/candidates/`.

### 5.1 Christmas modes (rows 17 to 31, added 2026-12-11)

Marked `"theme": "christmas"` in `config/modes.json`. Except Christmas Street, Christmas Stars and Christmas Tree Meter, they tell a story in a loop and hear only the loudness, which changes the speed of the story or the height of the fire. Their exceptions to the laws are in the [global mode contract](../contracts/global_mode_contract.md), "Christmas modes".

* **Christmas Street**: inner pillars are candy canes that climb on the kick; the top bars are a garland that swaps on the beat. Outer pillars and rungs stay black.
* **Santa Train**: a train with a headlight and coloured wagons rides around the room.
* **Santa Sleigh**: Rudolph leads the sleigh across the top; a gift falls at each pillar, then the piles burst into sparkles.
* **Grinch**: a green thief steals every bulb; two eyes blink; his heart grows and the lights come back.
* **Snowball Fight**: red pillars against green pillars; the winners get the whole room.
* **Snow Globe**: snow falls and piles up, then someone shakes the globe.
* **Christmas Trees**: four trees grow, dress up, get a star, then drop their baubles.
* **Fireplace**: flames on the pillars, higher when the music is loud; glowing logs; a garland.
* **Northern Lights**: green and violet curtains, with shooting stars.
* **Advent Calendar**: 24 windows; they open up to today's date.
* **Christmas Stars**: each note lights stars, red for the bass, green for the middle, white for the treble.
* **Christmas Tree Meter**: trees rise with the music; a red bauble marks the highest point, a white star lights at the top.
* **Candles**: eleven candles are lit one by one, burn, and are blown out.
* **Rudolph**: one red nose wanders in the dark, sniffs, and runs away.
* **Christmas Party**: the fourteen others in turn, 32 s each; picked by hand only.

**CHRISTMAS ONLY** (SHOW CONTROL panel, or key `C`): while it is on, every automatic change lands on a Christmas mode (any but Christmas Party), the Global `<` `>` buttons cycle the fifteen, and picks of another mode are refused, from the web page too. Turning it off gives back the scope (global or local) from before. It is off after a restart. With the button off, the Christmas modes take part in the normal choice of Global Modes.
