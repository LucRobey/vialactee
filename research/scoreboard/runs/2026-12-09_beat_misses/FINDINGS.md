# Findings of run `2026-12-09_beat_misses`: `beat` (2026-12-09)

## What I found

1. **Half of the missed beats are a cost already accepted.** Production misses 330 of the 4 802 checked beats of the
   open songs (7%); 154 of them are Piece of My Heart, where M20 plays every other beat.
2. **The largest fixable cause was Come Together on the "and"** (38 misses, and as many false beats): the halving is
   right, the half played is wrong for up to 18 s.
3. **The first explanation given to the owner was wrong.** It said the even/odd count slips. Recording the planner
   (`record.py`) shows the count holds; it is the *preference* that flips, because on hats and snares the two halves are
   nearly tied (mean 1.92 on the true beats, 1.80 on the "and"). The fix first proposed (react in 4 beats) replays
   *worse*: 93.0 against 93.65.
4. **Kick and hats together decide it.** Come Together's true beats have more kick (3.10 against 2.79); Sucker for Pain's
   have far more hats (2.51 against 1.45) and slightly less kick (2.86 against 3.04). The sum is right on both.
5. **Graded: open songs 93.6 -> 94.5, all from Come Together (83.4 -> 92.4). Check songs: 94.9 -> 94.9, a tie**
   (Bohemian Rhapsody +1.9, Hotel California +0.4, Where Is My Mind -1.7). The gain is proven on one song only.

## The mathematics

While a song is judged doubled (M20), every other planned beat is played. For each planned beat i, at tick b_i,
dE_b(k) being the rise of band b at tick k (60 ticks a second):

```
hats_i = max over |k - b_i| <= 3 ticks of  sum_{b=20..31} dE_b(k)
kick_i = max over |k - b_i| <= 3 ticks of  sum_{b=0..3}   dE_b(k)

production:  f_i = log10(hats_i + 0.001)
now:         f_i = log10(hats_i + 0.001) + log10(kick_i + 0.001)      (= log of hats x kick)
```

Each half j = i mod 2 keeps a running mean over about 16 of its own beats, and the larger one is played:

```
M_j = M_j + (f_i - M_j) / 16
play beat i  if  (i mod 2) = argmax(M_0, M_1)
```

A product, because a half strong in both should beat a half strong in one; the logs stop one loud hit from deciding.
No constant was fitted: equal weights, M20's 16 beats. The grade is production's: a checked truth beat within 50 ms.

## One moment, worked through

Come Together, half 0 carries the true beats (`moment.txt`):

```
            hats alone                       hats + kick
42.42 s     M 1.59 / 1.57 -> half 0 (true)   M 4.61 / 4.14 -> half 0 (true)
42.77 s     a loud hat on the "and" (2.52):
            M 1.59 / 1.63 -> half 1 (WRONG)  M 4.61 / 4.20 -> half 0 (true)
43.13 s     M 1.51 / 1.63 -> half 1 (WRONG)  M 4.52 / 4.20 -> half 0 (true)
```

Production's lead was 0.02, so one hat reversed it; now it is 0.41.

## What was tried

Offline replays on the open songs (`tune.py` -> `tune.txt`, `tune_weight.txt`); the replay of production's rule gives
exactly production's beats. Then one grade and one check.

| Variant | F1 open | Come Together | Verdict |
|---|---|---|---|
| production (hats, 16 beats) | 93.65 | 84.3 | |
| hats, 4 / 8 / 32 / 64 beats | 93.0 / 93.3 / 93.6 / 93.6 | 79 to 84 | no better |
| hats, switch only past a margin 0.05 to 0.3 (16 beats) | 93.0 to 93.65 | 78 to 84 | erratic |
| never switch | 94.59 | 93.7 | luck: 75.4 when started on the wrong half |
| kick alone | 85.2 | 93.7 | loses Sucker for Pain (4) |
| **hats + w kick, w = 0.75 to 1.5** | 94.5 to 94.6 | 92.7 to 93.6 | **kept, w = 1**; unchanged by a wrong start |
| hats + 3 kick | 92.2 | 93.7 | loses Sucker for Pain (73) |

Replay of the kept rule: beats found 92.7 -> 93.7%, beats right 95.1 -> 95.9%.

## What is still open

- Only two open songs (Come Together, Sucker for Pain) can tell a right half from a wrong one. The weights 0.75 to 1.5
  being flat rests on those two.
- Where Is My Mind loses 1.7 (check song, not looked into: it must not be tuned on).
- Next misses: Genesis 107-117 s (our beats ~96 ms off, weak hits; oracle +1.0); Plastic People after its breaks.
