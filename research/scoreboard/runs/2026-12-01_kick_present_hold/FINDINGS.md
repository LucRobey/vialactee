# Findings of run `2026-12-01_kick_present_hold`: `kick_present` (2026-12-01)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

**Result: dropped.** Keeping production's kick stretches only once their kicks get dense lifts the score from 81 to
89 on the open tracks, with production's edges and almost all of its "right while on". On the ten check tracks it
gives 89.6 against production's 89.1: half a point, the same number as the previous run's rule. The plan said
"dropped under 2 points of gain on the check tracks".

## What I found

1. **This shape fixes what the previous run broke.** On the open tracks: right while the kick is there 94% (previous
   run 89%, production 98%), right while it is not 86% (previous 85%, production 63%), edges about 0 s (previous
   0.95 s early, production 0.32 s early). Score 89.2 graded, 89.9 in the replay on the nine tracks with checked truth.
2. **The false-kick stretches are short and never dense.** In Sucker for Pain's intro, production's rule makes 14
   short stretches between 1.7 s and 23.2 s (the longest 1.9 s), made by false kicks that come in pairs every 2.8 s.
   No 4 s window there ever holds 5 kicks, so none is kept. The real kick passage starts at 24.0 s and turns dense at
   28.0 s.
3. **The two-run lesson: the check tracks have almost nothing of this to win.** Two quite different rules (count
   kicks, or hold dense stretches) both score exactly 89.6 on the check tracks, against 89.1 for production, while
   they gain 6 and 8 points on the open tracks. Production's public check-track scores say where its errors are: one
   song (Pumped Up Kicks, 63) and otherwise 84 to 100. Neither rule moves that average. A guess, not checked (the
   track detail of a check is hidden on purpose): the passages of false kicks that both rules remove sit in the open
   tracks (Sucker for Pain, Genesis, Roadgame, Plastic People, Piece of My Heart), and the check tracks' errors are of
   another kind.
4. **Waiting for the dense moment costs some time at the start of a passage.** In Sucker for Pain the kick returns
   at 24.0 s and the candidate says so at 27.5 s (production at 24.0 s). It is right to wait in a passage of false
   kicks and wrong to wait in a real one; the 0.5 s lead is the best compromise found (0 to 0.5 s give the same score).
5. **The density that works is narrow on one side.** 1.1 to 1.4 kicks a second in the dense window keeps 89 to 90;
   at 1.5 a second (6 in 4 s) the score falls to 85, because real passages where our finder misses kicks never get
   dense.
6. **Live is better than "seeing the whole stretch".** With the whole stretch known, the same rule scores 86.3; live,
   89.5 (lead 1 s). Live, the stretch starts only near its first dense moment, which cuts the false start of a real
   passage (Piece of My Heart 72 to 83). Measured, explanation checked on that track only.

## The mathematics

Input: the kick times t_1 < t_2 < ... that production already finds (`music/BandKickSignals.py`), in seconds, when
the audio arrives. The speakers play the instant s = now - L, L = 5 s of look-ahead.

Production's "loose" rule at any instant x: a kick no more than 2 s before x (x included) and one no more than 2 s
after it.

    loose(x) = [ x - t_before(x) <= 2 ]  and  [ t_after(x) - x <= 2 ]

where t_before(x) is the latest kick at or before x and t_after(x) the first kick after x.

A dense moment u: at least N kicks in the W seconds before u and N in the W seconds after.

    B(u) = #{ t_i : u - W < t_i <= u }      A(u) = #{ t_i : u < t_i <= u + W }
    dense(u) = loose(u) and B(u) >= N and A(u) >= N

with W = 4 s and N = 5: at least 1.25 kicks a second on each side.

A stretch S is a run of instants where loose is true without a break. Its first dense moment:

    d(S) = the earliest u in S with dense(u)       (none if the stretch never gets dense)

The answer at speaker instant s, inside stretch S:

    kick_present(s) = loose(s)  and  d(S) <= s + lead          lead = 0.5 s

Why it can be computed live: to know dense(u) for u = s + lead, the analyzer needs the kicks up to
u + W = s + 4.5 s, and it has heard up to s + 5 s. In the code a "probe" walks at u = s + lead with three pointers in
the kick list (first kick after u - W, after u, after u + W) and writes, for each stretch it sees start, its start
time and its first dense moment, in a ring of the last 8 stretches. At s, the slot looks up the stretch that started
last before s.

The truth is the same as for the previous run: stretches where the kick band of the separated drum track keeps
coming back (`research/truth/measures.py`, `kick_regions`), M2 where the drum model's kick hits agree. The grade is
the balanced score (mean of "right while on" and "right while off").

## One moment, worked through

Sucker for Pain, kicks found by our finder (measured): ... 22.03 ... then 24.03, 25.10, 25.82, 26.90, 27.98, 28.68,
29.77, 30.15, 30.83, 31.55 s. Truth: kick present from 24.1 s.

- Production's loose stretch starts at 24.03 s and lasts to 44.05 s.
- At u = 27.98 s: B = kicks in (23.98, 27.98] = 24.03, 25.10, 25.82, 26.90, 27.98 = 5; A = kicks in (27.98, 31.98] =
  28.68, 29.77, 30.15, 30.83, 31.55 = 5. Both >= 5: the first dense moment, d = 27.98 s.
- So the candidate says "kick present" from s = d - lead = 27.48 s to 44.05 s. Production said it from 24.03 s.
- Before, at s = 11.0 s (truth: no kick), production's stretch 10.27 to 11.82 s holds kicks at 9.43, 9.80 | 12.27,
  12.63: no 4 s window there holds 5 kicks, the stretch never gets dense, the candidate says "no kick" (right),
  production "kick" (wrong).

## What was tried

Offline numbers: `tune_hold.py` in this folder (it reuses `tune_kick_present.py` of the previous run), replayed on
production's recorded kicks of the open tracks, nine graded on checked truth.

| Variant | Open tracks | Right while on / off | Edge | Kept? |
|---|---|---|---|---|
| Production (replay) | 80.6 | 98% / 63% | -0.32 s | baseline |
| Hold, whole stretch known (`sweep`, "ideal"), W 2.5 to 5 s, N 2 to 5 | best 86.3 (W 4, N 5) | 97% / 76% | -0.32 s | not live, and lower |
| Hold, live, lead = L - W (`sweep`) | best 89.5 (W 4, N 5) | 95% / 84% | -0.16 s | led to sweep2 |
| Hold, live, lead 0 to 2 s, density 1 to 1.75 a second (`sweep2`, 52 settings) | 89 to 90.1 for about 15 settings; 85 at 1.5 a second | 91-95% / 83-87% | -0.3 to +0.6 s | plateau |
| **Hold live, W 4, N 5, lead 0.5, graded** (`KickPresentHoldAudioAnalyzer`) | **89.2** (10 tracks; 89.9 on the nine checked) ; **check 89.6** vs production 89.1 | 94% / 86% (replay) | +0.02 s | dropped after the check |

Fitted constants: W, N and lead, on the open tracks. Flat in W (3 to 5 s) and lead (0 to 0.5 s), narrow in density
(falls past 1.4 kicks a second). Gate passed on both sets; cost on the PC equal to production (1.38 ms against 1.41 ms
for a whole listener step, within noise).

## What is still open

- Whether the check tracks simply lack false-kick passages: only the owner can decide whether to look, since the
  check detail is hidden on purpose. Two runs now agree on the same 89.6. A question is in `research/OWNER_QUESTIONS.md`.
- Production's worst check track (Pumped Up Kicks, 63, right only 27% of the time while the kick is out) is a
  different fault; nothing in these two runs addresses it.
- The real cause stays upstream: the kick finder reports about 0.6 false kicks a second in passages without drums
  (work list M10). A kick finder without them would fix `kick` and `kick_present` together.
- The 3.5 s late start of a real passage (finding 4) is the price of this rule.
