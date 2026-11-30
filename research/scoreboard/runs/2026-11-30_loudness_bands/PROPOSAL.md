# Proposal to the owner: `loudness` (run `2026-11-30_loudness_bands`, 2026-11-30)

> **Decision: approved by the owner on 2026-11-30** ("Promote it and we don't care if it changes how the mode will
> react. We will keep the mode as they are and what they read is a little bit better") and promoted the same day into
> `music/LoudnessSignal.py`; `modes/` unchanged. The text below is the proposal, with the correction made before the
> promotion; `candidate_as_graded.py` is the code that was graded.

## What is proposed
Today the `loudness` signal is a copy of an older level that keeps adjusting its own volume, so it only loosely says
how loud the music is. The proposal measures it: on each tick, the energy of the 32 sound bands the analyzer already
has is added up and expressed in decibels. On the tracks tuned on, it is typically 1 dB away from the exact
measurement (19 times out of 20 within 4 dB) and, on nine tracks of ten, no delay shows in 50 ms steps.

**It changes what three modes do** (correction of 2026-11-30: the first version of this proposal said no mode reads
`loudness`; that was wrong, my search missed them). `Avalanche_bands_mode`, `Beat_blast_kick_mode` and
`Ripple_kick_mode` read it, mainly for the speed of their movement and, in Beat blast, for the light of the breaks.
The new value is higher and varies less (middle 0.70 instead of 0.44), so they would move faster and react less to
quiet passages. None of this has been watched, and their flash safety has not been re-measured with it. If those three
modes are pointed at the older level (`listener.asserved_total_power`, the value they get today), they behave as
before. The other older levels that modes use are not touched.

The scale is fixed: 0 is -50 dB or less (what the truth calls silence), 1 is -5 dB or more, and 0.22 is 10 dB. So a
quiet passage reads quiet, and a quiet song reads quiet. In practice nine tenths of the audible music sits between
0.48 and 0.83, around 0.70.

## Results (0 to 100)

| Signal | Production, tracks not looked at | Candidate, tracks tuned on | Candidate, tracks not looked at |
|---|---|---|---|
| `loudness` | 69.8 | 94.0 | 96.5 |

Gate: no other signal got worse, on the open tracks and on the check tracks.

The score says how closely the signal's ups and downs follow the curve measured on the recording (100 = exactly). The
truth is an exact measurement on all 20 songs, not a tool's opinion. On the open tracks, production runs from 44 to 84
and the candidate from 77 to 99.

## What I ask you
Shall this loudness, on a fixed scale, replace the copied value in the main analyzer?

## What this result does not tell you
- **Nobody has seen it drive a light.** It follows every drum hit. A mode that wants a slow swell has to smooth it.
- **The score does not judge the scale.** It compares shapes only, track by track. The two ends (-50 and -5 dB) are my
  choice. Because most music uses only 0.48 to 0.83, a mode that maps it straight to brightness would look rather
  flat. Starting the scale at -40 dB would spread it more, at the price of about 1% of the quieter music reading 0 and
  under 1 point of score.
- **It depends on the input volume.** If the source is turned down, the signal reads lower (10 dB less is 0.22 less).
  Production's level adapts to the volume instead. The level that reaches the installation through Spotify or the
  cable input was not measured; only the audio files were replayed.
- **Weakest on deep, bare bass.** The front end averages each band, so a single low note reads quieter than a full
  sound of the same strength. Plastic People scores 77 (typically 1.8 dB off, 19 times out of 20 within 6.7 dB);
  Roadgame scores 90. Because that song repeats, the scoreboard finds an equally good match one second off there; at
  the exact time it scores 76.
- **One number was measured on the open tracks:** the bands read 3.3 dB under the true level, and that is added back.
  It moves the values, not the score. The other choice, how a band is turned into energy, is the physical formula
  already used for `brightness`; ten variants were tried and the best beat it by under half a point.
- **Cost on the Raspberry Pi is not measured.** On this PC the added code takes about 3 millionths of a second per
  tick. The scoreboard's timing of the whole step (+23%) was taken with other work running at the same time and does
  not match that; I did not repeat it.
- Promotion would mean moving the rule into `music/` and removing `loudness` from the copied signals, both yours to
  approve.
