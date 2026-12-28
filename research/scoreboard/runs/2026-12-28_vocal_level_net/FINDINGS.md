# Findings of run `2026-12-28_vocal_level_net`: `vocal_level` (2026-12-28)

## What I found
1. **The level of the voice can be followed, for almost nothing.** 70.0 on the eight check songs with singing (correlation with the voice Demucs separates, where Open-Unmix agrees). The earlier lab version gives 61.2 on the same songs, `vocal_present` multiplied by the loudness 51.
2. **It stays low when nobody sings**: 0.05 on average on the check songs, against 0.59 while someone does. It passes 0.3 during 5% of the time without a voice. The two worst are Sugar (20%) and Flashback (16%, almost no singing: something else passes for a voice).
3. **The patterns of `vocal_present` are enough.** The new part is one more memory reading what the analyser already computes: +1% of its time.
4. **The open songs promised more (86.4) than the check songs gave.** The network learned from the open songs; with each one left out it was 83 on the same seven, and the patterns had still heard them. 70 is the number to believe.
5. **Weakest: Where Is My Mind (45)**, where `vocal_present` also misses 64% of the singing. The earlier version did better there (73) and on Pumped Up Kicks (74 against 70).

![Song by song](TRACKS_vocal_level.png)

## The grading rule changed in this run, and it matters
A song with less than 20 s of singing is no longer graded on this signal: its truth curve is only what leaks from the other instruments. The rule was written before the candidate was graded, and leaves out Roadgame, Genesis, Plastic People, Flashback and Palladium. **Without it the check score is 54.2, under the 57.9 of the earlier version**, because staying at 0 on Palladium scores -1 and following its leaks scores 59. On these songs what counts is what the slot reads: 0.01 on Palladium, 0.14 on Flashback.

## The mathematics

    p     = 160 answers: 16 small patterns at 10 heights of the sound (music/VocalPresentSignal.py)
    l     = ln(mean of the 120 fine bands),  L = its 3 s average
    x     = ( (p, l - L, l) - mean ) / scale
    h     = GRU(tanh(A x + a), h)                 48 values, 20 times a second
    level = clip(v . h + v0, 0, 1)                learned to be (voice in dB + 55) / 45, least squares

Between two steps the level slides in a straight line. Learned from 49 songs of the folder and the ten open ones, where the two tools agree; from the open songs without their voice and the unsung parts of 93 Jamendo songs, as 0.

| Tried on the open songs, each left out in turn | eight sung songs |
|---|---|
| all the bands straight into the memory (48, 96 values) | 66 to 70 |
| its own patterns, learned from nothing | 78.3 |
| **the patterns of `vocal_present`** | **82.1** (they had heard these songs) |
| twice the learning | 82.0 |

## Reliability
- Demucs is the reference and the teacher; Open-Unmix limits its mistakes. Nobody listened.
- With live sound it is 0.2 s late (median of the best delay).
- A correlation says the shape is right, not the size: while someone sings loudly it reads 0.39 (Where Is My Mind) to 0.72 (Sugar).
