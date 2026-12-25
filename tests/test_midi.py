"""
tests/test_midi.py
MIDI out: one note per beat, a clock that never jumps, nothing left playing (midi_out/, connectors/Midi_beat.py).
The long version, on real songs: tools/midi_trial.py.
"""
import socket
import types

import numpy as np
import pytest

from connectors import Midi_beat
from connectors.Midi_beat import MidiBeat
from midi_out.player import MAX_PULL, NOTE_S, Player
from midi_out.port import PortError, open_port
from music.api import Listener

ON, OFF = 0x90, 0x80


class _Port:
    def __init__(self):
        self.now, self.sent, self.closed = 0.0, [], False

    def send(self, message):
        self.sent.append((self.now, message[0]))

    def close(self):
        self.closed = True

    def times(self, status):
        return np.array([t for t, s in self.sent if s == status])


def _play(player, port, until, orders=()):
    """Runs the player on a made-up clock; `orders`: (instant, call)."""
    orders = sorted(orders, key=lambda o: o[0])
    while True:
        due = player.due
        if orders and (due is None or orders[0][0] <= due):
            port.now, call = orders.pop(0)
            call()
        elif due is not None and due <= until:
            port.now = max(port.now, due)
            player.run(port.now)
        else:
            return


def _beats(player, times, ahead=0.3):
    return [(t - ahead, lambda i=i, t=t: player.beat(i, t)) for i, t in enumerate(times)]


def test_one_note_on_each_beat_and_each_one_ends():
    port = _Port()
    player = Player(port, channel=1, note=60)
    times = 1.0 + 0.5 * np.arange(20)
    _play(player, port, 20.0, _beats(player, times))
    np.testing.assert_allclose(port.times(ON), times)
    np.testing.assert_allclose(port.times(OFF)[1:], times + NOTE_S)          # the first one is sent when the port opens
    assert len(port.times(0xF8)) == 0


def test_a_guess_that_moves_is_one_note():
    port = _Port()
    player = Player(port)
    told = [(0.5, lambda: player.beat(1, 1.0)), (0.7, lambda: player.beat(1, 1.03)), (0.8, lambda: player.beat(1, 1.01)),
            (1.02, lambda: player.beat(1, 1.05)), (1.03, lambda: player.beat(2, 1.06)), (1.1, lambda: player.beat(3, 1.5))]
    _play(player, port, 3.0, told)
    np.testing.assert_allclose(port.times(ON), [1.01, 1.5])


def test_no_note_once_the_music_stops():
    port = _Port()
    player = Player(port, clock=True)
    orders = _beats(player, [1.0, 1.5, 2.0, 2.5]) + [(2.3, player.hold), (3.5, player.stop)]
    _play(player, port, 10.0, orders)
    np.testing.assert_allclose(port.times(ON), [1.0, 1.5, 2.0])
    assert len(port.times(0xFC)) == 1 and port.times(0xF8).max() <= 3.5
    player.beat(9, 11.0)
    player.beat(10, 11.5)
    _play(player, port, 12.0)
    assert len(port.times(0xFA)) == 2                                        # and it starts again


def test_the_clock_has_24_ticks_per_beat_on_the_beats():
    port = _Port()
    player = Player(port, clock=True)
    times = 1.0 + 0.47 * np.arange(40)
    _play(player, port, times[-1], _beats(player, times))
    ticks = port.times(0xF8)
    assert port.times(0xFA)[0] <= ticks[0]
    np.testing.assert_allclose(np.diff(ticks), 0.47 / 24, atol=1e-6)
    assert max(np.abs(ticks - t).min() for t in times[3:]) < 1e-4


@pytest.mark.parametrize("after, shift", [(0.4, 0.17), (0.62, 0.3), (0.5, 0.25)])
def test_after_a_hard_cut_the_clock_catches_up_without_a_jump(after, shift):
    port = _Port()
    player = Player(port, clock=True)
    first = 1.0 + 0.5 * np.arange(20)
    second = first[-1] + shift + after * np.arange(40)
    second = second[second > first[-1] + 0.25]
    times = np.concatenate((first, second))
    _play(player, port, times[-1], _beats(player, times, ahead=0.15))
    ticks = port.times(0xF8)
    gaps = np.diff(ticks)
    assert gaps.min() > (1 - MAX_PULL) * min(0.4, after) / 24 * 0.95 and gaps.max() < (1 + MAX_PULL) * 0.85 / 24
    late = np.array([np.abs(ticks - t).min() for t in times[30:-1]])
    assert late.max() < 0.003 or late[5:].max() < 0.003
    np.testing.assert_allclose(gaps[-100:], after / 24, rtol=0.01)


def test_closing_leaves_nothing_playing():
    port = _Port()
    player = Player(port, clock=True)
    _play(player, port, 1.5, _beats(player, [1.0, 1.5]))
    assert port.sent[-1][1] in (ON, 0xF8)
    player.close()
    assert [s for _, s in port.sent[-3:]] == [0xFC, OFF, 0xB0] and port.closed


def test_a_port_is_never_replaced_by_another(monkeypatch):
    monkeypatch.setattr("midi_out.port.port_names", lambda: ["Microsoft GS Wavetable Synth"])
    with pytest.raises(PortError, match="No MIDI port named 'USB'.*Wavetable"):
        open_port("USB")


def test_only_changes_are_told(monkeypatch):
    clock = types.SimpleNamespace(t=100.0)
    monkeypatch.setattr(Midi_beat.time, "perf_counter", lambda: clock.t)
    midi = MidiBeat({"port": "x", "console_latency": 0.02}, led_latency=0.05)
    said = lambda: [midi._orders.get().split() for _ in range(midi._orders.qsize())]
    for i in range(30):
        midi.tick(False, 0.5 - i / 60, True)
        clock.t += 1 / 60
    assert said() == [["B", "1", "100.530000"]]                              # 0.05 s after the app's own light leaves, less 0.02
    midi.tick(True, 0.5, True)
    midi.tick(False, 0.48, True)
    assert [o[1] for o in said()] == ["2", "2"]
    for _ in range(9):
        midi.tick(False, None, True)
    for _ in range(9):
        midi.tick(False, None, False)
    assert said() == [["H"], ["S"]]


def test_the_program_ends_its_note_when_the_app_is_gone():
    ears = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ears.bind(("127.0.0.1", 0))
    ears.settimeout(10.0)
    midi = MidiBeat({"port": f"udp:{ears.getsockname()[1]}"}, 0.0)
    midi.start()
    midi.tick(False, 1.0, True)
    got = []
    while ON not in got:
        got.append(ears.recv(16)[0])
    midi.close()                                                             # closes its input, as a crash does
    ears.settimeout(0.5)
    with pytest.raises(TimeoutError):
        while True:
            got.append(ears.recv(16)[0])
    ears.close()
    assert OFF in got[got.index(ON):] and got[-1] == 0xB0


@pytest.mark.parametrize("model", ["MultiBandOnsetAudioAnalyzer", "AudioAnalyzer"])
@pytest.mark.parametrize("delay", [0.0, 5.0])
def test_the_listener_tells_the_next_beat(model, delay):
    listener = Listener({"useMicrophone": True, "fakeDelay": delay, "analyzer_model": model})
    told = []
    listener.on_tick = lambda *a: told.append(a)
    for _ in range(30):
        listener.process_raw_audio(np.random.default_rng(1).standard_normal(4096) * 0.1)
        listener.update(fixed_dt=1 / 60)
    assert len(told) == 30 and all(n is None or n >= 0.0 for _, n, _ in told) and all(h for *_, h in told)
