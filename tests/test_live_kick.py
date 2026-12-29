"""
tests/test_live_kick.py
music/LiveKick.py: `kick` and `kick_present` when the sound is live. A drum loop goes through the real Listener with no
look-ahead, then scripted beats and kicks check the rules one by one.
"""
import tracemalloc
import types

import numpy as np
import pytest

from music.api import Listener
from music.BandKickSignals import BandKickSignals
from music.LiveKick import LiveKick, make_band_kick
from tools.choreography_probe import HOP, OfflineClock, step_listener
from tools.listener_config import build_listener_infos

SR, BPM = 44100, 120.0
LAMPS_S = 0.08                  # led_latency of the test
IN_TIME_S = 0.05                # AXIOM-05


def drum_loop(seconds, pattern=(0.0, 1.0, 2.0, 3.0), silent=()):
    """Kicks at `pattern` (beats of a bar), hats between the beats. `silent`: (start, end) without kicks. Returns (sound, kick times)."""
    n, beat = int(seconds * SR), 60.0 / BPM
    x, rng, times = np.zeros(n + SR, dtype=np.float32), np.random.default_rng(3), []
    t = np.arange(int(0.12 * SR)) / SR
    thump = (0.9 * np.sin(2 * np.pi * (50 * t + 4 * np.exp(-t / 0.02))) * np.exp(-t / 0.035)).astype(np.float32)
    hat = (0.12 * rng.standard_normal(int(0.03 * SR)) * np.exp(-np.arange(int(0.03 * SR)) / (0.008 * SR))).astype(np.float32)
    for b in range(int(seconds / beat)):
        at = int((b + 0.5) * beat * SR)
        x[at:at + len(hat)] += hat
    for bar in range(int(seconds / beat / 4)):
        for p in pattern:
            when = (4 * bar + p) * beat
            if not any(a <= when < b for a, b in silent):
                times.append(when)
                x[int(when * SR):int(when * SR) + len(thump)] += thump
    return x[:n], np.array(times)


def play(sound, look_ahead=0.0):
    """Every tick: (instant of the music the lamps show, kick, kick_present)."""
    infos = build_listener_infos()
    infos.update(fakeDelay=look_ahead, led_latency=LAMPS_S)
    shown = []
    with OfflineClock() as clock:
        listener = Listener(infos)
        listener.dynamic_audio_latency = 0.0
        for k in range(len(sound) // HOP):
            step_listener(listener, sound, k * HOP, clock)
            s = listener.signals
            shown.append((k / 60.0 + LAMPS_S - look_ahead, s.kick or 0.0, bool(s.kick_present)))
    return np.array(shown, dtype=float)


def test_live_kicks_are_lit_in_time():
    sound, real = drum_loop(24.0)
    shown = play(sound)
    lit = shown[shown[:, 1] > 0.0, 0]
    late = np.array([lit[np.argmin(np.abs(lit - t))] - t for t in real[(real > 10.0) & (real < 23.5)]] if len(lit) else [9.0])
    assert np.all(np.abs(late) < IN_TIME_S)
    assert np.mean(shown[shown[:, 0] > 10.0, 2]) > 0.95


def test_a_pattern_off_the_beat_is_lit_in_time():
    sound, real = drum_loop(30.0, pattern=(0.0, 1.5, 2.0))
    shown = play(sound)
    lit = shown[(shown[:, 1] > 0.0) & (shown[:, 0] > 14.0) & (shown[:, 0] < 29.5), 0]
    real = real[(real > 14.0) & (real < 29.5)]
    assert np.mean([np.min(np.abs(lit - t)) < IN_TIME_S for t in real]) > 0.9
    assert np.mean([np.min(np.abs(real - t)) < IN_TIME_S for t in lit]) > 0.9


def test_a_break_stops_the_kicks_and_they_come_back():
    sound, _ = drum_loop(40.0, silent=[(16.0, 26.0)])
    shown = play(sound)
    lit, present = shown[shown[:, 1] > 0.0, 0], shown[:, 2]
    during = (shown[:, 0] > 18.5) & (shown[:, 0] < 25.9)
    assert not np.any((lit > 18.0) & (lit < 25.9)) and not np.any(present[during])
    assert np.any((lit > 27.0) & (lit < 30.5)) and np.mean(present[shown[:, 0] > 30.0]) > 0.95


def test_with_the_look_ahead_nothing_changes():
    assert type(make_band_kick(32, 5.0)) is BandKickSignals and type(make_band_kick(32, 0.0)) is LiveKick


# ---- the rules, with scripted beats and kicks ----

def scripted(kicks, seconds, period=0.5, beats=True, live=None):
    """Beats every `period`, kicks confirmed 0.15 s after their time, a lead of 0.15 s. Returns the instants lit and the object."""
    live = live or LiveKick(32, 0.0)
    planner = types.SimpleNamespace(_lead=0.15, bpm=60.0 / period, _last_fired=None, next_in=None)
    a = types.SimpleNamespace(_beats=planner, is_beat=False, signals=types.SimpleNamespace(kick=None, kick_present=None),
                              ingestion=types.SimpleNamespace(dynamic_audio_latency=0.0))
    lit, todo = [], sorted(kicks)
    for k in range(int(seconds * 60)):
        now = k / 60.0
        while todo and todo[0] + 0.15 <= now:
            live._k_times[live._k_count % 512], live._k_strength[live._k_count % 512] = todo.pop(0), 0.8
            live._k_count += 1
        n = int((now + planner._lead) / period + 1e-9)
        a.is_beat = beats and (planner._last_fired is None or n * period > planner._last_fired + 1e-9)
        if a.is_beat:
            planner._last_fired = n * period
        planner.next_in = 0.1 if beats else None
        live.guess_from(a, now)
        if a.signals.kick:
            lit.append((now + planner._lead, a.signals.kick))
    return lit, live


def test_two_of_the_four_places_are_needed():
    one = [4.0]
    lit, _ = scripted(one, 14.0)
    assert lit == []
    lit, _ = scripted([4.0, 5.0], 5.8)                      # 2 and 4 beats before 6.0, lit from 5.85 on
    assert len(lit) == 0
    lit, _ = scripted([4.0, 5.0], 6.2)
    assert len(lit) == 1 and abs(lit[0][0] - 6.0) < 0.02 and lit[0][1] == pytest.approx(0.8)


def test_no_beat_no_kick():
    assert scripted(np.arange(1.0, 20.0, 0.5), 20.0, beats=False)[0] == []


def test_a_kick_out_of_order_does_not_stop_the_guesses():
    """On one song, a beat left out put one kick before the kick it followed, and the class stayed on it to the end."""
    live = LiveKick(32, 0.0)
    kicks = np.arange(1.0, 10.0, 0.5)
    scripted(kicks, 10.0, live=live)
    live._x[(live._placed - 1) % 512] -= 1.2
    live._at[:] = [live._placed - 2] * 4
    planner = types.SimpleNamespace(_lead=0.15, bpm=120.0, _last_fired=None, next_in=0.1)
    a = types.SimpleNamespace(_beats=planner, is_beat=False, signals=types.SimpleNamespace(kick=None, kick_present=None),
                              ingestion=types.SimpleNamespace(dynamic_audio_latency=0.0))
    lit, last = 0, 19
    for k in range(600, 1200):
        now = k / 60.0
        n = int((now + 0.15) / 0.5 + 1e-9)
        a.is_beat = n > last + 1
        if a.is_beat:
            last, planner._last_fired = n - 1, n * 0.5
        if now >= live.kick_time(live._k_count - 1) + 0.65:
            live._k_times[live._k_count % 512] = live.kick_time(live._k_count - 1) + 0.5
            live._k_strength[live._k_count % 512] = 0.8
            live._k_count += 1
        live.guess_from(a, now)
        lit += a.signals.kick > 0.0 and now > 14.0
    assert lit >= 10


def test_a_tick_keeps_no_memory():
    _, live = scripted(np.arange(1.0, 12.0, 0.5), 12.0)
    planner = types.SimpleNamespace(_lead=0.15, bpm=120.0, _last_fired=12.0, next_in=0.1)
    a = types.SimpleNamespace(_beats=planner, is_beat=False, signals=types.SimpleNamespace(kick=None, kick_present=None),
                              ingestion=types.SimpleNamespace(dynamic_audio_latency=0.0))
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    for k in range(600):
        live.guess_from(a, 12.0 + k / 60.0)
    grown = tracemalloc.get_traced_memory()[0] - before
    tracemalloc.stop()
    assert grown < 5_000
