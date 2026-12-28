# Findings of run `2026-12-28_beats_per_bar_three`: `beats_per_bar` (2026-12-28)

## What I found
1. **It hears songs in three.** Six of the seven say 3 for 38 to 91% of their first 150 s, 59% on average over the seven; the first 24 beats always say 4.
2. **It rarely says 3 in a song in four**: 2.1% of the time on 26 songs never looked at (one song, Power, 54%), 1.6% on the 107 looked at, 0 on the ten open songs of the truth.
3. **The two methods are independent and agree.** Ranked by the accents alone, over the whole of each song, the first six of 120 songs were six that Beat This counts in three or six.
4. **With live sound it is weaker**: 35% on the same seven songs instead of 59. The beats are placed later and less surely without the look-ahead.
5. **The score of the scoreboard means little here**: its 20 songs are all in four, so a signal stuck on 4 has 100.

![songs](SONGS_IN_THREE.png)

Missed: L'Irlandaise. Called 3 by mistake: Sunken Sailor (61%), Power (54%), Good Vibrations (36%), Atmosphere (32%).

## The mathematics
z_j(n) is accent j (low, mid, high onset, change of the spectrum, change of the notes) of beat n, against its running mean and spread, within +-2.5.

    C_k   = sum_j z_j(n) z_j(n - k), fading over 48 beats;  E = C_0
    three = (C_3 + C_6 / 2 - C_4 - C_8 / 2) / E
    3 when three > 0.20,  4 when three < -0.05,  unchanged in between

In a song in three a beat looks like the one three beats before; in a song in four, like the one four before.

## Reliability
- Only seven songs in three, all looked at while tuning. No unseen song in three was available: how it does on others is not known.
- "In three" is what a beat tracker says, not an ear. Chanson pour l'auvergnat and Five Years are waltz-like for certain; the others are not checked.
- 5, 7 and other counts are not looked for: it says 3 or 4.
- `bar_position` still counts to four, also in a song in three.
