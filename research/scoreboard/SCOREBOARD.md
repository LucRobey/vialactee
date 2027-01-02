# Scoreboard: the live analyzer against the source of truth

Built 2027-01-01 by `research/scoreboard/scoreboard.py`. 20 tracks, each played through the production `Listener` with the 5 s look-ahead. Every signal is read at speaker time from `listener.signals` and compared with the truth value it mirrors (`config/music_signals.json`).

How to read the numbers (all from 0 to 100, averaged over the tracks):

- a **moment** (beat, hit, drop): 100 = every one found, none invented;
- a **stretch** (silence, no beat, kick present): 100 = always right; 50 = no better than a signal stuck on one answer;
- a **level** (loudness, brightness): 100 = follows the truth exactly; 0 = unrelated;
- **tempo**: share of the time at the right tempo.

**Checked truth** counts only truth allowed to grade: timed or accepted by ear, two tools agreeing, or an exact measurement. **All truth** also counts what one tool alone says; it is indicative. A dash means there is nothing to grade against.

## MultiBandOnsetAudioAnalyzer

*the model running on the installation (main analyzer since 2026-11-27)*

### The 35 signals it produces today

| Signal | On checked truth | tracks | On all truth | tracks | What happens |
|---|---|---|---|---|---|
| beat | 95 | 20 | 94 | 20 | finds 93% of them; 96% of what it reports is real; typically 14 ms early |
| bpm | 84 | 20 | 84 | 20 | double tempo 1% of the time, half tempo 7% |
| no_beat | 91 | 14 | 91 | 14 | right 93% of the time while it is on, 88% while it is off; edges 0.2 s early |
| bar_position | 80 | 20 | 78 | 20 | the truth has none on these tracks; the signal is on -% of the time |
| beats_per_bar | 100 | 17 | 100 | 20 |  |
| beat_strength | - | 0 | 80 | 20 | the truth has none on these tracks; the signal is on -% of the time |
| kick | 84 | 20 | 84 | 20 | finds 82% of them; 88% of what it reports is real; typically 4 ms late |
| snare | 88 | 19 | 85 | 20 | finds 88% of them; 83% of what it reports is real; typically 0 ms late |
| hat | 86 | 18 | 79 | 20 | finds 79% of them; 81% of what it reports is real; typically 1 ms late |
| kick_present | 92 | 19 | 92 | 20 | right 97% of the time while it is on, 87% while it is off; edges 0.2 s early |
| kick_level | 68 | 18 | 60 | 20 | 32 ms late |
| drop | - | 0 | 4 | 6 | finds 8% of them; 1% of what it reports is real; typically 17 ms early |
| section_change | 48 | 6 | 44 | 20 | finds 44% of them; 46% of what it reports is real; typically 733 ms late |
| breakdown | 88 | 10 | 89 | 11 | right 83% of the time while it is on, 95% while it is off; edges 0.2 s early |
| buildup | - | 0 | - | 0 | the truth has none on these tracks; the signal is on 9% of the time |
| riser | 66 | 17 | 66 | 17 | finds 66% of them; 78% of what can be judged is real |
| silence | 98 | 19 | 98 | 19 | right 99% of the time while it is on, 97% while it is off; edges 1.4 s early |
| bass_present | 86 | 20 | 79 | 20 | right 92% of the time while it is on, 80% while it is off; edges 0.1 s early |
| drums_present | 93 | 17 | 89 | 20 | right 94% of the time while it is on, 95% while it is off; edges 0.2 s early |
| vocal_present | 83 | 17 | 81 | 18 | right 70% of the time while it is on, 98% while it is off; edges 0.2 s early |
| other_present | 83 | 14 | 83 | 19 | right 93% of the time while it is on, 81% while it is off; edges 0.1 s early |
| bass_level | 72 | 19 | 70 | 20 | 52 ms early |
| drums_level | 76 | 20 | 74 | 20 | 22 ms early |
| vocal_level | 81 | 15 | 81 | 15 | 63 ms late |
| other_level | 70 | 20 | 69 | 20 | 20 ms late |
| layers | 69 | 17 | 59 | 20 |  |
| loudness | 95 | 20 | 95 | 20 | 50 ms early |
| band_sub | 97 | 20 | 97 | 20 | 0 ms early |
| band_bass | 83 | 20 | 83 | 20 | 0 ms early |
| band_mid | 89 | 20 | 89 | 20 | 0 ms early |
| band_high | 93 | 20 | 93 | 20 | 0 ms early |
| brightness | 95 | 20 | 95 | 20 | 0 ms early |
| fullness | 90 | 20 | 90 | 20 | 35 ms early |
| chord | 90 | 19 | 79 | 20 | checked only while two tools hear the same chord; the other column is against one tool |
| style | 90 | 2 | 94 | 20 | the other column compares with the same network on the whole song: how steady it is, not whether it is right |

### The 2 empty slots

Nothing produces these yet, so there is nothing to grade: `tom`, `cymbal`.

### Existing signals tried as candidates for an empty slot

Each line takes a signal the analyzer already has and grades it as if it filled the slot on the left.

| Slot <- candidate | On checked truth | tracks | On all truth | tracks | What happens |
|---|---|---|---|---|---|
| kick <- beat tag | 69 | 20 | 69 | 20 | finds 68% of them; 76% of what it reports is real; typically 1 ms early |
| snare <- beat tag | 32 | 19 | 30 | 20 | finds 31% of them; 35% of what it reports is real; typically 2 ms early |
| hat <- beat tag | 0 | 18 | 0 | 20 | finds 0% of them; 10% of what it reports is real; typically 2 ms early |
| kick <- sudden rise of the lowest band | 72 | 20 | 75 | 20 | finds 93% of them; 64% of what it reports is real; typically 17 ms late |
| section_change <- the 'song change' flag | 0 | 6 | 0 | 20 | finds 0% of them; 0% of what it reports is real; typically 504 ms late |
| no_beat <- not locked | 71 | 14 | 71 | 14 | right 71% of the time while it is on, 68% while it is off; edges 2.0 s late |
| no_beat <- beat trust under 0.35 | 70 | 14 | 70 | 14 | right 56% of the time while it is on, 83% while it is off; edges 1.2 s late |
| band_bass <- 1 of the 16 bands | 84 | 20 | 84 | 20 | 50 ms late |
| band_mid <- 8 of the 16 bands | 85 | 20 | 85 | 20 | 50 ms late |
| band_high <- 7 of the 16 bands | 75 | 20 | 75 | 20 | 50 ms late |
| kick_level <- lowest band | 61 | 18 | 62 | 20 | 102 ms late |

## DyadicMetricalAudioAnalyzer

*the same model plus the half-beat sub-pulse (main until 2026-11-27), selectable*

### The 35 signals it produces today

| Signal | On checked truth | tracks | On all truth | tracks | What happens |
|---|---|---|---|---|---|
| beat | 77 | 20 | 77 | 20 | finds 86% of them; 72% of what it reports is real; typically 17 ms early |
| bpm | 66 | 20 | 66 | 20 | double tempo 25% of the time, half tempo 0% |
| no_beat | 91 | 14 | 91 | 14 | right 93% of the time while it is on, 88% while it is off; edges 0.2 s early |
| bar_position | 61 | 20 | 57 | 20 | the truth has none on these tracks; the signal is on -% of the time |
| beats_per_bar | 99 | 17 | 99 | 20 |  |
| beat_strength | - | 0 | 80 | 20 | the truth has none on these tracks; the signal is on -% of the time |
| kick | 84 | 20 | 84 | 20 | finds 82% of them; 88% of what it reports is real; typically 4 ms late |
| snare | 88 | 19 | 85 | 20 | finds 88% of them; 83% of what it reports is real; typically 0 ms late |
| hat | 86 | 18 | 79 | 20 | finds 79% of them; 81% of what it reports is real; typically 1 ms late |
| kick_present | 92 | 19 | 92 | 20 | right 97% of the time while it is on, 87% while it is off; edges 0.2 s early |
| kick_level | 68 | 18 | 60 | 20 | 32 ms late |
| drop | - | 0 | 4 | 6 | finds 8% of them; 1% of what it reports is real; typically 17 ms early |
| section_change | 48 | 6 | 44 | 20 | finds 44% of them; 46% of what it reports is real; typically 733 ms late |
| breakdown | 88 | 10 | 89 | 11 | right 83% of the time while it is on, 95% while it is off; edges 0.2 s early |
| buildup | - | 0 | - | 0 | the truth has none on these tracks; the signal is on 9% of the time |
| riser | 66 | 17 | 66 | 17 | finds 66% of them; 78% of what can be judged is real |
| silence | 98 | 19 | 98 | 19 | right 99% of the time while it is on, 97% while it is off; edges 1.4 s early |
| bass_present | 86 | 20 | 79 | 20 | right 92% of the time while it is on, 80% while it is off; edges 0.1 s early |
| drums_present | 93 | 17 | 89 | 20 | right 94% of the time while it is on, 95% while it is off; edges 0.2 s early |
| vocal_present | 83 | 17 | 81 | 18 | right 70% of the time while it is on, 98% while it is off; edges 0.2 s early |
| other_present | 83 | 14 | 83 | 19 | right 93% of the time while it is on, 81% while it is off; edges 0.1 s early |
| bass_level | 72 | 19 | 70 | 20 | 52 ms early |
| drums_level | 76 | 20 | 74 | 20 | 22 ms early |
| vocal_level | 81 | 15 | 81 | 15 | 63 ms late |
| other_level | 70 | 20 | 69 | 20 | 20 ms late |
| layers | 69 | 17 | 59 | 20 |  |
| loudness | 95 | 20 | 95 | 20 | 50 ms early |
| band_sub | 97 | 20 | 97 | 20 | 0 ms early |
| band_bass | 83 | 20 | 83 | 20 | 0 ms early |
| band_mid | 89 | 20 | 89 | 20 | 0 ms early |
| band_high | 93 | 20 | 93 | 20 | 0 ms early |
| brightness | 95 | 20 | 95 | 20 | 0 ms early |
| fullness | 90 | 20 | 90 | 20 | 35 ms early |
| chord | 90 | 19 | 79 | 20 | checked only while two tools hear the same chord; the other column is against one tool |
| style | 90 | 2 | 94 | 20 | the other column compares with the same network on the whole song: how steady it is, not whether it is right |

### The 2 empty slots

Nothing produces these yet, so there is nothing to grade: `tom`, `cymbal`.

### Existing signals tried as candidates for an empty slot

Each line takes a signal the analyzer already has and grades it as if it filled the slot on the left.

| Slot <- candidate | On checked truth | tracks | On all truth | tracks | What happens |
|---|---|---|---|---|---|
| kick <- beat tag | 68 | 20 | 70 | 20 | finds 74% of them; 70% of what it reports is real; typically 6 ms early |
| snare <- beat tag | 26 | 19 | 24 | 20 | finds 30% of them; 25% of what it reports is real; typically 7 ms early |
| hat <- beat tag | 0 | 18 | 0 | 20 | finds 0% of them; 25% of what it reports is real; typically 6 ms late |
| kick <- sudden rise of the lowest band | 72 | 20 | 75 | 20 | finds 93% of them; 64% of what it reports is real; typically 17 ms late |
| section_change <- the 'song change' flag | 0 | 6 | 0 | 20 | finds 0% of them; 0% of what it reports is real; typically 504 ms late |
| no_beat <- not locked | 71 | 14 | 71 | 14 | right 71% of the time while it is on, 68% while it is off; edges 2.0 s late |
| no_beat <- beat trust under 0.35 | 70 | 14 | 70 | 14 | right 56% of the time while it is on, 83% while it is off; edges 1.2 s late |
| band_bass <- 1 of the 16 bands | 84 | 20 | 84 | 20 | 50 ms late |
| band_mid <- 8 of the 16 bands | 85 | 20 | 85 | 20 | 50 ms late |
| band_high <- 7 of the 16 bands | 75 | 20 | 75 | 20 | 50 ms late |
| kick_level <- lowest band | 61 | 18 | 62 | 20 | 102 ms late |

## Song by song: beats and tempo (on checked truth)

| # | Track | Group | beat MultiBandOns | tempo MultiBandOns | beat DyadicMetric | tempo DyadicMetric |
|---|---|---|---|---|---|---|
| 01 | Sweet Child O' Mine | rock | 99 | 100 | 80 | 85 |
| 02 | Hotel California - 2013 Remaster | rock | 88 | 43 | 49 | 17 |
| 03 | Come Together - Remastered | rock | 96 | 89 | 65 | 22 |
| 04 | Where Is My Mind_ | rock | 91 | 89 | 54 | 1 |
| 05 | Message In A Bottle - Remastered 2 | rock | 98 | 100 | 89 | 100 |
| 06 | Bohemian Rhapsody - Remastered 201 | rock | 84 | 52 | 69 | 60 |
| 07 | Piece of My Heart - Live at The Gr | rock | 76 | 12 | 66 | 68 |
| 08 | Pumped Up Kicks | pop | 99 | 99 | 72 | 34 |
| 09 | You Know I'm No Good | pop | 96 | 99 | 65 | 99 |
| 10 | Sugar (feat. Francesco Yates) | pop | 92 | 97 | 78 | 97 |
| 11 | Sucker for Pain (with Wiz Khalifa, | pop | 98 | 99 | 66 | 0 |
| 12 | Stayin' Alive - From _Saturday Nig | pop | 100 | 100 | 100 | 100 |
| 13 | Another One Bites The Dust - Remas | pop | 99 | 99 | 96 | 99 |
| 14 | Nightcall | electro | 100 | 100 | 74 | 29 |
| 15 | Roadgame | electro | 99 | 98 | 96 | 98 |
| 16 | Flashback | electro | 99 | 98 | 96 | 98 |
| 17 | Genesis | electro | 91 | 85 | 82 | 84 |
| 18 | Palladium | electro | 100 | 100 | 99 | 100 |
| 19 | 01-Plastic-People | electro | 95 | 22 | 45 | 22 |
| 20 | Nobody Rules the Streets | electro | 97 | 100 | 98 | 100 |

## What each signal is graded against

`beat` against `beats.t`, `bpm` against `beats.bpm`, `no_beat` against `regions.no_beat`, `bar_position` against `beats.bar_pos`, `beats_per_bar` against `meter.beats_per_bar`, `beat_strength` against `beats.strength`, `kick` against `drums.pieces.kick`, `snare` against `drums.pieces.snare`, `hat` against `drums.pieces.hat`, `tom` against `drums.pieces.tom`, `cymbal` against `drums.pieces.cymbal`, `kick_present` against `regions.kick_present`, `kick_level` against `curves.kick_db`, `drop` against `drops`, `section_change` against `sections.items`, `breakdown` against `regions.breakdown`, `buildup` against `regions.buildup`, `riser` against `regions.riser`, `silence` against `regions.silence`, `bass_present` against `regions.bass_present`, `drums_present` against `regions.drums_present`, `vocal_present` against `regions.vocal_present`, `other_present` against `regions.other_present`, `bass_level` against `curves.stem_bass_db`, `drums_level` against `curves.stem_drums_db`, `vocal_level` against `curves.stem_vocals_db`, `other_level` against `curves.stem_other_db`, `layers` against `curves.layers`, `loudness` against `curves.loud_db`, `band_sub` against `curves.sub_db`, `band_bass` against `curves.bass_db`, `band_mid` against `curves.mid_db`, `band_high` against `curves.high_db`, `brightness` against `curves.bright_oct`, `fullness` against `curves.fullness`, `chord` against `chords.items`, `style` against `style.name`.
