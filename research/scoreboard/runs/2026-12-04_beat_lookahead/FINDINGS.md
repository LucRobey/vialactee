# Findings of run `2026-12-04_beat_lookahead`: `beat` (2026-12-04)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

## What I found

1. **Planning the beats on the onsets, instead of letting a flywheel tick them, gives much better beats.** On the
   open songs the candidate finds 97% of the beats and 86% of what it reports is a real beat (production: 83% and
   72%): beat 76.4 -> 90.3. On the ten check songs nobody tuned on: 98% and 86% (production 91% and 81%), beat
   85.0 -> 90.7. Every one of the 20 songs is better or equal; the biggest gains are Plastic People +35, You Know I'm
   No Good +34, Piece of My Heart +25, Sweet Child O' Mine +16, Bohemian Rhapsody +16, Sugar +15.
2. **Production's beats are often near the right place but not on it, and a 17 ms shift costs a lot.** Moving all
   production's beats one tick (17 ms) later gives 78.4 on the open songs; one tick earlier gives 65.4. With a 50 ms
   tolerance, production's flywheel jitters around the beat: on You Know I'm No Good at 36.75 s it plays a beat
   120 ms late between two beats that are right (worked moment below). The planner puts each beat on the peak of the
   onsets, so its beats sit in place.
3. **The future after a beat matters little; the planning itself is the gain.** Committing each beat as soon as it is
   heard (no audio after it) gives 89.1 on the open songs; with 3 s after it, 90.3. Both are decided 5 s before the
   speakers play, so the lights always know the next beat ahead of time: the phase the modes read goes from 0 to 1
   exactly between two planned beats.
4. **Production's tempo can lock on a wrong tempo for minutes, and a plain regularity check frees it.** On Plastic
   People production follows 164 BPM (4/3 of the true 123) from 100 s to 200 s and from 300 s to 420 s; its search is
   then limited to tempos near the locked one. The candidate measures how regular the onsets of the last 10 s are at
   every tempo from 60 to 200 BPM; when another tempo, not an octave of production's, is 1.2 times more regular, the
   planner uses it. Offline, on the open songs: Plastic People 61 -> 94, Roadgame 95 -> 99, Genesis 88 -> 91, and no
   song loses more than a point.
5. **`bar_position` is the price, on the check songs only.** It counts the beats in fours, and now counts the
   planned ones: open songs 49.8 -> 57.7, but check songs 65.9 -> 62.0, almost all from Nobody Rules the Streets
   (85 -> 47) whose beats are equally good before and after (98 and 98). That fails the gate (no signal may lose
   more than 1 point), so the run cannot be proposed by the tool. Over the 20 songs `bar_position` still rises
   (57.9 -> 59.9). Why the count loses its place on that song is not known: it is a check song and was not looked
   into.
6. **What is left is the two slow songs heard at double speed** (Come Together 71, Sucker for Pain 66 on the open
   songs; Hotel California 71 and Where Is My Mind 65 on the check songs): every true beat is found but half of ours
   fall between them. Planning on half the tempo would fix them but would also halve the truly fast Piece of My Heart
   and Message In A Bottle, which no measure tried so far tells apart (work list M14).

Surprise: the gain did not need the 5 s of future at all (finding 3). The flywheel's weakness was its phase steering,
weighted toward audio 5 s after the beat being played; the planner reads the onsets at the beat itself.

## The mathematics

Everything is computed when the audio arrives, at 60 ticks a second; tick k is the audio heard at time k / 60 s.
The planned beats are played 5 s later, when the speakers reach them.

**1. The onset stream: how much the sound rises at this tick, compared with usual.** The rise of each of the 32 bands
is the analyzer's own `dE` (the band level now minus the level at the previous tick, negatives set to 0):

    x[k] = sum over b = 0..31 of dE_b[k]
    m[k] = m[k-1] + a (x[k] - m[k-1])               (running mean, not used further)
    v[k] = v[k-1] + a (x[k]^2 - v[k-1])            (running mean of the square)
    o[k] = x[k] / sqrt(v[k])                         a = 1 / (4 s x 60) = 1/240

- `x[k]` is the total rise; `o[k]` is that rise in units of its usual size over the last ~4 s, so loud and quiet
  passages weigh the same. An `o` of 3 means a rise three times the usual one: a clear hit.

**2. The beat period T (in ticks).** Production's tempo `bpm` (its tempo finder, unchanged) gives
`T_p = 3600 / bpm`. Every half second (30 ticks), once 5 s have been heard, the candidate measures how regular the
last 10 s of onsets are at each period:

    y = o over the last 600 ticks, minus its mean
    r(L) = sum_i y[i + L] y[i] / sum_i y[i]^2                  autocorrelation at lag L ticks (L whole)
    R(T) = mean over h = 1..4 of r(h T)                       (r between whole lags read by linear interpolation)

- `R(T)` is high when the onsets repeat every T ticks, and every 2T, 3T, 4T: a comb of four teeth.
- `T_best` is the period of highest `R` among the tempos 60, 61, ..., 200 BPM. If `R(T_best) > 1.2 R(T_p)` and
  `T_best` is not `T_p`, its double or its half (log2(T_best / T_p) within 0.06 of a whole number), the planner uses
  `T = T_best x 2^n`, the octave of `T_best` nearest to `T_p` (so the octave production chose is kept). Otherwise
  `T = T_p`. The decision holds until the next check. T is kept between 15 and 90 ticks (240 and 40 BPM).

**3. The planner: the best chain of beats (dynamic programming).** For every tick k, `C[k]` is the score of the best
chain of beats that ends with a beat at k:

    C[k] = o[k] + max over p of ( C[p] - ALPHA (log((k - p) / T))^2 )        p from k - 2T to k - T/2
    P[k] = the p that gives the max                                          ALPHA = 100

- A beat earns its onset `o[k]`; the jump from the previous beat p costs `ALPHA (log(gap / T))^2`. A gap equal to
  the period costs nothing; a gap 10% off costs 100 x 0.0095 = 0.95, about a third of a clear hit; a gap 30% off
  costs 6.9, more than two clear hits. So the chain follows the onsets but keeps the tempo.
- `P[k]` remembers the previous beat, so a chain can be read backwards.

**4. Committing the beats.** Every half second, at tick k: the best chain ends at the tick of highest `C` within the
last period; it is read backwards through `P`, and its beats heard at least 3 s ago (`LAG_S`, 180 ticks) and not yet
committed are added to the queue, each at least 0.4 T after the previous committed beat.

**5. Playing them.** A committed beat at arrival time t fires `is_beat` on the tick when
`now - (5 s - audio latency - light latency) >= t`: the same delay as production's flywheel, latency compensation
included. `beat_count` counts these beats; production's own count is kept apart for its tempo finder.

**6. The phase the modes read** (`beat_phase`): with `t_0` the beat played last and `t_1` the next one in the queue,

    phase = (speaker time - t_0) / (t_1 - t_0)            clipped to [0, 0.999]

so it reaches 1 exactly at the next beat. `bar_position` receives these beats, this phase and `60 / (t_1 - t_0)` as
the tempo.

**The truth it is compared with.** `beats.t`: the main beats where two beat trackers agree or the owner checked, outside
the no-beat stretches. A reported beat is a hit within 50 ms of a truth beat; F1 of "found" and "right". The truth
marks the tapped beat; the planner marks the steepest rise of the sound, which sits on average 14 ms before it
(production 18 ms before).

## One moment, worked through

You Know I'm No Good, around 36.7 s (open song, from `tune_beat.py moment`). Truth beats at 36.167, 36.747 and
37.306 s. Production plays 36.150, **36.867** and 37.317 s: its middle beat is 120 ms late, a miss and a false beat.
The planner plays 36.150, **36.733** and 37.317 s.

The onsets around the middle beat (tick 2204 = 36.733 s):

| tick | time | x (sum of band rises) | o |
|---|---|---|---|
| 2202 | 36.700 s | 13.8 | 0.01 |
| 2203 | 36.717 s | 1432 | 1.54 |
| 2204 | 36.733 s | 3406 | **3.57** |
| 2205 | 36.750 s | 1692 | 1.77 |
| 2206 | 36.767 s | 277 | 0.29 |

Period: production says 103.0 BPM, so T = 3600 / 103.0 = 34.94 ticks (the regularity check did not override it here).
The planner's choice of the previous beat for k = 2204, among p = k - 70 to k - 17:

| p | C[p] | gap k - p | cost 100 log(gap / 34.94)^2 | C[p] - cost |
|---|---|---|---|---|
| 2167 | 218.87 | 37 | 0.33 | 218.54 |
| 2168 | 221.83 | 36 | 0.09 | 221.74 |
| **2169** | 221.97 | 35 | 0.00 | **221.97** |
| 2170 | 220.37 | 34 | 0.07 | 220.30 |
| 2171 | 219.57 | 33 | 0.33 | 219.25 |

The best is p = 2169 (36.150 s, the previous beat), so `C[2204] = 3.57 + 221.97 = 225.54`. At 36.867 s, where
production placed its beat, the onsets are 0.2 or less: no chain through that tick can compete. The planned beat is
13 ms from the truth (a hit); production's is 120 ms away (a miss, and a false beat).

## What was tried

All on the ten open songs. "Replay" = offline replay of the rule on a capture of the analyzer
(`tune_beat.py`), which matches the live candidate beat for beat (checked with `tune_beat.py live`: 99% of beats on
the same tick, the rest 1 to 5 ticks off); "grade" = `cycle grade`.

| Variant | Score (open) | Source | Kept? |
|---|---|---|---|
| production | 76.4 | replay = scoreboard | baseline |
| production's beats shifted -2 / -1 / +1 / +2 ticks | 38.1 / 65.4 / 78.4 / 76.9 | replay | no: shows how much 17 ms matter |
| production's beats moved to the highest onset within 2 / 3 / 5 ticks | 78.9 / 79.5 / 79.4 | replay | no: the planner does better |
| planner on production's onset stream (`odf_buffer`) | 84.0 | replay | no |
| planner on the kick stream / the 6 lowest bands | 82.1 / 84.0 | replay | no |
| planner on log-compressed band rises | 84.2 | replay | no |
| **planner on the summed band rises**, production's tempo | 85.1 | replay | yes |
| ALPHA = 25 / 50 / 100 / 200 / 400 | 85.0 / 84.8 / 85.1 / 85.0 / 84.8 | replay | 100: flat |
| audio after the beat 0 / 1 / 2 / 3 / 4.5 s | 85.1 / 84.9 / 85.8 / 86.1 / 86.1 | replay | 3 s |
| commit every 10 ticks; previous beat sought in 0.67-1.5 T | 85.0; 85.2 | replay | no change |
| + regularity check, window 6 / 8 / 10 / 14 s, ratio 1.2 | 89.5 / 90.2 / 90.3 / 90.2 | replay | 10 s |
| ratio 1.0 / 1.1 / 1.2 / 1.5 / 2.0 (10 s) | 90.5 / 90.4 / 90.3 / 88.3 / 87.1 | replay | 1.2 (the more cautious of the flat top) |
| final rule with no audio after the beat (lag 0) | 89.1 | replay | no |
| grade 1: final rule | 79.3 | grade | bug: production's flywheel still counted beats, so the recording held both sets |
| grade 2: production's count removed from `beat_count` | 90.3, gate failed (bpm -1.2) | grade | bug: production's tempo finder reads `beat_count` to know it is locked |
| **grade 3: production keeps its own count** | **90.3, gate passed** (bar_position 49.8 -> 57.7) | grade | yes |
| check | **90.7** (production 85.0); gate failed: bar_position 65.9 -> 62.0 | check | run frozen |

Constants fitted on the open songs: the onset stream (5 tried), ALPHA (flat from 25 to 400), the audio after the beat
(flat from 2 to 4.5 s), the regularity window (flat from 8 to 14 s) and ratio (flat from 1.0 to 1.2). The comb's 4
teeth, the 0.5 to 2 T search, the 4 s spread and the 0.06 octave tolerance were not tuned.

Cost on this PC: the whole listener step 0.897 ms -> 1.033 ms (+15%), most of it the regularity check (240 short
dot products every half second). Not measured on the Raspberry Pi.

## What is still open

- **The `bar_position` loss on the check songs** (Nobody Rules the Streets 85 -> 47 with beats as good as before).
  Two ways forward, both a new run: give `bar_position` production's beats as before (it then cannot lose, nor gain
  the +7.9 of the open songs), or find on the open songs why its count slips on the planned beats (it lost more
  than 5 points on Come Together and Piece of My Heart there too, while gaining on the others).
- **The doubled slow songs** (finding 6). Next idea, with the planner it becomes testable: run two planners, at T and
  2T, and keep the slow one when its chain's onsets are nearly as strong; what tells a doubled slow song from a fast
  one is still the open question of work list M14.
- **`bpm` could follow the planner's tempo** when the regularity check overrides production (Plastic People's tempo
  is 45 today). Not done here: it would change `bpm`, which this run did not target.
- **Beats in silence and in no-beat stretches** keep coming at the last period, as production's do; the grading does
  not count them, the lights would show them. Not measured.
- Not verified: the Raspberry Pi cost, and what it looks like on the lights.
