"""
connectors/Computer_sound.py
What Windows is playing, recorded directly and without delay (WASAPI loopback, preset `live_computer`).

`sounddevice` cannot do this, so the recording goes through PyAudioWPatch (Windows only, see requirements.txt).
The stream looks like a `sounddevice.InputStream` to connectors/Local_Microphone.py, with two differences hidden here:
- Windows records at the output's own rate (often 48,000 Hz): `StreamResampler` brings it to the engine's rate;
- Windows sends nothing at all while nothing is playing: `fill_silence` sends zeros instead, or the engine would stand
  still on its last beat.
"""
import logging
import math
import threading
import time
import types
from typing import Any, Callable, Optional

import numpy as np

try:
    import pyaudiowpatch
except ImportError:
    pyaudiowpatch = None

logger = logging.getLogger(__name__)

SILENT_AFTER_S: float = 0.15    # nothing received for this long: nothing is playing
SILENCE_MARGIN_S: float = 0.05  # zeros are sent up to this long ago, so they never overlap sound on its way


class StreamResampler:
    """Changes the rate of a mono stream given block by block (windowed-sinc filter, no jump between blocks)."""

    HALF_WIDTH = 16     # zero crossings of the filter on each side

    def __init__(self, rate_in: int, rate_out: int) -> None:
        g = math.gcd(rate_in, rate_out)
        self.up, self.down = rate_out // g, rate_in // g
        scale = min(1.0, rate_out / rate_in)                       # a lower rate out needs a lower cut-off
        self.half = int(math.ceil(self.HALF_WIDTH / scale))
        offsets = np.arange(-self.half + 1, self.half + 1)
        at = offsets[None, :] - (np.arange(self.up) / self.up)[:, None]
        window = 0.5 + 0.5 * np.cos(np.pi * np.clip(at / self.half, -1.0, 1.0))
        self.taps = np.sinc(at * scale * 0.95) * window
        self.taps /= self.taps.sum(axis=1, keepdims=True)
        self._reach = np.arange(2 * self.half)
        self._held = np.zeros(2 * self.half - 1)                   # samples the next block still needs
        self._next = 0                                             # next output, in 1/up of an input sample from _held[0]
        self.delay_s = self.half / rate_in                         # sound still held back after a block

    def process(self, block: np.ndarray) -> np.ndarray:
        x = np.concatenate((self._held, block))
        limit = (len(x) - 2 * self.half + 1) * self.up
        at = np.arange(self._next, limit, self.down)
        first, phase = np.divmod(at, self.up)
        out = np.einsum("ij,ij->i", x[first[:, None] + self._reach], self.taps[phase])
        used = len(x) - 2 * self.half + 1
        self._next = (int(at[-1]) + self.down if len(at) else self._next) - used * self.up
        self._held = x[used:]
        return out


class ComputerSoundStream:
    """Records an output of this computer. `callback` is called as sounddevice calls it for an InputStream."""

    silent_when_paused = True      # no data does not mean that the output is gone: only `active` tells that

    def __init__(self, callback: Callable[..., None], rate: int, blocksize: int, name: Optional[str] = None) -> None:
        if pyaudiowpatch is None:
            raise RuntimeError("The computer's own sound needs Windows and the library PyAudioWPatch "
                               "(pip install PyAudioWPatch)")
        self._callback = callback
        self._rate = rate
        self._lock = threading.Lock()
        self._last = time.monotonic()                              # up to when sound, or silence, was sent
        self._audio = pyaudiowpatch.PyAudio()
        self._stream: Any = None
        try:
            device = self._find(name)
            self._channels = int(device["maxInputChannels"])
            self._device_rate = int(device["defaultSampleRate"])
            self._resampler = StreamResampler(self._device_rate, rate) if self._device_rate != rate else None
            self._stream = self._audio.open(
                format=pyaudiowpatch.paFloat32, channels=self._channels, rate=self._device_rate, input=True,
                input_device_index=device["index"], frames_per_buffer=blocksize, stream_callback=self._received, start=False)
        except BaseException:
            self._audio.terminate()
            raise
        logger.info(f"(Computer_sound) Listening to '{device['name']}' ({self._device_rate} Hz)")

    def _find(self, name: Optional[str]) -> Any:
        if not name:
            return self._audio.get_default_wasapi_loopback()
        found = list(self._audio.get_loopback_device_info_generator())
        for device in found:
            if name.lower() in device["name"].lower():
                return device
        raise RuntimeError(f"No output named '{name}'. Outputs: {', '.join(d['name'] for d in found)}")

    def _received(self, data: bytes, frames: int, time_info: Any, status: int) -> Any:
        block = np.frombuffer(data, dtype=np.float32).reshape(-1, self._channels).mean(axis=1)
        with self._lock:
            self._last = time.monotonic()
            held = 0.0
            if self._resampler is not None:
                block, held = self._resampler.process(block), self._resampler.delay_s
            now = time_info["current_time"]
            info = types.SimpleNamespace(currentTime=now, inputBufferAdcTime=time_info["input_buffer_adc_time"] - held)
            self._callback(block.reshape(-1, 1), len(block), info, None)
        return None, pyaudiowpatch.paContinue

    def fill_silence(self) -> None:
        """To be called often: while nothing is playing, sends the silence that Windows does not send."""
        with self._lock:
            missing = time.monotonic() - self._last
            if missing < SILENT_AFTER_S:
                return
            frames = int((missing - SILENCE_MARGIN_S) * self._rate)
            self._last += frames / self._rate
            # the first of these samples is `missing` seconds old
            info = types.SimpleNamespace(currentTime=missing, inputBufferAdcTime=0.0)
            self._callback(np.zeros((min(frames, self._rate), 1)), min(frames, self._rate), info, None)

    @property
    def active(self) -> bool:
        return bool(self._stream.is_active())

    def start(self) -> None:
        self._last = time.monotonic()
        self._stream.start_stream()

    def close(self) -> None:
        try:
            self._stream.close()
        finally:
            self._audio.terminate()

    def __enter__(self) -> "ComputerSoundStream":
        self.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
