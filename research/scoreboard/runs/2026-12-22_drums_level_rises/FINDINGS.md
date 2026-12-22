# Findings of run `2026-12-22_drums_level_rises`: `drums_level` and `drums_present` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **The level of the drums can be followed without separating them: 74.6 on the open songs, 78.0 on the check songs.**
   The best signal the analyzer already had, `beat_strength`, follows it at 61.8 on the open songs; `loudness` at 51.8.
2. **Drums jump, the rest does so less.** Counting only how much each band rose in the last two ticks (33 ms) is what works.
   How long the level is held afterwards matters less: falls from 45 to 70 dB a second give 71.5 to 72.1.
3. **Low bands must count more, which surprised me.** Favouring the treble, where the cymbals are, costs 8 to 19 points: voices and guitars also jump there. That last part is a guess.
4. **The two separation tools agree on the drum level 64% of the audible time** (within 6 dB, after their usual gap), from 30%
   on Sucker for Pain to 90% on Message In A Bottle. The score counts only those moments. On them, the second tool scores 93 against the first: that is the most one could hope for.
5. **"Are drums playing" is not solved.** `drums_present` gets 77.2 on the open songs and 71.8 on the check songs, where 50 is a
   coin toss, and it is near a coin toss on Sucker for Pain, Another One Bites The Dust, Roadgame, Where Is My Mind and Nightcall. Its truth is
   weak too: the two tools contradict each other during 39% of Piece of My Heart and 32% of Another One Bites The Dust.

## The mathematics

P_b is the power of band b on this tick (the square of the front end's value), b = 1 (low) to 32 (high). What rose in the last two ticks:

    rise = sum over b of  b^(-1/2) * max(0, P_b(now) - P_b(2 ticks ago))

The weight b^(-1/2) makes band 1 count 5.7 times more than band 32. In dB, held and falling at a fixed speed, dt being the length of a tick (1/60 s):

    v = max( 10 log10(rise + 1),  v - 55 * dt )

so a hit fades by 55 dB in a second. These dB are those of the front end's own units, not of full scale. Placed between 0 and 1:

    drums_level = clip( (v - 50) / 25, 0, 1 )

And the exploration:

    drums_present = ( mean of drums_level over the last 2 s ) > 0.35

Nothing here uses the future, so both work the same with a look-ahead of zero; the value only waits for the speakers.

The truth is the level in dB of the drum track made by Demucs, 20 times a second. It is trusted where Open-Unmix, a
second tool, gives the same level within 6 dB (`curves.drums_agree`, added on 2026-12-22, the rule of `kick_level`). The score is the correlation over those moments.

## One moment, worked through

Sweet Child O' Mine, a hit at 100.72 s:

| Time | rise | in dB | v (held) | drums_level |
|---|---|---|---|---|
| 100.67 s, before | 146,000 | 51.7 | 56.6 | 0.26 |
| 100.72 s, the hit | 8,110,000 | 69.1 | 69.1 | 0.76 |
| 0.1 s later | 4,850 | 36.9 | 69.1 - 5.5 = 63.6 | 0.54 |
| 0.2 s later | 117,000 | 50.7 | 58.1 | 0.32 |

## What was tried

Offline replay on the open songs (`prep.py`, then `tune.py`; output in `tune.txt`). The kept rule was graded once: 74.6, the same as the replay.

| Rule | Score | Kept? |
|---|---|---|
| what stands above the lowest level of the last 12 ticks | 67.3 to 68.6 | no |
| rise over 1, 2 or 4 ticks, all bands equal | 71.5, 71.3, 70.3 | 2 ticks |
| band weight b^-1, b^-0.5, b, b^2 | 71.7, 72.1, 64.1, 52.8 | b^-0.5 |
| fall of 30, 45, 55, 70, 90 dB a second | 68.1, 71.5, 72.1, 71.8, 70.7 | 55 |
| scale from 40, 45, 50, 52 or 55 up to 75 | 73.0, 73.7, 74.6, 74.8, 74.5 | 50 |
| a weighted sum of 18 inputs, learned on nine songs and tried on the tenth | 64.6 | no, worse than the simple rule |
| `drums_present`: mean over the last 2 s; over 2 s on each side | 75.4; 76.1 (where the tools agree) | the last 2 s, no future needed |

The learned sum is from an earlier script, not kept in this folder. The score is flat around every constant kept, so none is finely tuned.

## What is still open

- **Sucker for Pain (40.7)** is the weak song. The two tools hear almost no drums in it (2% of the time), so there is little to follow.
- A guitar or a voice that attacks hard reads as drums. Not measured song by song.
- `drums_level` depends on the input volume: 10 dB quieter reads 0.4 lower.
- `drums_present` needs a better truth first: the owner's ear on the moments where the tools disagree, starting with Piece of My Heart and Another One Bites The Dust.
