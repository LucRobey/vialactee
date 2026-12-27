# Findings of run `2026-12-28_chord_regraded`: `chord` (2026-12-28)

## What I found
1. **The chord can be followed live: right 87.9% of the time on the ten check songs.** The simple matching of the notes gives 66.7% there under the same conditions, and always saying the commonest chord of the song 37%.
2. **Without the look-ahead: 76.8%.** The network answers 0.3 s after the change, and every change costs that delay. Late, not wrong.
3. **Learning a chord once for the 12 keys works.** The same small network looks at the notes from each root up: 8,675 numbers in all. A bigger one adds less than a point.
4. **Most mistakes keep the right root** and swap major for minor (A#:min heard as A#). For a colour that follows the root, that would not show.
5. **It is steady**: 33 changes a minute on the check songs, 32 for BTC. That is a change every 2 s on average, so a light should slide from colour to colour, not jump.
6. **The scoreboard had never graded a chord, and did it wrong**: it read only the first instant of each song. Fixed, and held by `research/tests/test_chord_grading.py`.

![Song by song](TRACKS_chord.png)

Weakest: Palladium (67: G# heard as G for 28 s; perhaps a recording between two tunings, not checked) and Another One Bites The Dust (48, graded on BTC alone, because the two tools agree on only 16% of it: mostly one bass line, hardly a chord).

## The mathematics

    x_i   = ln(1 + energy of semitone i) - level        80 semitones from E1 (41 Hz) to B7, 20 times a second; level: 3 s average
    v_r   = tanh(A x[r : r+69] + a)                     for each root r of the 12, the notes from r up
    h_r   = GRU(v_r, h_r)                               32 values of memory a root
    (major_r, minor_r, none_r) = C h_r + c
    scores = 12 major, 12 minor, mean of the none_r;    the chord said changes when another score leads by 0.5

A, a, the GRU, C and c are the same for the 12 roots. Learned by cross-entropy on what BTC says on 150 songs: 49 of the folder, 91 Jamendo, ten open songs.

## What "right" means
24 chords and "none"; a richer chord counts as its major or minor one (G#:7 is G#). Counted where BTC, a trained network, and `chords_by_notes.py`, which learned nothing, say the same: 66% of the time on the check songs.

## Reliability
- **The score flatters**: the moments where two tools agree are the clear ones. Against BTC alone it is right 78.9% of the time on the check songs (82.8% for the root).
- The network learned from BTC, which is also one of the two judges. The second tool removes part of that, not all.
- The 87.0 on the open songs flatters too: the final network learned from them. A network that never heard them gives 80.0 in real time.
- Nobody has checked the chords by ear.
- The candidate and its weights did not change between the two runs; the check songs were played again only because the grading was broken.
- Cost: +6% of the listener's time on this PC, with a second spectrum that a promotion would remove.
