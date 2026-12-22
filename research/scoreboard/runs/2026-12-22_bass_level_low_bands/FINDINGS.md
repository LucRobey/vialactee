# Findings of run `2026-12-22_bass_level_low_bands`: `bass_level` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **The level of the bass line can be followed without separating it: 62.1 on the open songs, 79.7 on the check songs.** On the
   songs with checked truth, `band_bass`, the closest slot we had, gives 47.4 (9 open songs) and 62.4 (10 check songs); the candidate 63.9 and 79.7. It is ahead on all 19.
2. **Two ideas make the difference.** Looking only at 54 to 162 Hz, and keeping the smallest value of the last 4 ticks (67 ms): a note is held,
   a kick thump is not. Smoothing over 50 ms adds a little.
3. **The open mean is pulled down by one song whose truth is poor.** On Piece of My Heart the two separation tools agree 30% of the time, and even there
   the second tool scores only 26.7 against the first. The candidate gets 3.9. No method could do well on it. I left it in the mean.
4. **Taking the middle of the sound away does not help** (it costs 2 to 29 points), and a mix of 12 features fitted on the other songs gives 62.4 against
   64.7 for the simple formula in the same replay. So the simple formula was kept.
5. **Being on time costs a little.** The best replay (smallest of 6 ticks, smoothing 0.1 s) scores 64.7 but is about 0.1 s late. The version kept scores 63.8 in the
   replay and is about 0.07 s late, which the look-ahead hides today. Without look-ahead it would be that late.

## The mathematics

X_k is frequency k of the last 4096 samples, windowed; k = 5 to 15 is 54 to 162 Hz. N = 4096.

    P_k  = 2 / (N * sum hann^2) * |X_k|^2                 power, 1 for full scale
    held = sum over k of min( P_k over the last 4 ticks )
    dB   = 10 log10(held), at least -55, smoothed with a time constant of 0.05 s
    bass_level = clip( (dB + 55) / 45, 0, 1 )

The truth is the level in dB of the bass track made by Demucs, 20 times a second, counted where Open-Unmix gives the same level within 6 dB
after their usual gap (63% of the audible time on average). The score is the correlation over those moments, at the best lag within 1 s.
Sweet Child O' Mine agrees only 17% of the time: it is graded on one tool.

## Reliability

- The check songs score higher than the open ones, so the settings are not fitted to the open songs.
- The best lag is between 0.1 s early and 0.15 s late, except on Piece of My Heart and Palladium, where it is meaningless (0.8 s).
- A kick with a long tail, or a low guitar or piano, still reads as bass. Not measured.
- Tested on files, not with a microphone. Cost on the Raspberry Pi not measured.

Reproduce: `prep.py`, then `tune.py`, `tune2.py`, `tune3.py`, `tune4.py`, and `facts.py`, in this folder.
