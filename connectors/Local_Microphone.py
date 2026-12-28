import numpy as np
import asyncio
import time
import logging
import threading

from config.Configuration_manager import find_live_input
from connectors import Computer_sound
from connectors.AudioThread import AudioThread

logger = logging.getLogger(__name__)

try:
    import sounddevice as sd
except ImportError:
    sd = None

def input_names(devices):
    """
    Windows lists each input once per sound system. The first system is the one `find_live_input` opens, but it cuts the
    names: the others only complete them. " - Input" is the end of Windows' own stand-in for "the usual input".
    """
    inputs = [device for device in devices if device["max_input_channels"] > 0 and not device["name"].endswith(" - Input")]
    names = {}
    for device in inputs:
        key = device["name"].lower()[:28]
        first = device.get("hostapi", 0) == inputs[0].get("hostapi", 0)
        if first or key in names:
            names[key] = max(names.get(key, ""), device["name"], key=len)
    return sorted(names.values())


class Local_Microphone:
    MAX_TICKS_PER_CALL = 6    # analyzer ticks made in one go when the task comes late (0.1 s of audio)
    MAX_BACKLOG_TICKS = 12    # further behind than this, the missed audio is skipped instead of replayed
    GAP_S = 0.25              # no sound received for this long: silence is given to the analyzer instead
    STALL_S = 1.0             # no sound received for this long: the input is opened again...
    FIRST_SOUND_S = 3.0       # ...but a newly opened one gets this long to start
    RETRY_S = 1.0             # time between two tries
    CARD_TIMEOUT_S = 5.0      # opening or closing takes longer than this: the sound card hangs

    def __init__(self, listener, infos):
        self.listener = listener
        self.useMicrophone          = infos.get("useMicrophone", True)
        self.simulate_delay         = infos.get("fakeDelay", 5.0)
        self.input_device_id        = infos.get("input_device_id", None)
        self.output_device_id       = infos.get("output_device_id", None)
        # Live presets: "computer", "aux" or "usb", and a part of the device's name when it is not found alone
        self.live_input             = infos.get("live_input")
        self.live_input_name        = infos.get("live_input_name") or None
        # What the sound card's own times leave out, measured once for each input
        self.input_latency          = float((infos.get("live_input_latency") or {}).get(self.live_input, 0.0))

        # Audio capture settings
        self.sample_rate = 44100
        self.chunk_size = 1024  # Size of the microphone chunk callbacks
        self.buffer_size = 4096 # Size of the sliding FFT window
        # The analyzer counts time in ticks of 1/60 s. It is advanced here, one tick per 735 samples of audio
        # received (as connectors/Local_AudioFile.py does), not by the display loop, which runs at another rate.
        self.hop_samples = int(round(self.sample_rate / 60.0))
        self.ring_size = 4 * self.buffer_size  # audio kept, so a task that comes late can still cut the windows it missed
        self.audio_data = np.zeros(self.ring_size)
        self.audio_lock = threading.Lock()
        self._audio_write_pos = 0
        self._total_written = 0      # samples received since the stream started
        self._processed = 0          # sample position of the last analyzer tick
        self._windows = np.zeros((self.MAX_TICKS_PER_CALL, self.buffer_size))
        self._window_ends = [0] * self.MAX_TICKS_PER_CALL
        self._newest_sample_time = None
        self.stream = None
        self._audio_thread = AudioThread()
        self._device_names = {}      # of the presets that give a number: the same input may come back with another one
        self._last_sound = time.time()   # when sound was last received, or silence given instead
        self._gap = False            # the sound card gives nothing: silence is given instead
        self._changed = False        # another live input was chosen while this one is open
        self.device_names = []       # those that can be chosen for the live input, read when it is opened

        self.listener.audio_stream_state = "disabled" if (not self.useMicrophone or sd is None) else "starting"
        self.listener.audio_stream_error = None
        self.listener.last_audio_callback_time = None
        
        # Audio delay buffer for fake X seconds delay
        if self.simulate_delay > 0:
            self.delay_frames = int(self.sample_rate * self.simulate_delay)
            self.delay_buffer = np.zeros((self.delay_frames, 2), dtype=np.float32)
            self.delay_index = 0

    def audio_callback(self, *args):
        """ This callback is called by sounddevice in a separate C-thread """
        if len(args) == 4:
            indata, frames, time_info, status = args
            outdata = None
        else:
            indata, outdata, frames, time_info, status = args

        if status:
            logger.debug(f"(Local_mic) status: {status}")

        self.listener.last_audio_callback_time = time.time()
            
        # 0. Simulate Delay Playback
        if outdata is not None and hasattr(self, 'delay_buffer'):
            m = len(indata)
            end_idx = self.delay_index + m
            
            # Map indata to buffer shape safely
            if indata.shape[1] == 1 and self.delay_buffer.shape[1] == 2:
                write_data = np.tile(indata, (1, 2))
            elif indata.shape[1] >= 2 and self.delay_buffer.shape[1] == 2:
                write_data = indata[:, :2]
            else:
                write_data = indata

            if end_idx <= self.delay_frames:
                outdata[:] = self.delay_buffer[self.delay_index:end_idx]
                self.delay_buffer[self.delay_index:end_idx] = write_data
            else:
                chunk1 = self.delay_frames - self.delay_index
                chunk2 = m - chunk1
                outdata[:chunk1] = self.delay_buffer[self.delay_index:]
                outdata[chunk1:] = self.delay_buffer[:chunk2]
                
                self.delay_buffer[self.delay_index:] = write_data[:chunk1]
                self.delay_buffer[:chunk2] = write_data[chunk1:]
                
            self.delay_index = self.delay_index + m
            if self.delay_index >= self.delay_frames:
                if not getattr(self, '_delay_played_trigger', False):
                    logger.info("(Local_mic) 5-SECOND DELAY REACHED! DELAYED AUDIO NOW PLAYING OUT OF SPEAKERS!")
                    self._delay_played_trigger = True
                self.delay_index %= self.delay_frames
        elif outdata is not None:
             outdata.fill(0)

        # Dynamic latency tracking
        # time_info contains the PortAudio timestamp when the first sample hit the ADC
        os_latency = max(0.0, time_info.currentTime - time_info.inputBufferAdcTime)
        if self.simulate_delay <= 0:
            # Live sound: the newest sample is one block younger than the first. The presets with a delay keep the
            # value their output_latency_by_device was adjusted with.
            os_latency = max(0.0, os_latency - len(indata) / self.sample_rate) + self.input_latency
        
        # If stereo, average out the two channels into mono for FFT pipeline
        if indata.shape[1] > 1:
            incoming = np.mean(indata, axis=1)
        else:
            incoming = indata[:, 0]
            
        # Write incoming data into circular buffer (zero allocation)
        m = len(incoming)
        with self.audio_lock:
            pos = self._audio_write_pos
            end = pos + m
            if end <= self.ring_size:
                self.audio_data[pos:end] = incoming
            else:
                chunk1 = self.ring_size - pos
                self.audio_data[pos:] = incoming[:chunk1]
                self.audio_data[:m - chunk1] = incoming[chunk1:]
            self._audio_write_pos = end % self.ring_size
            self._total_written += m
            self._last_sound = time.time()
            self._gap = False
            self._newest_sample_time = self._last_sound - os_latency

    def _open_stream(self):
        """The stream of the chosen input, not started. The device is looked up again at each call; raises if it is absent."""
        if self.live_input == "computer":
            return Computer_sound.ComputerSoundStream(self.audio_callback, self.sample_rate, self.chunk_size, self.live_input_name)
        device = self.input_device_id
        if self.live_input is not None:
            device = find_live_input(sd.query_devices(), self.live_input, self.live_input_name)
        # Dynamically determine input channels (1 or 2) based on device capabilities
        in_channels = 1
        if device is not None and sd is not None:
            try:
                dev_info = sd.query_devices(device)
                in_channels = min(2, max(1, int(dev_info.get("max_input_channels", 1))))
            except Exception:
                in_channels = 1
        elif sd is not None:
            try:
                default_in = sd.default.device[0]
                if default_in is not None and default_in >= 0:
                    dev_info = sd.query_devices(default_in)
                    in_channels = min(2, max(1, int(dev_info.get("max_input_channels", 1))))
            except Exception:
                in_channels = 1

        if self.simulate_delay > 0:
            return sd.Stream(
                device=(device, self.output_device_id),
                samplerate=self.sample_rate,
                channels=(in_channels, 2), # Explicitly handle 1 mono / 2 stereo in to 2 output speakers
                callback=self.audio_callback,
                blocksize=self.chunk_size
            )
        return sd.InputStream(
            device=device,
            samplerate=self.sample_rate,
            channels=in_channels,
            callback=self.audio_callback,
            blocksize=self.chunk_size
        )

    async def listen_forever(self):
        """
        Step the analyzer 60 times a second for as long as the program runs, whatever the sound card does. Another
        task opens the input and opens it again when it dies (`_keep_stream_open`).
        """
        if not self.useMicrophone or sd is None:
            self.listener.audio_stream_state = "disabled"
            logger.warning("(Local_mic) Microphone disabled or sounddevice not installed.")
            while True:
                await asyncio.sleep(1)

        # From here the analyzer is ticked by the audio (step_analyzer); Mode_master must not tick it too.
        self.listener.is_externally_clocked = True
        self._last_sound = time.time()
        keeper = asyncio.create_task(self._keep_stream_open(), name="SoundInput")
        try:
            while True:
                await self.listen()
                # Come back often enough to never be more than a tick or two behind the audio
                await asyncio.sleep(1/60)
        except asyncio.CancelledError:
            logger.info("(Local_mic) Audio stream task cancelled.")
            raise
        finally:
            self.listener.audio_stream_state = "stopped"
            self.listener.is_externally_clocked = False
            keeper.cancel()
            await asyncio.gather(keeper, return_exceptions=True)
            self._audio_thread.stop()

    async def _keep_stream_open(self) -> None:
        """Open the input, watch it, and start again one second after it dies, until cancelled."""
        problem = None
        while True:
            stream, self._changed = None, False
            try:
                stream = await self._audio_thread.run(self._start_stream, timeout=self.CARD_TIMEOUT_S, late=self._close_quietly)
                self.stream = stream
                self.listener.audio_stream_state = "running"
                self.listener.audio_stream_error = problem = None
                logger.info("(Local_mic) Sound input started correctly.")
                await self._watch(stream)
            except Exception as e:
                self.listener.audio_stream_state = "disconnected"
                self.listener.audio_stream_error = str(e)
                if str(e) != problem:       # the same problem comes back every second while a cable is out
                    problem = str(e)
                    logger.error(f"(Local_mic) No sound input, trying again every second: {e}")
            finally:
                self.stream = None
                if stream is not None:
                    try:
                        await self._audio_thread.run(self._close_quietly, stream, timeout=self.CARD_TIMEOUT_S)
                    except TimeoutError as e:
                        logger.warning(f"(Local_mic) The old input could not be closed: {e}")
            await asyncio.sleep(self.RETRY_S)

    async def _watch(self, stream) -> None:
        """Returns when another input was chosen, raises when this one is dead."""
        opened = time.monotonic()
        before = self.listener.last_audio_callback_time
        while True:
            await asyncio.sleep(0.25)
            if self._changed:
                return
            if not stream.active:
                raise RuntimeError("The sound input stopped (unplugged?)")
            last = self.listener.last_audio_callback_time
            if getattr(stream, "silent_when_paused", False):
                continue
            if last == before:
                if time.monotonic() - opened > self.FIRST_SOUND_S:
                    raise RuntimeError("The sound input gives nothing")
            elif time.time() - last > self.STALL_S:
                raise RuntimeError("The sound input gives nothing any more (unplugged?)")

    async def choose(self, kind: str, name: str, latency: float) -> None:
        """Listen to another live input. The one in use is closed first, about a second before."""
        self.live_input, self.live_input_name, self.input_latency = kind, name or None, latency
        self.input_device_id = self.output_device_id = None     # those of the input that the program started with
        self._device_names, self.device_names = {}, []
        self.listener.audio_stream_state, self.listener.audio_stream_error = "starting", None
        self._changed = True

    async def on_audio_thread(self, work, *arguments):
        """What asks the sound card something waits its turn: opening an input reads the list of devices again."""
        return await self._audio_thread.run(work, *arguments, timeout=self.CARD_TIMEOUT_S)

    def _start_stream(self):
        if self.live_input != "computer":
            self._refresh_devices()
        if self.live_input is not None:
            self.device_names = Computer_sound.output_names() if self.live_input == "computer" else input_names(sd.query_devices())
        stream = self._open_stream()
        try:
            stream.start()
        except BaseException:
            self._close_quietly(stream)
            raise
        return stream

    def _refresh_devices(self) -> None:
        """Read the list of inputs again: it is otherwise the one of the program's start, whatever is plugged since."""
        wanted = [a for a in ("input_device_id", "output_device_id") if isinstance(getattr(self, a), int) and getattr(self, a) >= 0]
        if not self._device_names:
            for attr in wanted:
                dev = sd.query_devices(getattr(self, attr))
                self._device_names[attr] = (dev["name"], dev["hostapi"])
        sd._terminate()
        sd._initialize()
        now = [(dev["name"], dev["hostapi"]) for dev in sd.query_devices()]
        for attr, name in self._device_names.items():
            if name not in now:
                raise RuntimeError(f"'{name[0]}' is not there")
            number = getattr(self, attr)
            if number >= len(now) or now[number] != name:
                setattr(self, attr, now.index(name))

    @staticmethod
    def _close_quietly(stream) -> None:
        try:
            stream.close()
        except Exception as e:
            logger.debug(f"(Local_mic) Closing the input: {e}")

    def _fill_gap(self) -> None:
        """While the sound card gives nothing, write silence in its place, as much as the time that passes."""
        now = time.time()
        with self.audio_lock:
            if now < self._last_sound:                      # the computer's clock was set back
                self._last_sound = now
            missing = now - self._last_sound
            if missing < (1 / 60 if self._gap else self.GAP_S):
                return
            if not self._gap and self.simulate_delay > 0:
                self.delay_buffer.fill(0.0)                 # or its old music would come out when the card is back
            self._gap = True
            m = min(self.ring_size, int(missing * self.sample_rate))
            first = min(m, self.ring_size - self._audio_write_pos)
            self.audio_data[self._audio_write_pos:self._audio_write_pos + first] = 0.0
            self.audio_data[:m - first] = 0.0
            self._audio_write_pos = (self._audio_write_pos + m) % self.ring_size
            self._total_written += m
            self._last_sound = self._newest_sample_time = now

    def _copy_window(self, end: int, out: np.ndarray) -> None:
        """Copy the buffer_size samples ending at sample position `end` into `out` (zeros before the stream started)."""
        start = end - self.buffer_size
        if start < 0:
            out[:-end if end > 0 else None].fill(0.0)
            if end > 0:
                out[-end:] = self.audio_data[:end]
            return
        a = start % self.ring_size
        if a + self.buffer_size <= self.ring_size:
            out[:] = self.audio_data[a:a + self.buffer_size]
        else:
            first = self.ring_size - a
            out[:first] = self.audio_data[a:]
            out[first:] = self.audio_data[:self.buffer_size - first]

    def step_analyzer(self) -> int:
        """
        Advance the analyzer by the audio received: one tick (spectrum + listener.update at 1/60 s) per
        hop_samples of new audio. Returns the number of ticks made.

        The analyzer counts time in ticks of 1/60 s, so it must get exactly 60 per second of music whatever the
        pace of this task or of the display loop. A task that comes late makes several ticks at once; one that
        comes very late skips the audio it missed.
        """
        self._fill_gap()
        self.listener.audio_lost = self._gap
        hop = self.hop_samples
        with self.audio_lock:
            total = self._total_written
            newest_sample_time = self._newest_sample_time
            if newest_sample_time is None:
                return 0
            if (total - self._processed) // hop > self.MAX_BACKLOG_TICKS:
                self._processed = total - 2 * hop
            ticks = min(self.MAX_TICKS_PER_CALL, (total - self._processed) // hop)
            for k in range(ticks):
                self._processed += hop
                self._window_ends[k] = self._processed
                self._copy_window(self._processed, self._windows[k])

        if ticks == 0:
            return 0
        # Age of the centre of each window: time since the newest sample was captured, plus the samples
        # received after the window's end, plus half the Hanning window.
        age_of_newest = time.time() - newest_sample_time
        half_window = (self.buffer_size / 2.0) / self.sample_rate
        for k in range(ticks):
            behind = (total - self._window_ends[k]) / self.sample_rate
            self.listener.dynamic_audio_latency = age_of_newest + behind + half_window
            self.listener.process_raw_audio(self._windows[k])
            self.listener.update(fixed_dt=1.0 / 60.0)
        return ticks

    async def listen(self):
        self.step_analyzer()
        logger.debug(f"(Local_mic) Bands: {list(self.listener.fft_band_values)}")
