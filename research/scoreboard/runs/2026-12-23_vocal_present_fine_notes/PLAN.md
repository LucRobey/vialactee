# Plan of the run on `vocal_present`, finer notes

Target: `vocal_present` (M39), third run. The detector in production since this morning reports a voice 6.6% of the time when nobody sings on the check songs, and misses 33% of the singing.
The owner agreed to try finer notes next.

Before this plan, offline (`learn4.py`, `learn5.py`, `mix5.py`, `compare.txt`): networks compared on the same 150 songs, each song graded by a network that never heard it.
Given to the same small network, finer notes are worse than the 32 bands. Given to a network that looks for the same small patterns at every pitch, they are better, and the average with the 32-band network is better still.

## What will change
A second network reads 120 bands (108 of a quarter tone from 180 to 4070 Hz, then 12 wide ones up to 12 kHz), 20 times a second. x is their logarithm minus the level over 3 s, as in production.

    y1 = max over 3 bands of relu( K1 * x )        12 patterns of 3 steps x 7 bands, the same at every pitch
    y2 = max over 4 bands of relu( K2 * y1 )       16 patterns of 3 steps x 5 bands
    u  = tanh(W y2 + w), then the same memory of 48 values as in production, giving the score s_fine
    vocal_present = ( (s_fine + s_32) / 2 > 1.5 )  s_32 is the score of the network in production

Only past audio is used. The threshold was chosen on the 140 songs that are not open songs.

## What result is expected
In real time, on songs never heard: missed 20%, wrongly on 6 to 7%, against 25% and 8 to 9% for the 32 bands alone.

## How I will know it failed
Same bars as before, on the check songs: wrongly on above 10% on average or above 25% on any song, or missed above 30%.
And it must beat production: less singing missed, without more false voices (more than 1 point).
The check songs have now been read twice for this signal, this is the third time: only a clear change means something.

## What it could break
Nothing it computes is read by the analyzer. It costs more time per tick: a second spectrum projection and a larger network. To be measured.
