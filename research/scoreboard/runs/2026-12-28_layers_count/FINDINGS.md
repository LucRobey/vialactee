# Findings of run `2026-12-28_layers_count`: `layers`, `other_present` (2026-12-28)

## What I found
1. **`layers` is within one of the right number 96% of the time on the check songs, and exactly right 60%** of the time (nine songs, while two tools agree on all four families). Always saying the commonest number of each song gives 49.
2. **`other_present`: 80 on the eight check songs with checked truth.** Right 88% of the time while guitars or keyboards play, 73% while they do not. They play nearly all the time in most songs, so on its own it says little.
3. **The count of four yes/no signals does as well as a network** trained for the four at once, and costs nothing.
4. **The mistakes come from all four families**: on the check songs the drums are right 95% of the time, the bass 88, the instruments 85, the voice 84. Four small error rates add up.
5. **It changes 32 times a minute, the truth 23.** A light should slide between numbers. Holding a new number before saying it lowers the score.
6. **`cymbal` cannot be graded today.** Of ADTOF's 1,875 cymbals DrumSep's metal part confirms 138 as metal that rings, and of the ringing hits ADTOF names a quarter. The network of the snare finds about 57 of 100 on the four open songs with enough of them.

![layers](TRACKS_layers.png)
![other_present](TRACKS_other_present.png)

The official means (60.8 and 82.4) also count the songs graded on one tool.
Weakest: Flashback (33: a synth counted as one more player for 55 s), Pumped Up Kicks (45), Hotel California (50, no better than its commonest number).

## The mathematics

    m(t)          = mean of other_level over the last 1 s
    other_present = yes when m > 0.45, no when m < 0.37, unchanged in between
    layers        = drums_present + bass_present + vocal_present + other_present

The limits were chosen on the open songs among 60 settings; the score is flat around them (84 to 88).

## Reliability
- The truth of `layers` is now the count of the four lanes with the owner's corrections, checked only where both tools agree on the four. Before, it was a curve without the corrections, graded on one tool. The 1,440 other grades of the scoreboard did not move.
- The moments where two tools agree are the clearer ones: the score flatters.
- With live sound `other_present` is 0.5 s late, and `layers` follows. If all answers come 0.5 s later: 55 instead of 60.
- Nobody has checked the numbers by ear.
