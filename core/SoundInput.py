"""
core/SoundInput.py - Which sound the show listens to, chosen on the Sound and lamps page.

- The choice is kept in config/sound_input.json, on this computer only (not in git): it is about the computer and
  not about the chandelier, so it is not in the saved setup.
- It replaces what the program was started with. When the program is started with something else later, that wins.
- From one live input to another, the input changes at once. The presets with a delay and the songs read from a
  file make the analyzer work differently: to or from those, the engine starts again.
"""
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from config import Configuration_manager
from connectors import Computer_sound
from light_guard import show_memory

logger = logging.getLogger("SoundInput")

FILE = Path(__file__).resolve().parents[1] / "config" / "sound_input.json"
LIVE = ("computer", "aux", "usb")
STARTED = "started"             # what the program was started with
LONGEST_DELAY_S = 0.5
LONGEST_NAME = 200
START_LABELS = {"spotify": "Virtual cable, played 5 s later", "spotify_aux": "Virtual cable to the aux output, played 5 s later",
                "aux": "Aux input, played 5 s later", "mic": "The default input of this computer", "custom": "Set by hand"}
NO_LIBRARY = "This computer cannot give its own sound yet: the library PyAudioWPatch is missing."


class SoundInput:
    def __init__(self, started_with: str, song: bool, infos: Dict[str, Any], file: Path = FILE) -> None:
        """`started_with`: one line that says how the program was started. `song`: with a song file."""
        self._file = Path(file)
        self._started_with = started_with
        self._saved = self._checked(show_memory.read(self._file))
        self._output = {key: infos[key] for key in ("audio_output_latency", "output_latency_by_device") if key in infos}
        self._led_latency = float(infos.get("led_latency") or 0.0)
        self._source: Any = None        # connectors/Local_Microphone.py, when the sound comes from an input
        self._listener: Any = None

        preset = str(infos.get("audio_preset", Configuration_manager.DEFAULT_AUDIO_PRESET)).lower().strip()
        started_live = not song and preset.startswith("live_") and preset[5:] in LIVE
        # Shown as one more choice, when it is not one of the live inputs.
        self._start_label = None if started_live else "A song file" if song else START_LABELS.get(preset, "As it was started")
        self.replaces_the_start = self._saved["input"] != STARTED and self._saved["instead_of"] == started_with
        if self.replaces_the_start:
            infos["audio_preset"], infos["live_input_name"] = f"live_{self._saved['input']}", self._saved["name"]
        else:
            self._saved["input"] = preset[5:] if started_live else STARTED
            self._saved["name"] = str(infos.get("live_input_name") or "") if started_live else ""
        self._delays = {**(infos.get("live_input_latency") or {}), **self._saved["delays"]}
        infos["live_input_latency"] = self._delays

    @staticmethod
    def _checked(values: Dict[str, Any]) -> Dict[str, Any]:
        """A strange file must not stop the show."""
        kind, name, delays = values.get("input"), values.get("name"), values.get("delays")
        return {
            "input": kind if kind in LIVE else STARTED,
            "name": name if isinstance(name, str) else "",
            "instead_of": values.get("instead_of"),
            "delays": {k: float(v) for k, v in delays.items() if k in LIVE and _is_delay(v)}
            if isinstance(delays, dict) else {},
        }

    def connect(self, listener: Any, source: Any) -> None:
        self._listener, self._source = listener, source

    @property
    def live(self) -> Optional[str]:
        """The live input in use, or None with a delay or a song file."""
        return getattr(self._source, "live_input", None)

    def state(self) -> Dict[str, Any]:
        live = self.live
        return {
            "input": self._saved["input"],
            "live": live is not None,
            "name": self._saved["name"],
            "names": list(getattr(self._source, "device_names", ())) if live else [],
            "start": self._start_label,
            "computer": Computer_sound.pyaudiowpatch is not None,
            "stream": getattr(self._listener, "audio_stream_state", None),
            "delay": self._source.input_latency if live else None,
        }

    async def choose(self, kind: Any, name: Any = "") -> bool:
        """True when the engine must start again for it. Raises ValueError with a sentence for a person."""
        known = kind in LIVE or (kind == STARTED and self._start_label is not None)
        if not known or not isinstance(name, str) or len(name) > LONGEST_NAME:
            raise ValueError("This sound input is not known.")
        if kind == "computer" and Computer_sound.pyaudiowpatch is None:
            raise ValueError(NO_LIBRARY)
        name = name if kind != STARTED else ""
        if (kind, name) == (self._saved["input"], self._saved["name"]):
            return False
        self._save(input=kind, name=name, instead_of=self._started_with)
        logger.info("(SI) Sound input chosen: %s %s", kind, name)
        if self.live is None or kind == STARTED:
            return True
        await self._source.choose(kind, name, float(self._delays.get(kind, 0.0)))
        # The speakers of this computer have their own delay, those of the other inputs are not ours.
        wanted = {**self._output, "audio_preset": f"live_{kind}"}
        try:
            await self._source.on_audio_thread(Configuration_manager.resolve_audio_config, wanted)
        except TimeoutError:
            logger.warning("(SI) The sound card does not answer: the delay of the speakers is not known.")
        self._listener.analyzer.hardware_latency = self._led_latency - float(wanted.get("audio_output_latency") or 0.0)
        return False

    def set_delay(self, seconds: Any) -> None:
        """How long before it reaches the program the music was heard: the beats come that much earlier."""
        live = self.live
        if live is None:
            raise ValueError("The delay can only be set for a live input.")
        if not _is_delay(seconds):
            raise ValueError("This delay is not possible.")
        self._save(delays={**self._saved["delays"], live: float(seconds)})
        self._delays[live] = self._source.input_latency = float(seconds)

    def _save(self, **changes: Any) -> None:
        values = {**self._saved, **changes}
        if not show_memory.write(self._file, values):
            raise ValueError("The computer could not write the choice. Is the disk full?")
        self._saved = values


def _is_delay(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0.0 <= value <= LONGEST_DELAY_S
