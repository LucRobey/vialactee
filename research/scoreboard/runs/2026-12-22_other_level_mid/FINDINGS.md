# Findings of run `2026-12-22_other_level_mid`: `other_level` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **The level of the guitars, synths and keyboards can be followed in part: 64.8 on the open songs, 67.8 on the check songs.** `band_mid`, the
   closest slot we had, gives 51.3 and 55.9. The candidate is ahead on 19 songs and level on Flashback (80.0 against 80.3).
2. **It cannot tell a voice from an instrument.** Where the voice is at least 10 dB louder than the instruments, the signal reads about as high
   as where the instruments are 10 dB louder than the voice (Sweet Child O' Mine 0.74 and 0.77, Nightcall 0.71 and 0.75). It is really "the held sounds of the
   middle, voice included".
3. **So the score depends on the singing.** The five songs where the voice comes within 10 dB of the instruments less than 30% of the time average 81.0; the
   fifteen others 61.3. Worst: Sucker for Pain (35.6), Stayin' Alive (39.3), Sugar (42.2), Sweet Child O' Mine (45.2).
4. **Leaving the drums out is what helps.** Bands 3 to 12 alone give 55.0; the smallest value of the last 9 ticks brings 63.5; smoothing 64.4 (replay).
5. **A cleverer mix does no better.** A mix of 48 levels fitted on nine songs and tried on the tenth gives 64.6. The limit is the ingredients, not the formula.

## The mathematics

P_b is the power of band b, the square of the front end's value. Bands 3 to 12 of 32 have their centres from 277 to 1742 Hz.

    held = sum over b = 3..12 of  min( P_b over the last 9 ticks )       9 ticks = 0.15 s: a drum hit is gone, a chord stays
    v    = 10 log10(held + 1), smoothed with a time constant of 0.05 s
    other_level = clip( (v - 30) / 35, 0, 1 )                            30 dB reads 0, 65 dB reads 1; no automatic gain

These dB are those of the front end's band values, not of full scale. The value is released 0.12 s earlier than the look-ahead, to make up for the
lateness of the minimum and the smoothing.

The truth is the level in dB of the "other" track made by Demucs, 20 times a second, counted where Open-Unmix gives the same level within 6 dB after their
usual gap (79% of the audible time on average). The score is the correlation over those moments, at the best lag within 1 s. The second tool itself scores 92.7 and 92.4.

## One moment, worked through

Come Together, 42.08 s, a drum hit: the ten bands jump from 45.7 to 58.0 dB, and the held part does not rise (31.3 dB). The slot reads 0.35, where the band level
alone would have read (58.0 - 30) / 35 = 0.80. The truth has the drums at -21 dB and the instruments at -49 dB.

## What was tried (offline replays on the open songs, `tune.py`, `tune2.py`, `tune3.py`)

| Family | Best score | Kept? |
|---|---|---|
| Level of the whole mix | 42.1 | no |
| Level of a range of bands | 55.5 (bands 3 to 8) | range kept near: 3 to 12 |
| Smallest value of the last 3 to 18 ticks in each band | 63.8 | yes, 9 ticks: 12 and 18 are later for 0.3 more |
| Mean of the dB, or roots added, instead of the powers | 64.3 | no: the same |
| Smoothing | +0.9 | yes, 0.05 s |
| The same hold on each fine frequency of the spectrum | 65.5 | no: 1 to 2 points for 145 values more to keep per tick |
| Fitted mix of 48 levels, song left out | 64.6 | no: the same |
| Low end of the scale from 20 to 50 dB | flat from 20 to 35, then falls | 30 |

The graded candidate gives 64.8 (`OPEN.md`), one grade; the check gives 67.8 (`CHECK.md`). `facts.py` and `moment.py` give the other numbers; they were run after the check.

## What is still open

- Telling a voice from an instrument. The best lag is 0.3 to 0.4 s late on Message In A Bottle, Sucker for Pain and Another One Bites The Dust: a guess is that the voice drives the match there.
- `vocal_level` (M38) has the same difficulty the other way round. If a voice can be found, taking it away would also help this signal.
- Without look-ahead the signal would be about 0.12 s late.
- Tested on files, not with a microphone. Cost on the Raspberry Pi not measured.
