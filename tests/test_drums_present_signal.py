"""
music/DrumsPresentSignal.py: the `drums_present` slot (contract section 6). It waits for the speakers, on while kicks keep coming,
off in a gap, on one stray kick, without drum level and in "no beat"; works without look-ahead; reset forgets; no allocation (AXIOM-02).
"""
import tracemalloc
import types

from music.DrumsPresentSignal import DrumsPresentSignal

FPS = 60


class Kicks:
    def __init__(self, times):
        self.times, self.kick_count = times, 0

    def kick_time(self, i):
        return self.times[i]


def _run(times, seconds, lookahead=5.0, level=0.5, no_beat=False, d=None):
    """Kick times as the speakers play them; the analyzer hears them `lookahead` earlier. Answers once per tick of speaker time."""
    d = d or DrumsPresentSignal(lookahead)
    kicks, seen = Kicks(times), []
    record = types.SimpleNamespace(loudness=None, no_beat=no_beat, drums_present=None)
    for k in range(int((seconds + lookahead) * FPS)):
        now = k / FPS
        kicks.kick_count = sum(t <= now for t in times)
        if now >= lookahead:
            record.loudness = 0.5
        d.update(now, 1 / FPS, kicks, level, record)
        seen.append(record.drums_present)
    return seen[: int(lookahead * FPS)], seen[int(lookahead * FPS):], d


BEATS = [2.0 + 0.5 * i for i in range(9)] + [12.0 + 0.5 * i for i in range(9)]     # kicks from 2 to 6 s and from 12 to 16 s


def test_waits_for_the_speakers_then_follows_the_kick():
    before, seen, _ = _run(BEATS, 20)
    assert set(before) == {None} and all(isinstance(v, bool) for v in seen)
    assert all(seen[int(2.2 * FPS): int(5.9 * FPS)]) and all(seen[int(12.2 * FPS): int(15.9 * FPS)])
    assert not any(seen[: int(1.9 * FPS)]) and not any(seen[int(6.1 * FPS): int(11.9 * FPS)])


def test_without_look_ahead_it_turns_off_two_seconds_after_the_last_kick():
    _, seen, _ = _run(BEATS, 11, lookahead=0.0)
    assert all(seen[int(2.6 * FPS): int(7.9 * FPS)]) and not any(seen[int(8.1 * FPS):])


def test_a_stray_kick_no_level_and_no_beat_all_mean_no_drums():
    assert True not in _run([5.0], 10)[1]
    assert True not in _run(BEATS, 20, level=0.1)[1]
    assert True not in _run(BEATS, 20, no_beat=True)[1]


def test_reset_forgets_everything():
    _, first, d = _run(BEATS, 20)
    d.reset()
    assert _run(BEATS, 20, d=d)[1] == first


def test_a_tick_keeps_no_memory():
    _, _, d = _run(BEATS, 20)
    kicks, record = Kicks(BEATS), types.SimpleNamespace(loudness=0.5, no_beat=False, drums_present=None)
    kicks.kick_count = len(BEATS)
    tracemalloc.start()
    a = tracemalloc.take_snapshot()
    for k in range(25 * FPS, 40 * FPS):
        d.update(k / FPS, 1 / FPS, kicks, 0.5, record)
    b = tracemalloc.take_snapshot()
    tracemalloc.stop()
    assert sum(s.size_diff for s in b.compare_to(a, "lineno") if "DrumsPresentSignal.py" in s.traceback[0].filename and s.size_diff > 0) < 1024
