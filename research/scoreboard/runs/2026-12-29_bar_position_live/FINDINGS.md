# Findings of run `2026-12-29_bar_position_live`

1. **With live sound the bar count had never worked: 25% right, chance.** A beat is measured from the sound up to two beats after it. With 5 s of look-ahead that sound is there; with live sound it is not, `_features` answered "not yet" at every beat, and with no evidence at all the answer stayed on 1 for the whole song. No score showed it: the scoreboard always runs with the look-ahead.
2. **Letting the beat wait fixes it: 74.1 on the open songs, 78.2 on the check songs** (76.6 and 84.0 with the look-ahead). What is still missing against the look-ahead is the evidence of the beats to come.
3. **A network that hears "the first beat of a bar" does not help on average.** Learned from Beat This on 142 other songs, alone it is right 35 to 53% of the time. Added to the count (weight 0.5 to 2) it lifts Roadgame 80 to 93, You Know I'm No Good 91 to 100, Sweet Child O' Mine 90 to 95, and sinks Genesis 45 to 10 and Plastic People 89 to 55. Best mean 75.3 against 76.7.
4. **What is left is not in this count.** Piece of My Heart (25): beats played every other one. Genesis (45): right 45% of the beats, exactly half a bar off on 47%.

## Mathematics

s = positions the count moves on at a beat (0, 1 or 2); T = sum of s. A beat at song time a, with interval h, counted at T_a, is measured once a + 2h has been heard, then for each position p

    S[(p + T - T_a) mod 4] += e_p        (e_p: the evidence of today's count, unchanged)

With the look-ahead T = T_a: nothing changes (0 differing moments in the ten open songs).

## Method and limits
- Live = the same recording and grading with a look-ahead of 0 (`live.py`). `beat` is the same in both.
- The settings were tried again for live sound (`barsweep.py`): 73.9 to 75.5, inside the noise of ten songs, so none was changed.
- The replay (`barsim.py`) agrees with the analyser within 1 point.
