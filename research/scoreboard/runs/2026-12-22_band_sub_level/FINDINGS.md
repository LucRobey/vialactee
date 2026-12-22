# Findings of run `2026-12-22_band_sub_level`: `band_sub` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **The slot can be filled almost perfectly: 97.9 on the open songs, 96.5 on the check songs.** The score is this high
   because the truth is the same measurement made offline. It shows the live value is right and on time (0 ms late on
   all ten open songs), not that a hard problem was solved.
2. **Deep sounds and bass are two different things.** In the truth, the level under 60 Hz follows the level from 60 to 250 Hz
   with a correlation of only 49 on average over the open songs, and of 1 on Plastic People. A lamp driven by `band_bass` does not show the deep end.
3. **Nothing the analyzer had could stand in for it.** `band_bass` read as `band_sub` scores 48.6. The lowest of the 16
   bands scores 61.5, from 26 (Piece of My Heart) to 88 (Roadgame).
4. **The front end has no band that low.** Its lowest band of 32 runs from 20 to about 185 Hz and is centred on 97 Hz.
   But the spectrum it computes on every tick holds four frequencies between 20 and 60 Hz (21.5, 32.3, 43.1, 53.8 Hz).
5. **The edge at 60 Hz is soft.** A pure tone at 65 Hz still reads 0.77 where a 40 Hz tone of the same level reads 0.93;
   at 80 Hz it reads 0.27, at 100 Hz 0. The truth has the same softness, so the score cannot show it.

## The mathematics

The front end keeps the last N = 4096 samples x[n] (93 ms), and fades both ends with a window w[n]. For each of the four
frequencies, k = 2 to 5 (k times 10.77 Hz), how much of it is in the sound:

    X_k = sum over n of  x[n] w[n] exp(-2 i pi k n / N)

Their energy, scaled so that 0 dB is a full-scale signal:

    E  = 2 / (N * sum of w[n]^2) * (|X_2|^2 + |X_3|^2 + |X_4|^2 + |X_5|^2)
    dB = 10 log10(E)

Placed on a fixed scale from 0 to 1:

    band_sub = clip( (dB - LOW) / (HIGH - LOW), 0, 1 )        LOW = -60 dB,  HIGH = -10 dB

LOW is a deep sound too quiet to notice under the music; HIGH is just above the deepest passages of the open songs
(-12 dB). So 0.02 is one dB, and 0.2 is 10 dB. The scale does not adapt to the song: a song with little deep sound reads low all along.
The value waits in a line and is written when the speakers play it.

The truth (`curves.sub_db`, `research/truth/measures.py`) is the same dB, from the same window length, 20 times a
second, without the scale. The score is the correlation between the two where the music is audible. What is lost, about 2 points, is
mostly the clipping under -60 dB: without limits the replay gives 99.4.

## One moment, worked through

Plastic People, second 210 (averages over that second): the music is loud (-22.2 dB) with a strong bass (-27.0 dB), but almost nothing under
60 Hz (-55.9 dB):

    band_sub  = (-55.9 + 60) / 50 = 0.08 from the average dB; the slot averages 0.04
                (the scale stops at 0, and the value moves within the second)
    band_bass = 0.77        loudness = 0.62

46 seconds of this song are like that: loud (over -30 dB), with the deep end under -50 dB. No slot showed it until now.

## What was tried

Offline replay on the open songs, `sweep.py` (output in `sweep.txt`); the kept line was then graded (97.9, the same).

| Scale | Score | Kept? |
|---|---|---|
| dB without limits | 99.4 | no: a slot goes from 0 to 1 |
| fixed, -50 to -5 dB (the scale of `loudness`) | 93.1 | no: Piece of My Heart falls to 77 |
| **fixed, -60 to -10 dB** | **97.9** | **yes** |
| fixed, -60 to -15 dB | 97.9 | no: same score, less room at the top |
| fixed, -70 to -10 dB | 99.1 | no: gives light to sounds nobody hears |
| fixed, -80 to -10 dB | 99.4 | no: same reason |
| ceiling that falls slowly, as in `band_bass` (4 settings) | 90.1 to 90.8 | no: Roadgame falls to 64-67 |

I chose -60 to -10 by judgement, not for the best score: 1 to 1.5 points were given up for a wider visible swing.
The stand-ins, the tones and the worked moment come from `facts.py` (output in `facts.txt`).

## What is still open

- `band_sub` is on a fixed scale, `band_bass`, `band_mid` and `band_high` on a scale that follows the song. They cannot be compared with one another as they are.
- The edge at 60 Hz would be sharper with a longer window (8192 samples), at the price of a slower response. Not tried.
- Live sound through a microphone: many microphones hear little under 60 Hz. Not tested.
