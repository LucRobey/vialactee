# Findings of run `2026-12-01_kick_present_hold_new_kicks`: `kick_present` (2026-12-01)

For the owner, who wants to follow the reasoning and the mathematics. Written for every run, proposed or dropped.
Explain every symbol. Only numbers that were measured; mark a made-up example as made up, and an explanation that
was not tested as a guess.

**Result: dropped.** On today's kicks (decay test promoted) the hold rule scores 94.3 on the open tracks against
91.9 for production, but 89.9 against 91.6 on the check tracks: worse. Production's own `kick_present` is now the best
rule we have. Work on `kick_present` stops here.

## What I found

1. **The decay test did most of the work `kick_present` needed.** Since the promotion and the corrected truth of
   Message In A Bottle, production's `kick_present` scores 91.9 on the open tracks and 91.6 on the check tracks
   (this morning: 80.7 and 89.1). Of that, Message In A Bottle alone went from 64 to 99.9 on the corrected truth; the
   rest comes from the bass notes no longer counted as kicks.
2. **What is left to remove is small and mixed.** The hold rule still gains on Sucker for Pain (81 to 96), Sweet Child
   O' Mine (82 to 87), Come Together (88 to 94) and You Know I'm No Good (93 to 98), but now loses on Piece of My
   Heart (87 to 82), Roadgame (98 to 96) and Genesis (93 to 92): with fewer false kicks, the rule's demand of 4 kicks
   in 4 s also refuses real passages where the finder misses kicks.
3. **On the check tracks it loses 1.7 points.** The losses of finding 2 are, it seems, the kind the check tracks have
   (a guess: the check detail is hidden on purpose).
4. **The counting rule of the morning (3 in 3 s) is now worse than production on the open tracks too** (90.1 against
   92.4 in the replay), for the same reason.

## The mathematics

Same rule as run `2026-12-01_kick_present_hold` (see its `FINDINGS.md`), with other constants:

    loose(x)  = [ x - t_before(x) <= 2 s ] and [ t_after(x) - x <= 2 s ]          production's rule
    B(u) = #{ t_i : u - W < t_i <= u }      A(u) = #{ t_i : u < t_i <= u + W }
    dense(u)  = loose(u) and B(u) >= N and A(u) >= N                              W = 4 s, N = 4
    kick_present(s) = loose(s) and d(S) <= s + lead                               lead = 1 s

t_i are the kick times of production (now with the decay test), s the instant the speakers play, S the loose stretch
that holds s, d(S) its first dense moment. With lead = 1 s and W = 4 s the probe needs the kicks up to s + 5 s, the
whole look-ahead.

## One moment, worked through

Sucker for Pain, the only song where the rule still helps much (81 to 96): in the intro (truth: no kick, 0 to 24.1 s)
the finder still reports the pairs of soft thumps 2.8 s apart that it reported this morning, minus some; production
makes short stretches from them, and a 4 s window there never holds 4 kicks, so the rule refuses them. In a live
passage where the finder misses kicks (Piece of My Heart, it finds about half of them), the same demand refuses real
stretches: right while the kick is there falls there, hence 87 to 82.

## What was tried

Offline: `tune_hold.py` and `tune_kick_present.py` of the two earlier runs, replayed on the production recordings made
after the promotion, graded on the corrected truth.

| Variant | Open tracks | Check tracks | Kept? |
|---|---|---|---|
| Production (with the decay test), replay | 92.4 (graded: 91.9 on 10 tracks) | 91.6 | best |
| 3 kicks in 3 s on each side (replay) | 90.1 | - | worse already on the open tracks |
| Hold rule, ideal (whole stretch known), 3 to 5 kicks in 3 to 5 s (replay) | 94.4 to 94.5 | - | not live |
| Hold rule live, 52 settings (`sweep2`) | 93.6 to 94.4 for the best ten | - | |
| **Hold live, W 4, N 4, lead 1, graded** (`KickPresentHold2AudioAnalyzer`) | **94.3** | **89.9** | dropped |

## What is still open

- `kick_present` now depends on the kick finder: better kicks, better stretches. The remaining errors are songs where
  the finder misses many real kicks (Piece of My Heart) or still hears soft thumps in a kick-free intro (Sucker for
  Pain). Both are kick finder questions (a new line), not `kick_present` rules.
- The two morning runs were graded on the old truth of Message In A Bottle; their numbers are not comparable with
  today's.
