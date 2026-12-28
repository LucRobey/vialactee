"""The Music Analyser page of the full app: what the engine hears (core/MusicView.py), the choice of the sound
input (core/SoundInput.py) and the actions of the page (core/MusicCommands.py)."""
import asyncio
import json
import types
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

import core.MusicCommands  # noqa: F401  registers the actions
from connectors import Local_Microphone as microphone
from core.CommandRouter import router
from core.MusicView import AT_ONCE, FLOW, KEPT, MusicView
from core.SoundInput import SoundInput
from music.api import MusicSignals
from research.scoreboard import status


# ---- what is heard ------------------------------------------------------------------------------

class Ears:
    """A listener whose signals are set by hand."""

    def __init__(self):
        self.signals = MusicSignals()
        self.sound_heard, self.bpm, self.beat_phase = True, 120.0, 0.5
        self.context = SimpleNamespace(energy=0.5)


@pytest.fixture
def heard():
    clock = [1000.0]
    ears = Ears()
    view = MusicView(ears, clock=lambda: clock[0])

    def play(pictures, **signals):
        for _ in range(pictures):
            clock[0] += 1 / 30
            for name, value in signals.items():
                setattr(ears.signals, name, value)
            view.note()

    return SimpleNamespace(view=view, ears=ears, play=play, clock=clock)


def test_nothing_is_kept_while_no_page_asks(heard):
    heard.play(10)
    assert heard.view.since(None, 0)["pictures"] == []
    heard.play(3)
    assert len(heard.view.since(heard.view.run, 0)["pictures"]) == 3
    heard.clock[0] += 60
    heard.play(5)
    assert heard.view.since(heard.view.run, 3)["pictures"] == []


def test_a_beat_of_one_picture_is_told_once(heard):
    first = heard.view.since(None, 0)
    heard.play(1)
    heard.play(1, beat=True, bar_position=3)
    heard.play(2, beat=False)
    answer = heard.view.since(first["run"], first["number"])
    beats = [p[1 + FLOW.index("beat")] for p in answer["pictures"]]
    assert beats == [0, 1, 0, 0] and answer["pictures"][1][1 + FLOW.index("bar_position")] == 3
    heard.play(1)
    assert len(heard.view.since(answer["run"], answer["number"])["pictures"]) == 1


def test_the_values_are_those_of_the_engine(heard):
    heard.view.since(None, 0)
    heard.play(1, loudness=np.float32(0.25), vocal_present=np.bool_(True), chord="G#:min", bar_position=2, kick_level=float("nan"))
    signals = heard.view.since(None, 0)["signals"]
    assert (signals["loudness"], signals["vocal_present"], signals["chord"], signals["bar_position"]) == (0.25, True, "G#:min", 2)
    assert signals["kick_level"] is None and signals["tom"] is None
    json.dumps(signals, allow_nan=False)


@pytest.mark.parametrize("run, number", [("other", 3), (None, None), (0, 10 ** 9), ("same", 10 ** 9), ("same", -1), ("same", True), ("same", "2")])
def test_a_strange_or_old_question_gets_the_last_pictures(heard, run, number):
    for _ in range(5):
        heard.view.since(None, 0)
        heard.play(KEPT // 2)
    answer = heard.view.since(heard.view.run if run == "same" else run, number)
    times = [p[0] for p in answer["pictures"]]
    assert len(times) == AT_ONCE and times == sorted(times) and times[-1] == round(heard.clock[0], 3)


def test_the_next_beat_is_told_before(heard):
    assert heard.view.since(None, 0)["next_beat"] == {"at": 1000.25, "every": 0.5}
    heard.ears.sound_heard = False
    assert heard.view.since(None, 0)["next_beat"] is None


# ---- the sound input ----------------------------------------------------------------------------

def sound_input(tmp_path, started="usb", song=False, **infos):
    infos = {"audio_preset": started, **infos}
    return SoundInput(json.dumps([started, song]), song, infos, tmp_path / "sound_input.json"), infos


def with_microphone(chosen, infos):
    listener = SimpleNamespace(analyzer=SimpleNamespace(hardware_latency=0.0))
    live = infos["audio_preset"].removeprefix("live_") if infos["audio_preset"].startswith("live_") else None
    source = microphone.Local_Microphone(listener, {"fakeDelay": 0.0, "live_input": live, "live_input_latency": infos["live_input_latency"]})
    chosen.connect(listener, source)
    return source


def choose(chosen, *what):
    async def go():
        with patch("core.SoundInput.Configuration_manager.resolve_audio_config") as resolve:
            resolve.side_effect = lambda infos: infos.update(audio_output_latency=0.19 if infos["audio_preset"] == "live_computer" else 0.0)
            return await chosen.choose(*what)
    return asyncio.run(go())


def test_from_one_live_input_to_another_at_once(tmp_path):
    chosen, infos = sound_input(tmp_path, "live_usb", led_latency=0.05, live_input_latency={"aux": 0.1})
    source = with_microphone(chosen, infos)
    assert chosen.state()["input"] == "usb" and chosen.state()["start"] is None
    assert choose(chosen, "aux", "Line In") is False
    assert (source.live_input, source.live_input_name, source.input_latency) == ("aux", "Line In", 0.1)
    assert chosen._listener.analyzer.hardware_latency == 0.05
    with patch("core.SoundInput.Computer_sound.pyaudiowpatch", object()):
        assert choose(chosen, "computer") is False
    assert chosen._listener.analyzer.hardware_latency == pytest.approx(0.05 - 0.19)


def test_the_choice_is_kept_until_the_program_is_started_with_something_else(tmp_path):
    chosen, infos = sound_input(tmp_path, "live_usb")
    with_microphone(chosen, infos)
    choose(chosen, "aux", "Line In")
    again, infos = sound_input(tmp_path, "live_usb")
    assert again.replaces_the_start and (infos["audio_preset"], infos["live_input_name"]) == ("live_aux", "Line In")
    other, infos = sound_input(tmp_path, "live_computer")
    assert not other.replaces_the_start and infos["audio_preset"] == "live_computer"


@pytest.mark.parametrize("started, song, label", [("spotify", False, "Virtual cable, played 5 s later"), ("live_usb", True, "A song file")])
def test_to_and_from_a_sound_with_a_delay_the_engine_starts_again(tmp_path, started, song, label):
    chosen, infos = sound_input(tmp_path, started, song)
    chosen.connect(SimpleNamespace(), SimpleNamespace(live_input=None))
    state = chosen.state()
    assert (state["input"], state["live"], state["start"], state["delay"]) == ("started", False, label, None)
    assert choose(chosen, "usb") is True
    again, infos = sound_input(tmp_path, started, song)
    assert again.replaces_the_start and infos["audio_preset"] == "live_usb" and again.state()["start"] == label
    with_microphone(again, infos)
    assert choose(again, "started") is True
    assert not sound_input(tmp_path, started, song)[0].replaces_the_start


def test_a_refused_choice_changes_nothing(tmp_path):
    chosen, infos = sound_input(tmp_path, "live_usb")
    source = with_microphone(chosen, infos)
    for what in (("microphone",), ("started",), (None,), ("aux", 3), ("aux", "x" * 1000), ("computer",)):
        with patch("core.SoundInput.Computer_sound.pyaudiowpatch", None), pytest.raises(ValueError):
            choose(chosen, *what)
    with patch("core.SoundInput.show_memory.write", return_value=False), pytest.raises(ValueError, match="disk"):
        choose(chosen, "aux")
    assert source.live_input == "usb" and chosen.state()["input"] == "usb"


def test_the_delay_is_kept_for_each_input(tmp_path):
    chosen, infos = sound_input(tmp_path, "live_usb")
    source = with_microphone(chosen, infos)
    chosen.set_delay(0.11)
    assert source.input_latency == 0.11
    choose(chosen, "aux")
    assert source.input_latency == 0.0
    choose(chosen, "usb")
    assert source.input_latency == 0.11
    assert sound_input(tmp_path, "live_usb")[1]["live_input_latency"] == {"usb": 0.11}
    for wrong in (-0.1, 9, None, True, "0.1", float("nan")):
        with pytest.raises(ValueError):
            chosen.set_delay(wrong)


@pytest.mark.parametrize("text", ["", "[]", '{"input": "microphone", "name": 3, "delays": [1], "instead_of": 5}', '{"delays": {"usb": "x", "aux": 99}}'])
def test_a_strange_file_never_stops_the_show(tmp_path, text):
    (tmp_path / "sound_input.json").write_text(text)
    chosen, infos = sound_input(tmp_path, "live_usb")
    assert not chosen.replaces_the_start and infos["live_input_latency"] == {}


def test_the_open_input_is_closed_and_the_new_one_opened():
    opened, closed = [], []

    class Stream:
        active = silent_when_paused = True

        def __init__(self, mic):
            self.kind = mic.live_input
            opened.append(self.kind)

        def start(self): pass
        def close(self): closed.append(self.kind)

    async def go():
        source = microphone.Local_Microphone(SimpleNamespace(), {"fakeDelay": 0.0, "live_input": "usb"})
        source.RETRY_S = 0.01
        keeper = asyncio.create_task(source._keep_stream_open())
        await asyncio.sleep(0.4)
        await source.choose("aux", "", 0.0)
        await asyncio.sleep(0.6)
        keeper.cancel()
        await asyncio.gather(keeper, return_exceptions=True)
        assert source.listener.audio_stream_state == "running" and source.device_names == ["Line In (USB)"]

    devices = [{"name": "Line In (USB)", "max_input_channels": 2}, {"name": "Speakers", "max_input_channels": 0}]
    with patch.object(microphone.Local_Microphone, "_open_stream", lambda mic: Stream(mic)), \
            patch.object(microphone.Local_Microphone, "_refresh_devices", lambda self: None), \
            patch("connectors.Local_Microphone.sd", SimpleNamespace(query_devices=lambda: devices)):
        asyncio.run(go())
    assert opened == ["usb", "aux"] and closed[0] == "usb"


def test_each_input_is_listed_once_with_its_longest_name():
    devices = [{"name": n, "max_input_channels": c} for n, c in (
        ("Microphone (USB Audio Device w", 2), ("Microphone (USB Audio Device with a long name)", 2), ("Line In", 1), ("Speakers", 0))]
    assert microphone.input_names(devices) == ["Line In", "Microphone (USB Audio Device with a long name)"]


def test_names_that_only_windows_uses_are_not_listed():
    """What the owner's computer answered on 2026-12-28, shortened."""
    devices = [{"name": n, "max_input_channels": 2, "hostapi": api} for n, api in (
        ("Mappeur de sons Microsoft - Input", 0), ("CABLE Output (VB-Audio Virtual ", 0), ("Microphone (Senary Audio captur", 0),
        ("Pilote de capture audio principal", 1), ("CABLE Output (VB-Audio Virtual Cable)", 1),
        ("Input (Senary Audio headphone)", 3), ("Réseau de microphones 1 ()", 3))]
    assert microphone.input_names(devices) == ["CABLE Output (VB-Audio Virtual Cable)", "Microphone (Senary Audio captur"]


# ---- the actions of the page ----------------------------------------------------------------------

def act(mm, action, **payload):
    return asyncio.run(router.dispatch(mm, {"page": "app", "action": action, "payload": payload}))


def test_the_actions_answer_a_person(tmp_path, heard):
    chosen, infos = sound_input(tmp_path, "live_usb")
    with_microphone(chosen, infos)
    mm = SimpleNamespace(music_view=heard.view, sound_input=chosen)
    answer = act(mm, "music_heard")
    assert answer["applied"] and answer["input"]["input"] == "usb"
    json.dumps(answer, allow_nan=False)
    assert act(mm, "choose_sound_input", input="microphone") == {"applied": False, "message": "This sound input is not known."}
    assert act(mm, "set_sound_delay", seconds=0.1) == {"applied": True}
    mm.sound_input = None
    assert act(mm, "music_heard")["input"] is None and not act(mm, "choose_sound_input", input="usb")["applied"]


def test_the_engine_starts_again_after_the_answer(tmp_path, monkeypatch):
    monkeypatch.setattr("core.MusicCommands.ANSWER_FIRST_S", 0.02)
    chosen, _ = sound_input(tmp_path, "spotify")
    chosen.connect(SimpleNamespace(), None)

    async def go():
        mm = types.SimpleNamespace(sound_input=chosen, _restart_requested=asyncio.Event())
        answer = await router.dispatch(mm, {"page": "app", "action": "choose_sound_input", "payload": {"input": "usb"}})
        assert answer == {"applied": True, "restart": True} and not mm._restart_requested.is_set()
        await asyncio.wait_for(mm._restart_requested.wait(), 1)
    asyncio.run(go())


def test_the_scores_of_the_page_are_the_last_ones(tmp_path):
    written = status.write_app_signals(tmp_path / "signals.js").read_text(encoding="utf-8")
    assert written == (status.REPO / "app" / "signals.js").read_text(encoding="utf-8"), \
        "Run python -m research.scoreboard.status"
