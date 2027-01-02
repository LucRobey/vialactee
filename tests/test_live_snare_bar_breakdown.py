"""
tests/test_live_snare_bar_breakdown.py
Live sound (no look-ahead), with the age of the sound and the delay of the lamps set: music/LiveSnare.py lights the snare on time,
music/BarPositionSignal.py measures a beat where its drum is, music/LiveBreakdown.py hears the kick leave and return. With the
look-ahead the classes are the ones of before.
"""
import tracemalloc
from types import SimpleNamespace

import numpy as np

from music.api import Listener
from music.BarPositionSignal import BarPositionSignal
from music.BreakdownSignal import BreakdownSignal
from music.LiveBreakdown import LiveBreakdown, make_breakdown
from music.LiveSnare import LiveSnare, make_snare
from music.SnareSignal import SnareSignal
from tools.choreography_probe import HOP, OfflineClock, step_listener
from tools.listener_config import build_listener_infos

FPS = 60
AGE_S, LAMPS_S = 2048 / 44100, 0.08        # the window ends now, so its middle is this old


def test_the_look_ahead_keeps_the_classes_of_before():
    assert type(make_snare(32, 5.0)) is SnareSignal and type(make_snare(32, 0.0)) is LiveSnare
    assert type(make_breakdown(5.0)) is BreakdownSignal and type(make_breakdown(0.0)) is LiveBreakdown


# ---- the snare, with a network that hears scripted hits ----

def snares(hits, seconds, period=0.5):
    """The instants of the music at which the lamps show a snare. Each hit is known 5 ticks after the analyzer heard it."""
    live, lit, lead = LiveSnare(32, 0.0), [], AGE_S + LAMPS_S
    planner = SimpleNamespace(_lead=lead, bpm=60.0 / period, _last_fired=None, next_in=0.1)
    a = SimpleNamespace(_beats=planner, is_beat=False, signals=SimpleNamespace(snare=None),
                        ingestion=SimpleNamespace(dynamic_audio_latency=AGE_S, multiband_fft_values=np.zeros(32)))
    live._step = lambda bands: None
    todo = sorted(hits)
    for k in range(int(seconds * FPS)):
        now = k / FPS                                          # the analyzer's clock: the sound heard is AGE_S old
        while todo and todo[0] + AGE_S + 5 / FPS <= now:
            live._q_t[live._w % 128], live._q_s[live._w % 128] = todo.pop(0) + AGE_S, 0.8
            live._w += 1
        n = int((now + LAMPS_S) / period + 1e-9)               # planner clock: the music's
        a.is_beat = planner._last_fired is None or n * period > planner._last_fired + 1e-9
        if a.is_beat:
            planner._last_fired = n * period
        live.update_from(a, now, 1 / FPS)
        if a.signals.snare:
            lit.append(now + LAMPS_S)
    return np.array(lit), live, a


def test_a_live_snare_is_lit_with_the_drum():
    real = np.arange(2.5, 20.0, 1.0)
    lit, _, _ = snares(real, 20.0)
    late = [lit[np.argmin(np.abs(lit - t))] - t for t in real[real > 7.0]]
    assert np.all(np.abs(late) < 0.05)
    assert np.all([np.min(np.abs(real - t)) < 0.05 for t in lit]), "nothing lit between the drums"


def test_the_snares_stop_soon_after_the_drummer():
    lit, _, _ = snares(np.arange(2.5, 12.0, 1.0), 20.0)
    assert lit.max() < 11.5 + 2.5


def test_the_live_snare_keeps_no_memory():
    _, live, a = snares(np.arange(2.5, 12.0, 1.0), 12.0)
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    for k in range(600):
        live.update_from(a, 12.0 + k / FPS, 1 / FPS)
    grown = tracemalloc.get_traced_memory()[0] - before
    tracemalloc.stop()
    assert grown < 5_000


# ---- the bar ----

def test_a_beat_sent_early_is_measured_where_its_drum_is():
    """Kick on beats 1 and 3, snare on 2 and 4, a new chord on every beat 1; each beat is sent 9 ticks before its sound is heard."""
    chords = np.random.default_rng(7).uniform(0.05, 1.0, size=(4, 32))

    def right(early_s):
        bar, sig, seen = BarPositionSignal(0.0), SimpleNamespace(bar_position=None), []
        for k in range(40 * FPS):
            beat, on = divmod(k, 30)
            rises = np.zeros(32)
            if on == 0:
                rises[0:4] = 50.0 if beat % 2 == 0 else 0.0
                rises[8:] = 15.0 if beat % 2 else 0.0
            sent = k + 9
            bar.early_s = early_s
            bar.update(k / FPS, 1 / FPS, rises, chords[(beat // 4) % 4], sent % 30 == 0, (sent % 30) / 30, 120.0, sig)
            if sent % 30 == 15 and k > 20 * FPS:
                seen.append(sig.bar_position == (sent // 30) % 4 + 1)
        return np.mean(seen), bar.beat_entry % 30
    assert right(9 / FPS) == (1.0, 0), "the drum is on entry 0 of every 30"


def test_the_analyzer_tells_the_bar_how_early_its_beats_are():
    infos = build_listener_infos()
    infos.update(fakeDelay=0.0, led_latency=LAMPS_S)
    with OfflineClock() as clock:
        listener = Listener(infos)
        listener.dynamic_audio_latency = AGE_S
        for k in range(5):
            step_listener(listener, np.zeros(44100, dtype=np.float32), k * HOP, clock)
    assert abs(listener.analyzer._bar_position.early_s - AGE_S - LAMPS_S) < 1e-6


# ---- the break ----

def breaks(kicks, seconds, deep=(), sub=True):
    """(when `breakdown` turned on or off, its new value). A kick is confirmed 0.15 s late; `deep`: deep sounds that are no kick."""
    signal = LiveBreakdown(0.0)
    record = SimpleNamespace(breakdown=None, loudness=0.6, band_sub=0.0, drums_level=0.8)
    hits, kicks, moves, was = sorted([*kicks, *deep]), sorted(kicks), [], False
    for k in range(int(seconds * FPS)):
        now = k / FPS
        known = SimpleNamespace(kick_count=sum(t + 0.15 <= now for t in kicks), kick_time=lambda i: kicks[i])
        record.band_sub = 0.9 if sub and any(t <= now < t + 0.12 for t in hits) else 0.1
        signal.update(now, 1 / FPS, known, record)
        if record.breakdown != was:
            moves.append((now, record.breakdown))
            was = record.breakdown
    return moves


DRUMS = [*np.arange(1.0, 10.0, 0.5), *np.arange(22.0, 30.0, 0.5)]


def test_the_break_is_heard_soon_and_ends_with_the_first_kick():
    (on, a), (off, b) = breaks(DRUMS, 28.0)
    assert (a, b) == (True, False)
    assert 9.5 + 2.0 < on < 9.5 + 2.5 and 22.0 <= off < 22.05


def test_a_lone_deep_hit_does_not_end_the_break_for_long():
    moves = breaks(DRUMS, 28.0, deep=[19.5])
    assert [v for _, v in moves] == [True, False, True, False]
    assert moves[2][0] - moves[1][0] < 1.3 and 22.0 <= moves[3][0] < 23.1


def test_a_song_without_a_deep_kick_follows_the_rule_of_before():
    moves = breaks(DRUMS, 28.0, sub=False)
    assert [v for _, v in moves] == [True, False] and moves[1][0] > 23.0
