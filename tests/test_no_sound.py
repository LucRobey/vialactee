"""
tests/test_no_sound.py
No music: the calm look comes, no beat is played, the clock never stops, and the show returns with the sound
(music/SoundPresence.py, core/CalmLook.py, connectors/Local_Microphone.py). The long version, on real songs with
5-minute silences: tools/no_sound_trial.py.
"""
import asyncio
import threading
import time
import types
from unittest.mock import patch

import numpy as np
import pytest

from connectors import Local_Microphone as mic_module
from connectors.AudioThread import AudioThread
from connectors.Local_Microphone import Local_Microphone
from core.CalmLook import FADE_S, HIGH, CalmLook
from modes.Mode import Mode
from music.SoundPresence import BACK_TICKS, GONE_TICKS, HUSH_TICKS, SoundPresence

SR, CHUNK = 44100, 1024
INFO = types.SimpleNamespace(currentTime=0.0, inputBufferAdcTime=0.0)


# ---------------------------------------------------------------- is there music?

class _Ears:
    """Feeds levels to SoundPresence, with an analyzer that plays a beat on every tick."""

    def __init__(self, lookahead: float = 0.0) -> None:
        self.presence = SoundPresence(lookahead)
        self.rng = np.random.default_rng(1)

    def play(self, db: float, seconds: float, wobble: float = 6.0, lost: bool = False):
        """`wobble`: how much the level moves. Returns (heard, beat let through) for each tick."""
        out = []
        for _ in range(int(seconds * 60)):
            a = types.SimpleNamespace(is_beat=True, is_real_beat=True, is_dropped_beat=False,
                                      is_song_change=False, is_verse_chorus_change=False)
            level = db + self.rng.uniform(-wobble, 0.0)
            self.presence.tick(types.SimpleNamespace(sound_db=level), a, lost)
            out.append((self.presence.heard, a.is_beat))
        return out


def test_silence_stops_the_beats_then_the_show():
    ears = _Ears()
    assert all(h and b for h, b in ears.play(-20, 5))
    quiet = ears.play(-100, 300)
    assert [h for h, _ in quiet].index(False) == GONE_TICKS - 1
    assert [b for _, b in quiet].index(False) == HUSH_TICKS - 1
    assert not any(h for h, _ in quiet[GONE_TICKS:]) and not any(b for _, b in quiet[HUSH_TICKS:])
    back = ears.play(-20, 2)
    assert [h for h, _ in back].index(True) == BACK_TICKS - 1


@pytest.mark.parametrize("lookahead", [0.0, 5.0])
def test_one_silence_is_at_most_one_change_of_song(lookahead):
    presence, rng = SoundPresence(lookahead), np.random.default_rng(1)

    def play(db, seconds):
        """An analyzer that announces a new song and a new verse every second."""
        songs = verses = 0
        for tick in range(int(seconds * 60)):
            flag = tick % 60 == 59
            a = types.SimpleNamespace(is_beat=False, is_real_beat=False, is_dropped_beat=False,
                                      is_song_change=flag, is_verse_chorus_change=flag)
            presence.tick(types.SimpleNamespace(sound_db=db + rng.uniform(-6.0, 0.0)), a, False)
            songs, verses = songs + a.is_song_change, verses + a.is_verse_chorus_change
        return songs, verses

    assert play(-100, 60)[0] <= 1       # started with nothing plugged in
    assert play(-20, 10)[0] >= 9        # music: the analyzer decides
    songs, verses = play(-100, 60)
    assert songs == 1 and verses <= 1
    assert play(-20, 10)[0] >= 9


@pytest.mark.parametrize("hum", [-70, -50, -40])
def test_the_hum_of_an_unplugged_cable_is_not_music(hum):
    ears = _Ears()
    ears.play(-20, 5)
    ears.play(-10, 0.1)                                          # the click of the plug
    heard = [h for h, _ in ears.play(hum, 300, wobble=1.0)]
    assert not any(heard[2 * 60:])
    ears.play(-10, 0.1)
    assert not ears.presence.heard                               # one more click is not music either
    assert [h for h, _ in ears.play(-20, 2)][-1]


def test_quiet_music_stays_music():
    ears = _Ears()
    ears.play(-15, 10)
    assert all(h for h, _ in ears.play(-45, 20))                 # 30 dB lower, but it moves
    assert all(h for h, _ in ears.play(-15, 5, wobble=1.0))      # steady, but loud


def test_a_song_played_very_low_is_music():
    ears = _Ears()
    ears.play(-20, 5)
    ears.play(-100, 5)
    assert [h for h, _ in ears.play(-48, 10)][-1]


def test_with_the_look_ahead_the_answer_waits_for_the_speakers():
    ears = _Ears(5.0)
    ears.play(-20, 10)
    quiet = [h for h, _ in ears.play(-100, 10)]
    assert quiet.index(False) == 300 + GONE_TICKS - 1
    back = [h for h, _ in ears.play(-20, 10)]
    assert back.index(True) == 300 + BACK_TICKS - 1


def test_a_dead_sound_card_does_not_wait():
    ears = _Ears(5.0)
    ears.play(-20, 10)
    dead = ears.play(-120, 10, lost=True)
    assert not dead[HUSH_TICKS][1]
    assert [h for h, _ in dead].index(False) == GONE_TICKS - 1


def test_nothing_connected_to_listen_changes_nothing():
    presence, a = SoundPresence(0.0), types.SimpleNamespace(is_beat=True)
    for _ in range(600):
        presence.tick(types.SimpleNamespace(sound_db=None), a, False)
    assert presence.heard and a.is_beat


# ---------------------------------------------------------------- the calm look

def test_calm_look_covers_and_uncovers_without_a_jump():
    look = CalmLook(100.0)
    layer = look.layer(50, None)
    show = np.full((50, 3), 200, dtype=np.int32)
    assert not look.advance(1 / 30, True) and not layer.showing
    before, biggest = show.astype(float), 0.0
    for i in range(300):
        changed = look.advance(1 / 30, False)
        assert changed == (i == 0)
        now = layer.mix(show, reverse=False).copy()
        biggest, before = max(biggest, float(np.abs(now - before).max())), now
        if (i + 1) / 30 >= FADE_S + 1 / 30:
            assert look.cover == 1.0
            assert 0 < now.max() <= HIGH * Mode._mood_colors[:2].max() + 1e-6
    assert biggest < 25
    for _ in range(int(FADE_S * 30) + 2):
        look.advance(1 / 30, True)
    assert not layer.showing


def test_calm_look_moves_and_does_not_depend_on_the_direction_of_the_effect():
    look = CalmLook(100.0)
    layer = look.layer(50, None)
    show = np.zeros((50, 3), dtype=np.int32)
    for _ in range(60):
        look.advance(1 / 30, False)
    first = layer.mix(show, reverse=False).copy()
    np.testing.assert_allclose(layer.mix(show, reverse=True)[::-1], first)
    for _ in range(60):
        look.advance(1 / 30, False)
    assert np.abs(layer.mix(show, reverse=False) - first).max() > 5


# ---------------------------------------------------------------- the sound card stops

class _Listener:
    def __init__(self) -> None:
        self.windows, self.dynamic_audio_latency, self.fft_band_values = [], 0.0, np.zeros(16)

    def process_raw_audio(self, audio) -> None:
        self.windows.append(float(np.abs(audio).max()))

    def update(self, fixed_dt=None) -> None:
        pass


def test_silence_replaces_the_missing_sound_in_real_time():
    clock = types.SimpleNamespace(t=1000.0)
    with patch("connectors.Local_Microphone.time.time", lambda: clock.t):
        listener = _Listener()
        mic = Local_Microphone(listener, {"fakeDelay": 5.0})
        for _ in range(100):
            clock.t += CHUNK / SR
            mic.audio_callback(np.ones((CHUNK, 2)), np.zeros((CHUNK, 2)), CHUNK, INFO, None)
            mic.step_analyzer()
        assert not listener.audio_lost and mic.delay_buffer.any()
        before = len(listener.windows)
        for _ in range(600):                                     # ten seconds without a callback
            clock.t += 1 / 60
            mic.step_analyzer()
        assert listener.audio_lost and not mic.delay_buffer.any()
        assert abs(len(listener.windows) - before - 600) <= 20
        assert max(listener.windows[-500:]) == 0.0
        assert listener.dynamic_audio_latency < 0.1
        mic.audio_callback(np.ones((CHUNK, 2)), np.zeros((CHUNK, 2)), CHUNK, INFO, None)
        mic.step_analyzer()
        assert not listener.audio_lost and listener.windows[-1] == 1.0
        clock.t -= 3600.0                                        # the computer's clock is set back
        for _ in range(60):
            clock.t += 1 / 60
            mic.step_analyzer()
        assert listener.audio_lost


class _Card:
    """Stands for sounddevice: one USB input that can be pulled out, and comes back with another number."""

    def __init__(self) -> None:
        self.names, self.streams, self.open_s, self.mode = ["Laptop", "USB"], [], 0.0, "raise"
        self.threads = set()
        self._list = list(self.names)

    def query_devices(self, i=None):
        devices = [{"name": n, "hostapi": 0, "max_input_channels": 2} for n in self._list]
        return devices if i is None else devices[i]

    def _terminate(self):
        self._list = []

    def _initialize(self):
        self._list = list(self.names)

    def InputStream(self, device, callback, **_):
        self.threads.add(threading.get_ident())
        time.sleep(self.open_s)
        stream = types.SimpleNamespace(name=self._list[device], active=True, on=False, closed=False, callback=callback)
        stream.start = lambda: setattr(stream, "on", True)
        stream.close = lambda: setattr(stream, "closed", True)
        self.streams.append(stream)
        return stream

    async def run(self):
        """The driver: 1024 samples to every open stream whose device is plugged in."""
        while True:
            for s in self.streams:
                if s.on and not s.closed and s.name in self.names:
                    s.callback(np.ones((CHUNK, 1)), CHUNK, INFO, None)
            await asyncio.sleep(CHUNK / SR)


@pytest.fixture
def card(monkeypatch):
    card = _Card()
    monkeypatch.setattr(mic_module, "sd", card)
    monkeypatch.setattr(Local_Microphone, "GAP_S", 0.1)
    monkeypatch.setattr(Local_Microphone, "STALL_S", 0.1)
    monkeypatch.setattr(Local_Microphone, "RETRY_S", 0.05)
    return card


async def _until(condition, seconds=3.0):
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "too long"
        await asyncio.sleep(0.01)


@pytest.mark.parametrize("dies", ["stalls", "stops"])
def test_an_unplugged_input_is_opened_again_when_it_is_back(card, dies):
    async def scenario():
        listener = _Listener()
        mic = Local_Microphone(listener, {"fakeDelay": 0.0, "input_device_id": 1})
        driver, task = asyncio.create_task(card.run()), asyncio.create_task(mic.listen_forever())
        await _until(lambda: listener.windows and listener.windows[-1] == 1.0)
        card.names = ["Laptop"]
        if dies == "stops":
            card.streams[0].active = False
        await _until(lambda: listener.audio_stream_state == "disconnected" and listener.audio_lost)
        assert "USB" in (listener.audio_stream_error or "") or "input" in listener.audio_stream_error
        ticks = len(listener.windows)
        await asyncio.sleep(0.2)
        assert len(listener.windows) > ticks and listener.is_externally_clocked      # the clock goes on
        assert len(card.streams) == 1                            # never the laptop's own microphone instead
        card.names, card.open_s = ["Laptop", "Webcam", "USB"], 0.15
        longest, last = 0.0, time.monotonic()
        while listener.audio_stream_state != "running" or listener.audio_lost:
            await asyncio.sleep(0.005)
            longest, last = max(longest, time.monotonic() - last), time.monotonic()
        assert longest < 0.1                                     # opening does not hold the lights
        assert [s.name for s in card.streams] == ["USB", "USB"] and card.streams[0].closed
        assert len(card.threads) == 1
        task.cancel()
        driver.cancel()
        await asyncio.gather(task, driver, return_exceptions=True)
        assert all(s.closed for s in card.streams) and not listener.is_externally_clocked

    asyncio.run(scenario())


def test_a_sound_card_that_hangs_is_given_up():
    async def scenario():
        thread, release, closed = AudioThread(), threading.Event(), []
        with pytest.raises(TimeoutError):
            await thread.run(lambda: release.wait(5) and "late stream", timeout=0.05, late=closed.append)
        assert await thread.run(lambda: "next", timeout=1.0) == "next"
        with pytest.raises(ValueError):
            await thread.run(lambda: int("x"), timeout=1.0)
        release.set()
        await _until(lambda: closed == ["late stream"])
        thread.stop()

    asyncio.run(scenario())


def test_a_strip_that_is_off_stays_dark_in_silence():
    from core.EffectGuard import OFF
    from tests.test_storage_places import make_mode_master
    mm = make_mode_master()
    dark, lit = mm.segments_list[:2]
    dark.force_mode(OFF)
    for segment in (dark, lit):
        segment.leds[:] = 0

    def frames(count):
        for _ in range(count):
            mm.calm.advance(1 / 30, False)
            for segment in (dark, lit):
                segment.update_leds()

    frames(90)
    assert not dark.leds[dark.indexes].any() and lit.leds[lit.indexes].any()
    dark.force_mode("Rainbow")          # turned on in the silence: it joins the others, without a jump
    frames(1)
    first = int(dark.leds[dark.indexes].max())
    frames(60)
    assert first < 10 < int(dark.leds[dark.indexes].max())
