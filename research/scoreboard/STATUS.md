# Music lab: status

Built by `research/scoreboard/status.py`. Production scores from the scoreboard of 2026-12-30 (20 tracks, 0 to 100). Do not edit by hand.

## Signals

| Signal | In the contract | Production today | Truth | Runs on it | Best candidate on the check tracks |
|---|---|---|---|---|---|
| `beat` | bridged | 95 | checked | 5 | 95 (`2026-12-09_beat_misses`) |
| `bpm` | bridged | 84 | checked | 5 | 90 (`2026-12-04_octave_backbeat`) |
| `no_beat` | produced | 91 | checked | 2 | 88 (`2026-12-08_no_beat_pulse`) |
| `bar_position` | produced | 80 | checked | 6 | 85 (`2026-12-22_bar_snare_without_low`) |
| `beats_per_bar` | produced | 100 | checked | 2 | 100 (`2026-12-28_beats_per_bar_three`) |
| `beat_strength` | produced | 80 | one tool only | 3 | 81 (`2026-12-22_beat_strength_map`) |
| `kick` | produced | 84 | checked | 2 | 87 (`2026-12-01_kick_false_alarms`) |
| `snare` | produced | 86 | checked | 1 | 85 (`2026-12-25_snare_net`) |
| `hat` | produced | 79 | checked | 1 | 79 (`2026-12-27_hat_net`) |
| `tom` | empty | - | - | 1 | - |
| `cymbal` | empty | - | - | 1 | 29 (`2026-12-28_cymbal_net`) |
| `kick_present` | produced | 92 | checked | 4 | 90 (`2026-12-01_kick_present_hold_new_kicks`) |
| `kick_level` | produced | 68 | checked | 1 | 68 (`2026-12-02_kick_level_envelope`) |
| `drop` | bridged | 4 | one tool only | - | - |
| `section_change` | bridged | 32 | checked | 1 | 39 (`2026-12-29_new_part`) |
| `breakdown` | produced | 89 | checked | 1 | 85 (`2026-12-22_breakdown_kick_gap`) |
| `buildup` | bridged | - | - | - | - |
| `riser` | produced | 66 | checked | 1 | 66 (`2026-12-28_riser_climb`) |
| `silence` | bridged | 98 | checked | - | - |
| `bass_present` | produced | 86 | checked | 3 | 88 (`2026-12-29_family_ear`) |
| `drums_present` | produced | 92 | checked | 2 | 89 (`2026-12-23_drums_present_kick_runs`) |
| `vocal_present` | produced | 84 | checked | 6 | 84 (`2026-12-29_strict_present`) |
| `other_present` | produced | 84 | checked | 1 | 82 (`2026-12-28_layers_count`) |
| `bass_level` | produced | 71 | checked | 1 | 80 (`2026-12-22_bass_level_low_bands`) |
| `drums_level` | produced | 76 | checked | 1 | 78 (`2026-12-22_drums_level_rises`) |
| `vocal_level` | produced | 81 | checked | 5 | 77 (`2026-12-29_strict_ear`) |
| `other_level` | produced | 70 | checked | 2 | 71 (`2026-12-22_voice_timbre`) |
| `layers` | produced | 64 | checked | 2 | 61 (`2026-12-29_family_ear`) |
| `loudness` | produced | 95 | checked | 1 | 97 (`2026-11-30_loudness_bands`) |
| `band_sub` | produced | 97 | checked | 1 | 97 (`2026-12-22_band_sub_level`) |
| `band_bass` | produced | 83 | checked | 1 | 84 (`2026-11-27_bands_kick`) |
| `band_mid` | produced | 89 | checked | 1 | 88 (`2026-11-27_bands_kick`) |
| `band_high` | produced | 93 | checked | 1 | 94 (`2026-11-27_bands_kick`) |
| `brightness` | produced | 95 | checked | 1 | 91 (`2026-11-29_brightness_bands`) |
| `fullness` | produced | 90 | checked | 2 | 88 (`2026-11-30_fullness_bands`) |
| `chord` | produced | 87 | checked | 2 | 100 (`2026-12-27_chord_net`) |

## Runs

| Run | Target | Candidate | Open tracks | Check tracks | State | Outcome |
|---|---|---|---|---|---|---|
| `2026-12-29_strict_present` | vocal_present | StrictPresentAudioAnalyzer | vocal_present 84 | vocal_present 84 | decided | approved by the owner 2026-12-29. Owner: yes (2026-12-29). Vote in the main analyzer, pull request into january. |
| `2026-12-29_strict_ear` | vocal_level | StrictEarAudioAnalyzer | vocal_level 85 | vocal_level 77 | decided | approved by the owner 2026-12-29. Owner: yes (2026-12-29). Second ear in the main analyzer, pull request into january. |
| `2026-12-29_new_part` | section_change | NewPartAudioAnalyzer | section_change 44 | section_change 39 | **waiting for the owner** | a new rule finds more new parts of a song (31 to 39 on the check songs), and in the blind listening 20 of its 21 marks are right (today 15 of 20), about 1.5 s late: proposed for the main analyzer |
| `2026-12-29_family_ear` | vocal_level, bass_present, layers | FamilyEarAudioAnalyzer | vocal_level 87, bass_present 84, layers 66 | vocal_level 76, bass_present 88, layers 61 | decided | approved by the owner 2026-12-29. The owner on 2026-12-29: yes. |
| `2026-12-29_false_voices` | vocal_present, vocal_level | FalseVoicesAudioAnalyzer | vocal_present 84, vocal_level 86 | vocal_present 80, vocal_level 74 | dropped | The three voice networks check each other: false voices of vocal_level 5.5% to 3.3% on the check songs, but its score falls 1.7 points (75.9 to 74.2), past the limit of 1. Main analyser unchanged. |
| `2026-12-29_bar_position_live` | bar_position | BarLiveAudioAnalyzer | bar_position 77 | bar_position 84 | decided | approved by the owner 2026-12-29. The owner on 2026-12-29: 'yes merge', to the question whether the fix goes into the main analyser with a pull request. |
| `2026-12-28_vocal_level_net` | vocal_level | VocalLevelNetAudioAnalyzer | vocal_level 86 | vocal_level 70 | decided | approved by the owner 2026-12-28. owner: add it (2026-12-28) |
| `2026-12-28_tom_net` | tom | - | - | - | dropped | nine networks and their filters: good on Come Together only (F1 up to 80), 5 to 11 on the nine other open songs; stopped before the check |
| `2026-12-28_riser_climb` | riser | RiserClimbAudioAnalyzer | riser 67 | riser 66 | decided | approved by the owner 2026-12-28. luc, 2026-12-28: yes |
| `2026-12-28_layers_count` | layers, other_present | LayersCountAudioAnalyzer | layers 67, other_present 86 | layers 61, other_present 82 | decided | approved by the owner 2026-12-28. both go in it (2026-12-28) |
| `2026-12-28_cymbal_net` | cymbal | CymbalNetAudioAnalyzer | cymbal 46 | cymbal 29 | dropped | a second network aimed at cymbals: pooled F1 70 on the open songs, 17 on the check songs, where it takes the hi-hats of electronic songs for cymbals |
| `2026-12-28_chord_regraded` | chord | ChordNetAudioAnalyzer | chord 87 | chord 88 | decided | approved by the owner 2026-12-28. owner: yes, into the main analyser and pushed to january, with the grading fix (2026-12-28) |
| `2026-12-28_beats_per_bar_three` | beats_per_bar | BeatsPerBarAudioAnalyzer | beats_per_bar 100 | beats_per_bar 100 | decided | approved by the owner 2026-12-28. luc, 2026-12-28: yes |
| `2026-12-27_hat_net` | hat | HatNetAudioAnalyzer | hat 79 | hat 79 | decided | approved by the owner 2026-12-27. luc, 2026-12-27: 'great! let's continue', answering whether hat should go into the main analyser, be committed and pushed to january with its lab files and the updated truth |
| `2026-12-27_chord_net` | chord | ChordNetAudioAnalyzer | chord 80 | chord 100 | dropped | chord: the grading read only the first instant of each song (its 80 and 100 mean nothing). Same candidate, graded again after the fix in 2026-12-28_chord_regraded |
| `2026-12-27_bass_present_simple` | bass_present | BassPresentAudioAnalyzer | bass_present 81 | bass_present 87 | decided | approved by the owner 2026-12-27. owner, 2026-12-27: yes, into the main analyser and pushed to january |
| `2026-12-27_bass_present_level` | bass_present | BassPresentAudioAnalyzer | bass_present 86 | bass_present 86 | dropped | A small network plus the bass level: 86.2 on the check songs, no better than the bass level alone (86.5). Dropped for the simple rule. |
| `2026-12-25_snare_net` | snare | SnareNetAudioAnalyzer | snare 86 | snare 85 | decided | approved by the owner 2026-12-26. into the main analyser, on january |
| `2026-12-23_vocal_present_more_songs` | vocal_present | VocalPresentMoreAudioAnalyzer | vocal_present 84 | vocal_present 79 | decided | approved by the owner 2026-12-23. into the main analyser as it is; next, finer notes so it misses less |
| `2026-12-23_vocal_present_held_notes` | vocal_present | - | - | - | dropped | 800 made-up held voices and 800 held instruments mixed into the learning songs: at today's false voices the end of Where Is My Mind goes from 6% to 15% heard at best (30% asked), or more singing is missed elsewhere; dropped before the check |
| `2026-12-23_vocal_present_fine_notes` | vocal_present | VocalPresentFineAudioAnalyzer | vocal_present 84 | vocal_present 81 | decided | approved by the owner 2026-12-23. into the main analyser as it is; next, the owner corrects the voice lane of Where Is My Mind |
| `2026-12-23_drums_present_kick_runs` | drums_present | DrumsPresentAudioAnalyzer | drums_present 95 | drums_present 89 | decided | approved by the owner 2026-12-23. into the main analyser as it is |
| `2026-12-22_voice_timbre` | vocal_level, other_level | VoiceTimbreAudioAnalyzer | vocal_level 69, other_level 68 | vocal_level 58, other_level 71 | decided | approved by the owner 2026-12-23. other_level into the main analyser; vocal_level stays in the lab |
| `2026-12-22_vocal_present_net` | vocal_present | VocalPresentAudioAnalyzer | vocal_present 87 | vocal_present 77 | dropped | a voice wrongly reported 6% of the time on the check songs, but 37% of the singing missed (bar: 30%) |
| `2026-12-22_other_level_mid` | other_level | OtherLevelAudioAnalyzer | other_level 65 | other_level 68 | decided | refused by the owner 2026-12-22. kept out of the main analyser until corrected for the voice (the owner, 2026-12-22: "yes let's go"); replaced by 2026-12-22_voice_timbre |
| `2026-12-22_drums_level_rises` | drums_level, drums_present | DrumsLevelAudioAnalyzer | drums_level 75, drums_present 77 | drums_level 78, drums_present 72 | decided | approved by the owner 2026-12-22. Owner, 2026-12-22: 'yes', answering whether drums_level should go into the main analyser, then be committed and pushed to main with band_sub and the truth update; drums_present stays empty |
| `2026-12-22_breakdown_kick_gap` | breakdown | BreakdownAudioAnalyzer | breakdown 93 | breakdown 85 | decided | approved by the owner 2026-12-22. owner, 2026-12-22: yes to the main analyser, commit and push to main |
| `2026-12-22_beat_strength_map` | beat_strength | MapBeatStrengthAudioAnalyzer | beat_strength 78 | beat_strength 81 | decided | approved by the owner 2026-12-22. Owner, 2026-12-22: 'yes', answering whether this change should go into the main analyser and replace the 8 December proposal |
| `2026-12-22_bass_level_low_bands` | bass_level | BassLevelAudioAnalyzer | bass_level 62 | bass_level 80 | decided | approved by the owner 2026-12-22. luc, 2026-12-22: yes (main analyser, addition to AudioIngestion.py, commit and push) |
| `2026-12-22_bar_snare_without_low` | bar_position | SnareBarAudioAnalyzer | bar_position 75 | bar_position 85 | decided | approved by the owner 2026-12-22. Owner, 2026-12-22: 'yes', answering whether this fix should go into the main analyser, then be committed and pushed to main |
| `2026-12-22_bar_downbeat_memory` | bar_position | HabitBarAudioAnalyzer | bar_position 73 | bar_position 82 | decided | approved by the owner 2026-12-22. Owner, 2026-12-22: 'yes', answering whether the 16-bar memory should go into the main analyser |
| `2026-12-22_band_sub_level` | band_sub | SubLevelAudioAnalyzer | band_sub 98 | band_sub 97 | decided | approved by the owner 2026-12-22. Owner, 2026-12-22: 'yes good job!', answering whether band_sub should go into the main analyser, including the addition to music/AudioIngestion.py |
| `2026-12-09_subbeat_comb` | bpm | SubBeatCombAudioAnalyzer | bpm 86 | bpm 71 | dropped | A tempo comb that counts half-beat hits for the tempo instead of against it: 77 -> 86 on the open songs but 90 -> 71 on the check songs (reported raw it loses the halving of doubled slow songs; Nightcall 100 -> 0); beats unchanged |
| `2026-12-09_slow_beats` | beat | HalfBeatAudioAnalyzer | beat 94 | beat 95 | decided | approved by the owner 2026-12-09. Owner, 2026-12-09: 'Yes, promote it', answering whether to promote the halved beats accepting that Piece of My Heart flashes on every other beat |
| `2026-12-09_beat_misses` | beat | HatKickHalfAudioAnalyzer | beat 94 | beat 95 | decided | approved by the owner 2026-12-09. Owner, 2026-12-09: 'Yes, promote it', answering whether to promote the hats-and-kick rule into production |
| `2026-12-09_beat_confidence` | beat | - | - | - | dropped | A beat confidence from the measured accent profile tells false beats from hits no better than production's own peak test (pooled 0.73 vs 0.75) and dropping low-confidence beats loses F1 at every threshold (93.6 -> 93.3 at best); no candidate built |
| `2026-12-09_bar_profile` | bar_position | ChordBarAudioAnalyzer | bar_position 71 | bar_position 82 | decided | approved by the owner 2026-12-09. Owner, 2026-12-09: 'Yes, promote it', answering whether to promote the change of notes into the main analyzer |
| `2026-12-09_accent_comb` | bpm | AccentCombAudioAnalyzer | bpm 83 | bpm 89 | dropped | A comb shaped like the measured accents, used only where it disagrees with production by more than an octave: tempo 77 -> 83 on the open songs (Plastic People 45 -> 99) but 89.8 -> 88.6 on the check songs (Bohemian Rhapsody -9); beats unchanged |
| `2026-12-08_no_beat_pulse` | no_beat | AttackNoBeatAudioAnalyzer | no_beat 93 | no_beat 88 | decided | approved by the owner 2026-12-08. Owner 2026-12-08: Yes, promote it |
| `2026-12-08_fullness_sparse_memory` | fullness | SparseFullnessAudioAnalyzer | fullness 93 | fullness 88 | decided | approved by the owner 2026-12-08. Owner, 2026-12-08: 'Yes, promote it' |
| `2026-12-08_bpm_harmonic_rhythm` | bpm | - | - | - | dropped | the bass changes evenly on both halves of the fast beat in doubled slow songs and mostly on one half in really fast ones; averaged over 30 s it replays at 82.8 against 77.3 on the open tracks, but it needs a bass chroma the front end does not compute (music/AudioIngestion.py, locked), and the front end's own chroma and low bands do not separate the songs |
| `2026-12-08_beat_strength_decay` | beat_strength | DecayBeatStrengthAudioAnalyzer | beat_strength 78 | beat_strength 79 | decided | refused by the owner 2026-12-22. Owner, 2026-12-22: 'yes', answering whether 2026-12-22_beat_strength_map should go into the main analyser and replace this proposal |
| `2026-12-04_octave_backbeat` | bpm | OctaveJudgeAudioAnalyzer | bpm 77 | bpm 90 | decided | approved by the owner 2026-12-04. Owner: I like your idea, so let's do it. The most important thing is to have the beats, not to know the BPM. Prefers the lowest tempo. |
| `2026-12-04_beat_strength` | beat_strength | BeatStrengthAudioAnalyzer | beat_strength 77 | beat_strength 79 | decided | approved by the owner 2026-12-04. Owner: '(b) Accept one model', answering whether to accept the one separation model for the strength truth; promoted under the owner's rule of 2026-12-01: 'If the results are better than our current model, let's just use the better one.' |
| `2026-12-04_beat_lookahead` | beat | LookaheadBeatAudioAnalyzer | beat 90 | beat 91 | decided | approved by the owner 2026-12-04. Owner: 'first the most important thing is the beat. So if we have a better beat now, we promote it. We promote it, we commit, we push. Then we'll take care of bar position.' Promoted into music/BeatPlanner.py. |
| `2026-12-04_bar_position` | bar_position, beats_per_bar | BarPositionAudioAnalyzer | bar_position 50, beats_per_bar - | bar_position 66, beats_per_bar - | decided | approved by the owner 2026-12-04. Owner: 'we'll keep our results here; add it to our analyzer since we don't have anything yet, we might as well have that.' Promoted into music/BarPositionSignal.py; beats_per_bar stays empty. |
| `2026-12-04_bar_on_planned_beats` | bar_position | BarCount8AudioAnalyzer | bar_position 65 | bar_position 72 | decided | approved by the owner 2026-12-05. Owner, 2026-12-05: 'Yes, promote it' |
| `2026-12-02_kick_level_envelope` | kick_level | KickLevelAudioAnalyzer | kick_level 68 | kick_level 68 | decided | approved by the owner 2026-12-02. approved by the owner 2026-12-02: 'Yes, promote it'. |
| `2026-12-01_kick_present_strict` | kick_present | KickPresentStrictAudioAnalyzer | kick_present 87 | kick_present 90 | dropped | 3 kicks in the 3 s on each side: 87 on the open tracks (production 81) but only 89.6 against 89.1 on the check tracks, bought by losing 9 points of 'right while on' and switching 0.6 s earlier at the edges; dropped, a hysteresis variant is the next try |
| `2026-12-01_kick_present_hold_new_kicks` | kick_present | KickPresentHold2AudioAnalyzer | kick_present 94 | kick_present 90 | dropped | the hold rule on the new kicks: 94.3 on the open tracks (production 91.9) but 89.9 against 91.6 on the check tracks; dropped, production's kick_present is the best since the kick decay test |
| `2026-12-01_kick_present_hold` | kick_present | KickPresentHoldAudioAnalyzer | kick_present 89 | kick_present 90 | dropped | production's kick stretches kept only once their kicks get dense (5 in 4 s on each side): 89 on the open tracks (production 81) but 89.6 against 89.1 on the check tracks, the same as the previous run; dropped, the check tracks hold almost none of the false-kick passages this fixes |
| `2026-12-01_kick_false_alarms` | kick | KickDecayAudioAnalyzer | kick 82 | kick 87 | decided | approved by the owner 2026-12-01. approved by the owner 2026-12-01. Owner: 'If the results are better than our current model, let's just use the better one.' |
| `2026-11-30_loudness_bands` | loudness | BandLoudnessAudioAnalyzer | loudness 94 | loudness 97 | decided | approved by the owner 2026-11-30. Owner: 'Promote it and we don't care if it changes how the mode will react. We will keep the mode as they are and what they read is a little bit better.' Said after being told that Avalanche_bands, Beat_blast_kick and Ripple_kick read loudness (the first proposal said no mode did). |
| `2026-11-30_fullness_bands` | fullness | BandFullnessAudioAnalyzer | fullness 93 | fullness 88 | decided | approved by the owner 2026-11-30. Owner: 'Yes, add it', to adding the new fullness signal to the main analyzer. Promoted the same day into music/FullnessSignal.py. |
| `2026-11-29_brightness_bands` | brightness | BandBrightnessAudioAnalyzer | brightness 91 | brightness 91 | decided | approved by the owner 2026-11-29. Owner: 'yes', to putting the new brightness into the main analyzer. Promoted the same day into music/BrightnessSignal.py. |
| `2026-11-27_no_beat` | no_beat | NoBeatSlotAudioAnalyzer | no_beat 89 | no_beat 87 | decided | approved by the owner 2026-11-27. Owner: 'yes, we need that'. Promoted the same day into music/BandKickSignals.py. |
| `2026-11-27_best_beat` | beat, bpm | MultiBandSixSignalsAudioAnalyzer | beat 76, bpm 71 | beat 85, bpm 78 | decided | approved by the owner 2026-11-27. Owner: 'add the six signals to MultiBandOnsetAudioAnalyzer and put it as the main'. Done the same day: the signals are in that model itself and it is the default. |
| `2026-11-27_bands_kick` | kick, kick_present, band_bass, band_mid, band_high | BandKickSlotsAudioAnalyzer | kick 75, kick_present 81, band_bass 82, band_mid 89, band_high 93 | kick 85, kick_present 89, band_bass 84, band_mid 88, band_high 94 | decided | approved by the owner 2026-11-27. Promoted the same day to music/BandKickSignals.py. |

The work list is `BACKLOG.md`. A run that is "waiting for the owner" also appears in `research/INBOX.md`.
