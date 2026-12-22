# Findings of run `2026-12-22_breakdown_kick_gap`: `breakdown` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **"The kick has left" can be told from the kicks the analyzer already confirms: 93.1 on the open songs, 85.2 on the check songs** (50 is a coin toss).
2. **The gap between the two comes from one song.** Pumped Up Kicks scores 49.4; the four other check songs score 85.8 to 97.7.
   In its breakdown (192 s to 207 s) the analyzer hears 17 kicks where the drum track holds almost nothing in the low end. Something else is taken for a kick. I did not find out what.
3. **The simplest rule does nearly as well.** Saying "breakdown" whenever `kick_present` is off, after the first kicks, scores 89.9 on the
   open songs and 85.9 on the check songs, so on the check songs the candidate is 0.7 under it. What the candidate gains is fewer false
   alarms: it is on by mistake during 3.4% of an open song and 5.0% of a check song on average, against 8.0% and 8.0%.
4. **It says "breakdown" at the end of a song**, once the last kick has gone. That is 1.8 of the 3.4% on the open songs. It cannot know that the kick will not come back.
5. **Without the 5 s look-ahead it would be weaker.** The same rule replayed with no look-ahead gives 81.6 instead of 92.1, because it has to wait 4 s
   before it is sure. A wait of 2 s gives 87.3 without look-ahead. (These are replays of the recorded kicks, `replay.txt`; the graded candidate gives 93.1.)

## The mathematics

A kick is steady when at least 4 kicks, itself included, fall within 4 s of it. This removes stray hits inside a calm passage. With s the instant
the speakers play and L the look-ahead (5 s today):

    before = the last steady kick at or before s
    after  = the next steady kick already heard, or s + L when there is none
    breakdown = (after - before >= 4 s)  and  a steady kick was heard before  and  the music is not silent

The score of a song is the average of two shares: the time it says "on" during the breakdowns, and the time it says "off" outside them.
Only songs with a breakdown get a score: 6 open songs and 5 check songs.

The truth is a gap of 6 s or more between two stretches of kick in the drum track made by Demucs. Before this run, each one was compared with a second method,
the trained drum model ADTOF, which listens to the whole mix. 17 of the 19 breakdowns are confirmed. The first of Plastic People (79% free of kicks) and
the first of Nobody Rules the Streets (54%) are not. No time in the truth was changed.

## What was tried

Gaps of 2 to 6 s, and 1, 4 or 6 kicks to be steady, on the open songs only. Asking for 6 kicks scores a little more (93.0 to 93.6 in the replay)
but is on by mistake far more often in Piece of My Heart (17% against 10% at a gap of 4 s), so 4 was kept. One version was graded, then checked once.

## Reliability

- Eleven songs decide everything, and one of them moves the check mean by 9 points.
- Sucker for Pain is caught only 61% of the time (78.3).
- Tested on files, not with a microphone. Cost on the Raspberry Pi not measured.

Reproduce: `facts.py`, `replay.py`, `after_check.py` in this folder.
