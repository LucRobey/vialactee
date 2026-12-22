# Findings of run `2026-12-22_voice_timbre`: `vocal_level`, `other_level` (2026-12-22)

For the owner, who wants to follow the reasoning and the mathematics.

## What I found

1. **Sliding pitch alone is a weak sign of a voice.** Take one voice moment and one instrument moment of the same song: the pitch slides more in the voice 74% of the time
   (50% is a coin, 100% is always). On Come Together and Another One Bites The Dust it is close to a coin (59). Bent guitar strings slide too, and singers hold notes.
2. **The changing shape of the sound says more: 80%. Pitch, peakiness and shape together: 88%,** on songs the formula had not seen.
3. **`other_level` gets better: 67.8 to 71.2 on the check songs.** On the eight check songs with singing it goes from 64.0 to 69.8, better on all eight. On the two
   with almost none it loses: Flashback 80.0 to 69.3, Palladium 86.0 to 84.4.
4. **`vocal_level` is only half good: 57.9 on the check songs,** against 47.6 for the plain level of the middle bands. The replay with each song left out promised 67: the
   weights learned from ten songs do not carry over well.
5. **It hears a voice where there is none.** With no voice it still reads 0.62 on Flashback, 0.59 on Palladium and 0.74 on Sugar (0.85 there with a voice). Moving synths look like singing.

## The mathematics

B_b is the front end's value of band b (32 bands).

    c_k  = sqrt(2/32) * sum over b of ln(B_b + 1) * cos(pi k (2b - 1) / 64),  k = 1..12     the shape of the spectrum, without its loudness
    s_k  = average of c_k over 0.1 s                                                         the shape
    m_k  = standard deviation of c_k over 0.5 s                                              how much the shape moves
    gap  = -32.85 + sum of a_k s_k + sum of d_k m_k                                          dB of the voice above the instruments
    L    = 10 log10(1 + sum over bands of the smallest power of the last ticks)              as in the first `other_level` run

    voice  = L(bands 3-16, 4 ticks) - 10 log10(1 + 10^(-gap/10))        vocal_level = clip((voice  - 25)/37, 0, 1)
    others = L(bands 3-12, 9 ticks) - 10 log10(1 + 10^(+gap/20))        other_level = clip((others - 30)/35, 0, 1)

The last two lines share one level between two families: when gap is +10 dB the voice keeps nearly all of it. The division by 20 makes the share softer for the
instruments, so a wrong guess costs them less. The 24 weights a_k and d_k are a least-squares fit to the gap between the two separated tracks (Demucs), on the ten open songs, where both
tools agree (`fit.py`). Ten of the twelve "moving" weights are positive: what moves is a voice. The typical error of the guessed gap is 10 dB, for a spread of 15.

The truths are the levels of the voice track and of the other track, as in the first run.

## One moment, worked through

Come Together. 106.65 s, sung: shape +0.5, movement +37.5, gap = 0.5 + 37.5 - 32.85 = +5.2 dB (truth +36.5): `vocal_level` 0.70, `other_level` 0.31.
12.00 s, guitar: shape -10.3, movement +21.9, gap = -21.2 dB (truth -39.2): `vocal_level` 0.12, `other_level` 0.55. The side is right, the size is too small.

## What was tried (offline replays on the open songs, each song predicted from the nine others)

| Variant | voice | others | Kept? |
|---|---|---|---|
| No voice detection | 49.2 | 64.4 | - |
| Pitch movement and peakiness | 61.2 | 69.2 | no: weaker for the voice |
| Shape | 66.1 | 67.6 | yes: nothing new to compute in the front end |
| Pitch and shape | 66.3 | 69.5 | not yet: 2 points for the others, but every peak must be followed at every tick |
| Shape without its movement | 52.0 | 65.6 | no: the movement is what counts |
| 32 plain bands instead of 12 shape values | 52.7 | 66.2 | no: learns the songs by heart |
| Voice level from bands 3-16 | 67.3 | | yes |
| Waiting 0.07 to 0.2 s for the decision | 65.9 to 67.4 | 66.9 to 67.3 | no |

One grade: 69.0 and 68.0 (`OPEN.md`; the weights were fitted on these songs). The check: 57.9 and 71.2 (`CHECK.md`). Other numbers: `separate.py`, `levels*.py`, `facts.py`, `moment.py`.

## What is still open

- More songs to learn from: ten songs, seven of them with singing, is very little for 24 weights. This is my first suspect for finding 4, not tested.
- Adding the pitch: it raised the voice-or-instrument test from 80% to 88%, and may help on moving synths. Not tested on them.
- Without look-ahead: about 0.06 s late for the voice, 0.12 s for the others.
- Cost: 43 microseconds a tick on the PC (all of it, both signals). Raspberry Pi and microphone not tried.
