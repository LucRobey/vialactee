# research/truth: the source of truth, automatic draft

One file per track (20 tracks) saying what is in the music and when. This folder holds the **machine pass**, with
the owner's corrections by ear laid over it. State on 2026-11-28: the owner has checked the no-beat lane on all
20 songs (`labels/`: corrected by hand on 8, accepted as drawn on 12); every other lane is still the machine's
draft, except the ones the owner checked on 2026-12-23: the voice of 04, the drums of 02, 03, 07, 11, 13, 14 and 16. A `vocal_present`
lane checked by ear is graded on the whole song, the others only where two separation tools agree. `REVIEW_LIST.md` says what the owner's ear should check next. Design:
`research/analyzer_trials/papers/P1_source_of_truth.md`. Variables wanted:
`research/analyzer_trials/VARIABLE_LIST.md`.

## Build

The heavy tools (beat trackers, stems, chords, drum model) are run first by the scripts in
`research/analyzer_trials/` and leave their results in `research/analyzer_trials/output/`. Then, from the
repository root:

    research/analyzer_trials/.venv/Scripts/python.exe -m research.truth.build_truth [track ids...]

About 8 s per track. It writes `tracks/<id>.json`, `tracks/<id>.curves.npz` (not committed, rebuilt on demand)
and `REPORT.md`. Tests: `python -m pytest research/tests/test_truth_pipeline.py`.

| File | Role |
|---|---|
| `build_truth.py` | gathers every source, lays the owner's timings on top, writes the truth files |
| `measures.py` | direct measurements on the mix and the stems: levels, bands, brightness, silence, kick stretches, breakdowns, risers, layers |
| `meter.py` | main beats against half-beats, tempo, position in the bar from two trackers' downbeats |
| `sections.py` | section changes: bar lines where the music after differs from the music before (a family of instruments in or out, a step in loudness or brightness), put on the exact beat, with the reason in words |
| `buildups.py` | a weak first guess (level W) of the build-ups and of possible drops, for the owner to correct: tension rising (brighter, louder, a drum roll) before the kick or the full sound comes back |
| `review_list.py` -> `REVIEW_LIST.md` | song by song, what the owner's ear should check in the review tool (drop, build-up, no beat, section change) |
| `labels.py` | lays the owner's corrections (`labels/<id>.json`) over the draft: owner-placed items become H, a lane ticked "checked whole" becomes A |
| `review_server.py`, `review.html` | the review tool (below) |
| `report.py` | `REPORT.md`: one line per track and the list of what most needs a human ear |

## Review tool

    research/analyzer_trials/.venv/Scripts/python.exe -m research.truth.review_server

then open http://127.0.0.1:8766 (or start `truth-review` from `.claude/launch.json`). One page per track: the
sound, one combined beat lane, one lane per drum piece, per kind of stretch and per curve. Marks and stretches
can be dragged, added, deleted; a beat can be made the "1" of the bar. Every change is saved at once to
`labels/<id>.json`. Those files are the owner's word and are committed; `build_truth.py` reads them and never
writes them. Run `build_truth.py` again to fold the corrections into `tracks/<id>.json`; then
`python -m research.truth.review_list` rewrites `REVIEW_LIST.md`, and the scoreboard
(`research/scoreboard/README.md`) is run again to grade against the corrected truth.

## The live mirror

Every value of a truth file that describes the music has a matching slot in the analyzer, at
`listener.signals` (`music/MusicSignals.py`). The list is `config/music_signals.json`; the contract is
section 6 of `docs/contracts/music_analyzer_contract.md`. `research/tests/test_truth_contract_parity.py` fails
if a value is added to the truth without a slot, or the reverse.

## Levels of evidence

Every value carries one: **H** timed by ear, **A** accepted by ear, **M2** two tools agree, **M1** one tool,
**W** known weak, **X** exact by construction (a direct measurement of the mix). Only H, A, M2 and X may grade
the analyzer. M1 is shown by the scoreboard as indicative only ("all truth"); W is never counted at all
(`research/scoreboard/README.md`, "Rules of the grading").

## What a truth file holds

| Key | Content | Level today |
|---|---|---|
| `beats` | time, main beat or half-beat, votes of the three trackers, tempo, position in the bar, strength, drum pieces on the beat | M2 where two trackers agree |
| `meter` | beats per bar, and whether the two trackers count bars the same way | M2 / M1 per beat (`bar_pos_level`) |
| `style` | the style of the whole song, from `styles.json` (since 2027-01-01) | M1: the group given by the network that the live `style` uses, so it cannot say whether that network is right; A on 17 and 20 |
| `regions.no_beat`, `regions.beat_confirmed` | no beat to follow; stretches the owner confirmed have a beat | H / A on all 20 tracks since 2026-11-27 (14 have a no-beat stretch, 6 have none) |
| `regions.kick_present`, `regions.breakdown`, `moments` | where the kick keeps coming; where it leaves and returns, with the loudness jump | M2 where the trained model agrees with the measurement |
| `drops` | a kick return with a jump in loudness of 3 dB or more (M1); other places where the music comes back, as possible drops (`buildups.py`, W) | M1 / W until the owner checks them |
| `regions.buildup` | tension rising before the music comes back: a first guess (`buildups.py`) | W until the owner checks them |
| `drums.pieces` | kick, snare, tom, hat, cymbal hits from the trained model (ADTOF), each `[time, strength, level]` | kick M2 when a measured low-band peak matches; snare M2 when a second tool, DrumSep, has the hit too (`second_snare_opinion`; since 2026-12-25; not in 18, where they disagree); hat M2 when DrumSep hears metal there too (`second_hat_opinion`; since 2026-12-27; not in 03 and 06): which metal it is, hi-hat, ride or crash, rests on ADTOF; tom and cymbal M2 when LarsNet hears them too (`third_opinion.py`; since 2026-12-28; only in songs with at least 8 such hits: tom 01 to 08 and 16, cymbal 01 to 07); the rest M1 / W |
| `regions.bass_present`, `drums_present`, `vocal_present`, `other_present` | a stem is loud in itself and not far under the mix | M1 |
| `regions.silence` | mix under -50 dB | X |
| `regions.riser` | the sound without the voice, above 300 Hz, keeps climbing for seconds (`risers.py`, since 2026-12-28) | M2 where four measurements agree (two separations, two weightings), else W |
| `sections` | section changes from `sections.py`, each with a strength and what changed; in 05, 13 and 17 the owner's answers instead (20 new parts, 2026-12-29: the tool was right on 15 of 22), and in 04, 06 and 12 the parts the owner heard and placed exactly (25, 2026-12-30) | M1; A where the owner said yes; W for the last 10 s of a song (the song ending) and where the owner was not sure or not asked |
| `chords`, `sections_old_rule` | BTC chords, with a second opinion in `chords.second` (`analyzer_trials/chords_by_notes.py`, since 2026-12-28; only the moments where both agree grade); the first novelty boundaries, kept for comparison | M1; W |
| `curves` | 20 values per second: loudness, four bands, brightness, fullness, layers, level of each stem, kick band (`kick_db`, Demucs drum stem); since 2026-12-01 also `kick_db_2` (the same band on the Open-Unmix drum stem, `analyzer_trials/run_openunmix.py`) and `kick_agree` (1 where the two are within 6 dB of their usual gap) | X for the mix, M1 for stems; `kick_db` M2 where `kick_agree` is 1 |

The owner's first timings (2026-11-22) live in `research/analyzer_trials/hand_labels.json`; everything corrected
since lives in `labels/`. The pipeline never overwrites either: where the owner has spoken, the machine's
value is dropped.

## Known limits

- Kick stretches matched the owner's three timed edges on Plastic People within 0.7 s. That is one track.
- The drum model was trained on rock, metal and pop with acoustic kits. Its hits on electronic tracks are unchecked.
- "M2" for a drum piece other than the kick does not exist yet: mix and stem are two runs of one model.
- Risers are a first guess. No tool finds a drop or a build-up: "the kick returns" is measured, and the
  build-ups and possible drops of `buildups.py` are weak guesses (level W) that the scoreboard never counts.
  They become truth only when the owner has accepted, moved or redrawn them in the review tool.
- Bars are counted in blocks of 16 beats; a block where the two trackers disagree follows one of them and is
  marked M1.
