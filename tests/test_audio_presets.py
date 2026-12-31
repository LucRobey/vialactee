import pytest
import numpy as np
from unittest.mock import patch, MagicMock

import config.Configuration_manager as Configuration_manager
import music.AudioAnalyzer as AudioAnalyzer
import music.Listener as Listener


MOCK_DEVICES_WITH_VBCABLE = [
    {"name": "Mappeur de sons Microsoft - Input", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Microphone (Realtek(R) Audio)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Stereo Mix (Realtek(R) Audio)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Speakers (Realtek(R) Audio)", "max_input_channels": 0, "max_output_channels": 2},
    {"name": "CABLE Output (VB-Audio Virtual Cable)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "CABLE Input (VB-Audio Virtual Cable)", "max_input_channels": 0, "max_output_channels": 2},
]

MOCK_DEVICES_NO_VBCABLE = [
    {"name": "Mappeur de sons Microsoft - Input", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Microphone (Realtek(R) Audio)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Mixage stéréo (Realtek HD Audio Stereo input)", "max_input_channels": 2, "max_output_channels": 0},
    {"name": "Haut-parleur du PC", "max_input_channels": 0, "max_output_channels": 2},
]


def test_resolve_custom_preset():
    infos = {
        "audio_preset": "custom",
        "input_device_id": 99,
        "output_device_id": 88,
        "fakeDelay": 3.2
    }
    resolved = Configuration_manager.resolve_audio_config(infos)
    assert resolved["input_device_id"] == 99
    assert resolved["output_device_id"] == 88
    assert resolved["fakeDelay"] == 3.2


def test_resolve_spotify_preset():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_VBCABLE
    mock_sd.default.device = [1, 3]

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        infos = {"audio_preset": "spotify"}
        resolved = Configuration_manager.resolve_audio_config(infos)
        assert resolved["input_device_id"] == 4  # CABLE Output
        assert resolved["output_device_id"] == 3  # Speakers
        assert resolved["fakeDelay"] == 5.0


def test_resolve_spotify_preset_fallback():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_NO_VBCABLE
    mock_sd.default.device = [1, 3]

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        infos = {"audio_preset": "spotify"}
        resolved = Configuration_manager.resolve_audio_config(infos)
        assert resolved["input_device_id"] == 1  # Fallback default mic
        assert resolved["output_device_id"] == 3  # Speakers
        assert resolved["fakeDelay"] == 5.0


def test_resolve_spotify_aux_with_vbcable():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_VBCABLE
    mock_sd.default.device = [1, 3]

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        infos = {"audio_preset": "spotify_aux"}
        resolved = Configuration_manager.resolve_audio_config(infos)
        assert resolved["input_device_id"] == 4  # CABLE Output
        assert resolved["output_device_id"] == 3  # Speakers
        assert resolved["fakeDelay"] == 5.0


def test_resolve_spotify_aux_fallback_when_missing():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_NO_VBCABLE
    mock_sd.default.device = [1, 3]

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        infos = {"audio_preset": "spotify_aux"}
        resolved = Configuration_manager.resolve_audio_config(infos)
        # Should fall back cleanly to default input with 5s delay
        assert resolved["input_device_id"] == 1
        assert resolved["output_device_id"] == 3  # Speakers
        assert resolved["fakeDelay"] == 5.0


def test_resolve_aux_preset():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_VBCABLE
    mock_sd.default.device = [1, 3]

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        infos = {"audio_preset": "aux"}
        resolved = Configuration_manager.resolve_audio_config(infos)
        assert resolved["input_device_id"] == 1  # Default mic
        assert resolved["output_device_id"] == 3  # Speakers
        assert resolved["fakeDelay"] == 5.0


MOCK_DEVICES_WITH_BLUETOOTH = MOCK_DEVICES_WITH_VBCABLE + [
    {"name": "Haut-parleurs (JBL Flip 5)", "max_input_channels": 0, "max_output_channels": 2},
]


@pytest.mark.parametrize("preset", ["spotify", "aux"])
def test_preset_follows_windows_default_output(preset):
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_BLUETOOTH
    mock_sd.default.device = [1, 6]  # Windows output set to the Bluetooth speaker

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        resolved = Configuration_manager.resolve_audio_config({"audio_preset": preset})
        assert resolved["output_device_id"] == 6


def test_preset_ignores_cable_as_windows_default_output():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_BLUETOOTH
    mock_sd.default.device = [1, 5]  # Windows output set to CABLE Input

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        resolved = Configuration_manager.resolve_audio_config({"audio_preset": "spotify"})
        assert resolved["output_device_id"] == 3  # Speakers, never the cable


def test_output_latency_by_device():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_BLUETOOTH
    table = {"jbl": 0.2}

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        mock_sd.default.device = [1, 6]
        resolved = Configuration_manager.resolve_audio_config(
            {"audio_preset": "spotify", "output_latency_by_device": table}
        )
        assert resolved["audio_output_latency"] == 0.2

        mock_sd.default.device = [1, 3]
        resolved = Configuration_manager.resolve_audio_config(
            {"audio_preset": "spotify", "output_latency_by_device": table, "audio_output_latency": 0.01}
        )
        assert resolved["audio_output_latency"] == 0.01  # no match: left unchanged


def test_resolve_mic_preset():
    mock_sd = MagicMock()
    mock_sd.query_devices.return_value = MOCK_DEVICES_WITH_VBCABLE
    mock_sd.default.device = [1, 3]

    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        infos = {"audio_preset": "mic", "audio_output_latency": 0.19}
        resolved = Configuration_manager.resolve_audio_config(infos)
        assert resolved["input_device_id"] == 1
        assert resolved["output_device_id"] is None
        assert resolved["audio_output_latency"] == 0.0
        assert resolved["fakeDelay"] == 0.0


def test_audio_analyzer_odf_floor_and_speaker_window_math():
    class DummyIngestion:
        nb_of_fft_band = 16
        nb_of_chroma = 12

    # 1. Test fakeDelay = 0.0: ODF buffer size floored at 300, speaker window checks newest frames
    analyzer_0s = AudioAnalyzer.AudioAnalyzer(DummyIngestion(), {"fakeDelay": 0.0})
    assert analyzer_0s.odf_buffer_size == 300
    assert analyzer_0s.lookahead_seconds == 0.0

    # Put a pulse only at the end (newest frames)
    analyzer_0s.odf_buffer[:] = 0.0
    analyzer_0s.odf_buffer[-1] = 10.0
    analyzer_0s.speaker_phase = 1.05
    analyzer_0s.rolling_flux_baseline = 1.0

    analyzer_0s._advance_flywheel(0.016, 1.0)
    assert analyzer_0s.is_beat is True
    assert analyzer_0s.is_real_beat is True
    assert analyzer_0s.is_dropped_beat is False

    # 2. Test fakeDelay = 5.0: speaker window checks oldest frames (around index 0)
    analyzer_5s = AudioAnalyzer.AudioAnalyzer(DummyIngestion(), {"fakeDelay": 5.0})
    assert analyzer_5s.odf_buffer_size == 300
    analyzer_5s.odf_buffer[:] = 0.0
    analyzer_5s.odf_buffer[0] = 10.0  # Pulse in oldest frames
    analyzer_5s.speaker_phase = 1.05
    analyzer_5s.rolling_flux_baseline = 1.0

    analyzer_5s._advance_flywheel(0.016, 1.0)
    assert analyzer_5s.is_beat is True
    assert analyzer_5s.is_real_beat is True
    assert analyzer_5s.is_dropped_beat is False


def test_listener_ring_capacity_floor():
    listener = Listener.Listener({"fakeDelay": 0.0})
    assert listener._ring_capacity >= 16

    # Verify that raw audio process does not crash and updates smoothly
    audio_chunk = np.zeros(4096)
    listener.process_raw_audio(audio_chunk)
    assert len(listener.fft_band_values) == 16


# --- Live sound is the default (luc, 2026-12-30); the 5 s look-ahead is an option of three presets. ---

def test_the_default_is_live_sound():
    import json
    import os
    from connectors.Local_Microphone import Local_Microphone
    from tools.listener_config import build_listener_infos
    from transitions.api import MusicSnapshot

    with open(os.path.join(os.path.dirname(Configuration_manager.__file__), "app_config.json"), encoding="utf-8") as f:
        assert json.load(f)["audio_preset"] == Configuration_manager.DEFAULT_AUDIO_PRESET
    with patch("sounddevice.query_devices", return_value=MOCK_DEVICES_WITH_VBCABLE), \
         patch("sounddevice.default") as mock_default:
        mock_default.device = (1, 3)
        assert Configuration_manager.resolve_audio_config({})["fakeDelay"] == 0.0
    for model in Listener.ANALYZER_REGISTRY:
        assert Listener.Listener({"useMicrophone": False, "analyzer_model": model}).analyzer.lookahead_seconds == 0.0
    assert Local_Microphone(MagicMock(), {}).simulate_delay == 0.0
    assert MusicSnapshot().lookahead_seconds == 0.0
    assert build_listener_infos()["fakeDelay"] == 0.0
    assert build_listener_infos(lookahead_seconds=5.0)["fakeDelay"] == 5.0


@pytest.mark.parametrize("preset", ["spotify", "spotify_aux", "aux"])
def test_the_delay_is_kept_when_the_devices_cannot_be_listed(preset):
    with patch("sounddevice.query_devices", side_effect=OSError("no sound card")):
        assert Configuration_manager.resolve_audio_config({"audio_preset": preset})["fakeDelay"] == 5.0


@pytest.mark.parametrize("preset, delay", [("mic", 0.0), ("live_usb", 0.0), ("spotify", 5.0)])
def test_a_song_file_is_heard_from_this_computers_output(preset, delay):
    devices = MOCK_DEVICES_WITH_VBCABLE + [{"name": "WONDERBOOM 2", "max_input_channels": 0, "max_output_channels": 2}]
    with patch("sounddevice.query_devices", return_value=devices), patch("sounddevice.default") as mock_default:
        mock_default.device = (1, 6)
        infos = Configuration_manager.resolve_audio_config(
            {"audio_preset": preset, "output_latency_by_device": {"WONDERBOOM": 0.19}}, plays_file=True)
    assert (infos["fakeDelay"], infos["output_device_id"], infos["audio_output_latency"]) == (delay, 6, 0.19)
