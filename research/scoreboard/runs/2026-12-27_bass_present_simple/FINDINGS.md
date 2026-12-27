# Findings of run `2026-12-27_bass_present_simple`: `bass_present` (2026-12-27)

## What I found
1. **The level of the bass line is enough to say whether a bass plays: 80.8 on the open songs, 87.3 on the check songs.** On the check songs it misses 4.7% of the bass and says "bass" 21% of the time when there is none.
2. **A small network did not do better** (run `2026-12-27_bass_present_level`): 86.2 against 86.5 for this rule with one threshold.
3. **The mistake is always the same: another instrument plays low.** Worst: Piece of My Heart (graded on only 34 s), Stayin' Alive (says bass 78% of the time when there is none), Sweet Child O' Mine and Genesis (about 55%).
4. **Part of this is a matter of definition.** The truth calls "no bass" any rest longer than 0.6 s. If a bass line that rests up to 2 s still counts as playing, the check songs give 90.5, with 11% wrongly on.
5. **Two thresholds instead of one** halve the switches of the rule at no cost on the songs used for tuning (`../2026-12-27_bass_present_level/simple.txt`).

![Song by song](TRACKS_bass_present.png)

## The mathematics

    m = mean of bass_level over the last 0.5 s
    bass_present = yes when m > 0.54, no when m < 0.42, unchanged in between

0.54 is -30.7 dB of held power between 54 and 162 Hz, 0.42 is -36.1 dB (`bass_level` = (dB + 55) / 45). The score of a song is the mean of (yes while the bass plays) and (no while it does not), counted where Demucs and Open-Unmix agree.

## Real time
Without the look-ahead the answer comes about 0.3 s late. The check songs then give 84.2 (6.0% missed, 25.5% wrongly on).

## Reliability
- **The check songs were read a second time for this signal.** The run before had read the one-threshold rule on them. The thresholds were chosen on the other 59 songs.
- The truth rests on two separation tools that agree; nobody has checked it by ear.
- Piece of My Heart: the tools agree 14% of the time. Its score means nothing.
- The limit is a level on a fixed scale: a quiet recording or a low input volume would read as "no bass". Not measured.
- It switches more often than the truth: 558 times against 435 on the check songs.

Reproduce: `facts.py open`, `facts.py check`; the thresholds: `simple.py` of the run before.
