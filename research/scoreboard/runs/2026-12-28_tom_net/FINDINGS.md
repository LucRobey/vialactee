# Findings of run `2026-12-28_tom_net`: `tom` (2026-12-28)

Stopped before its check: no candidate was built and the check songs were not read. There is no chart.

1. **It only works on Come Together**: F1 69 to 80 there. The nine other open songs together: 5 to 11 for all nine networks, 10 at best with the filters. The plan asked for 40.
2. **The false alarms are the problem.** The network installed for the snare gives 543 on those nine songs for 63 confirmed toms; the cleanest filter still leaves 82 and finds only 13% of the toms.
3. **Toms are rare**: 63 confirmed in nine songs. A signal that is mostly wrong is worse than an empty one.
4. The reference is ready for a next try (`research/truth/third_opinion.py`).

score = c.h + d on the memory of the network of music/SnareSignal.py (or a larger one); a tom when the score passes a threshold and is over r times the best of the kick, snare and hi-hat answers.

Next: toms come in fills, several in a row falling in pitch, before a new part. A detector of fills may serve the lights better than one of single toms.
