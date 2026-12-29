# Findings of run `2026-12-29_family_ear`: `vocal_level`, `bass_present`, `layers`

1. **The level of the voice is followed better: 75.9 on the check songs, 70.0 before.** Up on six of the eight sung songs (Where Is My Mind 45 to 66, Nightcall 72 to 84), down on Sugar (83 to 77), level on Pumped Up Kicks.
2. **It does not hear fewer false voices.** With no voice it passes 0.3 for 5.5% of the time, 5.1% before: Flashback falls from 16 to 6%, Sugar rises from 20 to 25%. On the open songs Roadgame rises from 0 to 18%.
3. **`bass_present`: no real difference on the check songs, 87.8 against 87.3.** Bass is missed less (3.5% against 4.7%) and said as often where there is none (21%). Stayin' Alive stays wrong (82%). On the open songs 80.8 to 84.2, nearly all from Piece of My Heart (36 to 75).
4. **`layers`: no real difference, 61.1 against 60.8**; within one 96.7% against 95.7%.
5. **More songs help the voice, not the bass.** Alone the network is worse on bass than the rule on the level of the low notes (71 to 76 against 81, open songs): a low guitar is taken for a bass, a high bass is not heard. It is used as a small push only.
6. **Muting the level when `vocal_present` says no** cuts the false voices from 7.4 to 2.2% on the open songs and costs 9 points of following (86.4 to 77.7): left out.

![vocal_level](TRACKS_vocal_level.png)
![bass_present](TRACKS_bass_present.png)
![layers](TRACKS_layers.png)

## Mathematics
At the head of `candidate_as_graded.py`. Learned by: yes/no answers with the usual log loss, both answers weighing the same; level with 5 (error)^2; only where Demucs and Open-Unmix agree. In 35% of the pieces two songs are played over each other: ln(e^a + e^b) band by band, a family plays if it plays in either.

| Songs the network never heard | folder (49) | open (10) |
|---|---|---|
| voice level, 279 Jamendo pieces | 86.8 | 86.4 on the seven graded |
| voice level, 81 Jamendo pieces | 84.7 | 86.3 |
| bass: rule alone | 81.1 | 81.0 |
| bass: rule and network | 84.1 | 83.9 |

## Reliability
- Demucs is teacher and reference, limited by Open-Unmix. Nobody listened.
- Eight sung check songs: +5.9 is six up, one down. +0.5 and +0.3 are inside the noise.
- The bass limits were chosen on the folder and open songs together: their +3 flatters.
- With live sound the level is 0.25 s late (0.20 before).
- The live code gives the network's answers within 0.0006. Speed: no measurable change (0.91 ms a tick, 0.96 before, same machine at different moments).
