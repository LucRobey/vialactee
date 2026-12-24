"""
tests/test_live_inputs.py
Live sound with no delay from the computer itself, the aux input or a USB sound input (`--live`).
"""
import types
from unittest.mock import patch

import numpy as np
import pytest

import config.Configuration_manager as Configuration_manager
from connectors import Computer_sound
from connectors.Computer_sound import ComputerSoundStream, StreamResampler
from connectors.Local_Microphone import Local_Microphone
from Main import parse_arguments

DEVICES = [
    {"name": "Microphone (HD Webcam USB)", "max_input_channels": 1, "max_output_channels": 0},
    {"name": "Microphone (Realtek(R) Audio)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Line In (USB Audio CODEC )", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Entrée ligne (Realtek(R) Audio)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Speakers (WONDERBOOM 2)", "max_input_channels": 0, "max_output_channels": 2},
    {"name": "DJM-900NXS2 Multichannel Record", "max_input_channels": 2, "max_output_channels": 0},
]


def _resolve(infos):
    with patch("sounddevice.query_devices", return_value=DEVICES), \
            patch("sounddevice.default", types.SimpleNamespace(device=(1, 4))):
        return Configuration_manager.resolve_audio_config(infos)


@pytest.mark.parametrize("kind, name, index", [
    ("aux", None, 3),                                   # the line input, not the USB one
    ("usb", None, 2),                                   # the sound input, not the webcam
    ("usb", "djm-900", 5),
    ("usb", "DJM-900NXS2 Multichannel Recorder (long name cut by Windows)", 5),
])
def test_live_input_is_found_by_name(kind, name, index):
    assert Configuration_manager.find_live_input(DEVICES, kind, name) == index


@pytest.mark.parametrize("preset", ["live_aux", "live_usb"])
def test_live_presets_have_no_delay(preset):
    infos = _resolve({"audio_preset": preset, "audio_output_latency": 0.19})
    assert infos["live_input"] == preset[5:]
    assert (infos["fakeDelay"], infos["output_device_id"], infos["audio_output_latency"]) == (0.0, None, 0.0)


def test_other_presets_are_not_live():
    assert _resolve({"audio_preset": "mic"})["live_input"] is None


def test_an_absent_input_is_an_error_and_is_found_when_it_comes_back():
    """Never another input, such as the room's microphone; and an input plugged in again has another number."""
    mic = Local_Microphone(types.SimpleNamespace(), {"fakeDelay": 0.0, "live_input": "usb"})
    opened = []
    with patch("connectors.Local_Microphone.sd.InputStream", side_effect=lambda **k: opened.append(k["device"])):
        for devices in (DEVICES, DEVICES[:2], DEVICES[1:]):
            query = lambda i=None, devices=devices: devices if i is None else devices[i]
            with patch("connectors.Local_Microphone.sd.query_devices", side_effect=query):
                if len(devices) == 2:
                    with pytest.raises(RuntimeError, match="No input named 'usb'.*Realtek"):
                        mic._open_stream()
                else:
                    mic._open_stream()
    assert opened == [2, 1]


def test_live_computer_keeps_the_delay_of_the_speaker():
    infos = _resolve({"audio_preset": "live_computer", "output_latency_by_device": {"WONDERBOOM": 0.19}})
    assert infos["live_input"] == "computer"
    assert infos["fakeDelay"] == 0.0
    assert infos["audio_output_latency"] == 0.19


def test_command_line():
    assert parse_arguments([]).live is None
    args = parse_arguments(["--live", "usb", "--live-name", "DJM"])
    assert (args.live, args.live_name) == ("usb", "DJM")


@pytest.mark.parametrize("rate", [48000, 96000, 44100 * 2])
def test_resampler_keeps_the_sound_whatever_the_blocks(rate):
    n = rate
    x = np.sin(2 * np.pi * 1000.0 * np.arange(n) / rate)
    whole = StreamResampler(rate, 44100).process(x)
    r, rng, parts, at = StreamResampler(rate, 44100), np.random.default_rng(1), [], 0
    while at < n:
        size = int(rng.integers(1, 1500))
        parts.append(r.process(x[at:at + size]))
        at += size
    cut = np.concatenate(parts)
    np.testing.assert_allclose(cut, whole, atol=1e-12)
    assert abs(len(cut) - 44100) <= 44100 * r.delay_s + 2
    t = np.arange(len(cut)) / 44100 - (r.half) / rate          # the filter starts on zeros it was given before the sound
    good = slice(200, -200)
    best = min(np.max(np.abs(cut[good] - np.sin(2 * np.pi * 1000.0 * (t[good] + d / rate)))) for d in (0, 1))
    assert best < 1e-3


def test_resampler_removes_what_the_lower_rate_cannot_hold():
    t = np.arange(96000) / 96000
    out = StreamResampler(96000, 44100).process(np.sin(2 * np.pi * 30000.0 * t))
    assert np.max(np.abs(out[200:-200])) < 0.01


class _FakePyAudio:
    """One stereo output at 48,000 Hz, as PyAudioWPatch shows it."""
    device = {"name": "Speakers [Loopback]", "index": 7, "maxInputChannels": 2, "defaultSampleRate": 48000.0}

    def __init__(self):
        self.closed = False

    def get_default_wasapi_loopback(self):
        return self.device

    def get_loopback_device_info_generator(self):
        yield self.device

    def open(self, **settings):
        self.settings = settings
        return types.SimpleNamespace(start_stream=lambda: None, close=lambda: None, is_active=lambda: True)

    def terminate(self):
        self.closed = True


@pytest.fixture
def windows(monkeypatch):
    fake = types.SimpleNamespace(PyAudio=_FakePyAudio, paFloat32=1, paContinue=0)
    monkeypatch.setattr(Computer_sound, "pyaudiowpatch", fake)
    clock = types.SimpleNamespace(t=100.0)
    monkeypatch.setattr(Computer_sound.time, "monotonic", lambda: clock.t)
    return clock


def test_computer_sound_reaches_the_analyzer_at_its_own_rate(windows):
    listener = types.SimpleNamespace()
    mic = Local_Microphone(listener, {"fakeDelay": 0.0, "live_input": "computer"})
    stream = ComputerSoundStream(mic.audio_callback, 44100, 1024)
    block = np.full((480, 2), 0.5, dtype=np.float32).tobytes()
    for _ in range(100):                                                # one second
        stream._received(block, 480, {"current_time": 1.0, "input_buffer_adc_time": 0.99}, 0)
    assert abs(mic._total_written - 44100) < 30
    assert abs(mic.audio_data[mic._audio_write_pos - 100] - 0.5) < 1e-6


def test_silence_is_sent_only_when_windows_sends_nothing(windows):
    got = []
    stream = ComputerSoundStream(lambda data, frames, info, status: got.append((len(data), float(np.abs(data).max()))), 44100, 1024)
    with stream:
        windows.t += 0.1
        stream.fill_silence()
        assert got == []                                                # a late block is not a silence
        for _ in range(120):                                            # two seconds with nothing playing
            windows.t += 1 / 60
            stream.fill_silence()
    assert all(peak == 0.0 for _, peak in got)
    assert abs(sum(n for n, _ in got) / 44100 - 2.1) < 0.2


def test_an_unknown_output_name_lists_the_outputs(windows):
    with pytest.raises(RuntimeError, match="Speakers"):
        ComputerSoundStream(lambda *a: None, 44100, 1024, "nothing like it")


def test_without_the_library_the_error_says_what_to_install(monkeypatch):
    monkeypatch.setattr(Computer_sound, "pyaudiowpatch", None)
    with pytest.raises(RuntimeError, match="PyAudioWPatch"):
        ComputerSoundStream(lambda *a: None, 44100, 1024)


@pytest.mark.parametrize("delay, age", [(0.0, 0.010), (5.0, 0.010 + 1024 / 44100)])
def test_age_of_the_newest_sample(delay, age):
    """The sound card gives the time of the first sample of a block; live sound counts from the last."""
    mic = Local_Microphone(types.SimpleNamespace(), {"fakeDelay": delay})
    info = types.SimpleNamespace(currentTime=5.0, inputBufferAdcTime=5.0 - 0.010 - 1024 / 44100)
    with patch("connectors.Local_Microphone.time.time", return_value=1000.0):
        mic.audio_callback(np.zeros((1024, 1)), 1024, info, None)
    assert abs((1000.0 - mic._newest_sample_time) - age) < 1e-6


def test_the_measured_delay_of_the_input_is_added():
    infos = {"fakeDelay": 0.0, "live_input": "usb", "live_input_latency": {"usb": 0.07, "computer": 0.03}}
    mic = Local_Microphone(types.SimpleNamespace(), infos)
    info = types.SimpleNamespace(currentTime=5.0, inputBufferAdcTime=5.0)
    with patch("connectors.Local_Microphone.time.time", return_value=1000.0):
        mic.audio_callback(np.zeros((1024, 1)), 1024, info, None)
    assert abs((1000.0 - mic._newest_sample_time) - 0.07) < 1e-6
