from config import chandeliers


class Configurations_manager:
    """The place of each LED, by segment name. One reading of the layout is shared by all the segments."""

    # {name: coords} of the last layout read, with the dates of its files
    _COORDS_CACHE = {}

    def __init__(self, infos=None):
        self.infos = infos
        self._segment_coords_by_name = None

    def _load_segments_locations(self):
        infos = self.infos if isinstance(self.infos, dict) else None
        cache_key = chandeliers.stamp(infos)
        cached = Configurations_manager._COORDS_CACHE.get(cache_key)
        if cached is None:
            layout = chandeliers.load_layout(infos)
            cached = {strip["name"]: chandeliers.path_of(strip) for _, strip in chandeliers.strips_of(layout)}
            Configurations_manager._COORDS_CACHE.clear()  # keep only the latest layout
            Configurations_manager._COORDS_CACHE[cache_key] = cached
        return cached

    def get_segment_coordinates(self, segment_name):
        if self._segment_coords_by_name is None:
            self._segment_coords_by_name = self._load_segments_locations()
        return self._segment_coords_by_name.get(segment_name)


DEFAULT_AUDIO_PRESET = "mic"     # live sound, no delay; "spotify", "spotify_aux" and "aux" delay the music by 5 s


def resolve_audio_config(infos: dict, plays_file: bool = False) -> dict:
    """
    Intelligently resolves audio devices (input, output) and fakeDelay
    based on infos['audio_preset'].
    Live sound, no delay: 'mic' (the default), 'live_computer', 'live_aux', 'live_usb'.
    The music delayed by 5 s, so the lights know what is coming: 'spotify', 'spotify_aux', 'aux'.
    'custom' keeps the values of the file.
    `plays_file`: the program plays a song itself, so it is heard from this computer's output, with that output's delay.
    """
    if not isinstance(infos, dict):
        return infos

    preset = str(infos.get("audio_preset", DEFAULT_AUDIO_PRESET)).lower().strip()
    if plays_file and preset in ("mic", "live_aux", "live_usb"):
        preset = "live_computer"
    infos["live_input"] = preset[5:] if preset.startswith("live_") else None     # computer, aux, usb
    if preset == "custom":
        return infos
    if preset in ("spotify", "spotify_aux", "aux"):
        infos["fakeDelay"] = 5.0        # kept even when the sound devices cannot be listed below

    import logging
    logger = logging.getLogger("AudioConfig")

    try:
        import sounddevice as sd
        devices = sd.query_devices()
        default_in, default_out = sd.default.device
    except Exception as e:
        logger.warning(
            f"Unable to query sounddevice ({e}). Keeping raw audio config."
        )
        return infos

    def find_device(patterns, kind="input", exclude_patterns=None):
        exclude_patterns = [x.lower() for x in (exclude_patterns or [])]
        for idx, dev in enumerate(devices):
            name = dev["name"].lower()
            if any(ex in name for ex in exclude_patterns):
                continue
            is_valid_kind = (dev["max_input_channels"] > 0) if kind == "input" else (dev["max_output_channels"] > 0)
            if is_valid_kind and any(pat.lower() in name for pat in patterns):
                return idx, dev["name"]
        return None, None

    def windows_default_output():
        """The output Windows is set to use (e.g. a Bluetooth speaker), unless it is the virtual cable."""
        try:
            idx = int(default_out)
            dev = devices[idx]
        except (TypeError, ValueError, IndexError, KeyError):
            return None, None
        if idx < 0 or dev["max_output_channels"] <= 0:
            return None, None
        name = dev["name"]
        if any(ex in name.lower() for ex in ("cable", "vb-audio")):
            return None, None
        return idx, name

    if preset == "spotify":
        idx_in, name_in = find_device(["cable output", "vb-audio", "virtual audio cable", "virtual cable", "cable-a", "cable-b"], kind="input")
        idx_out, name_out = windows_default_output()
        if idx_out is None:
            idx_out, name_out = find_device(
                ["speakers", "haut-parleur"],
                kind="output",
                exclude_patterns=["cable", "vb-audio"]
            )
        if idx_in is not None:
            infos["input_device_id"] = idx_in
            infos["output_device_id"] = idx_out if idx_out is not None else default_out
            infos["fakeDelay"] = 5.0
            logger.info(f"[AudioPreset: spotify] In: '{name_in}' (idx={idx_in}), Out: '{name_out}' (idx={infos['output_device_id']}), fakeDelay=5.0s")
        else:
            logger.warning(
                "[AudioPreset: spotify] Virtual Cable not detected. "
                "Download VB-Audio Cable from https://vb-audio.com/Cable/ to capture Spotify with 5s delay. "
                f"Falling back to default input (idx={default_in})."
            )
            infos["input_device_id"] = default_in
            infos["output_device_id"] = idx_out if idx_out is not None else default_out
            infos["fakeDelay"] = 5.0

    elif preset == "spotify_aux":
        idx_in, name_in = find_device(["cable output", "vb-audio", "virtual audio cable", "virtual cable", "cable-a", "cable-b"], kind="input")
        idx_out, name_out = find_device(
            ["casque", "headphones", "headphone", "aux", "line out", "speakers 2"],
            kind="output",
            exclude_patterns=["cable", "vb-audio"]
        )
        if idx_out is None:
            idx_out, name_out = find_device(
                ["speakers", "haut-parleur"],
                kind="output",
                exclude_patterns=["cable", "vb-audio"]
            )
        if idx_in is not None:
            infos["input_device_id"] = idx_in
            infos["output_device_id"] = idx_out if idx_out is not None else default_out
            infos["fakeDelay"] = 5.0
            logger.info(f"[AudioPreset: spotify_aux] In: '{name_in}' (idx={idx_in}), Out: '{name_out}' (idx={infos['output_device_id']}), fakeDelay=5.0s")
        else:
            logger.warning(
                "[AudioPreset: spotify_aux] Virtual Cable not detected. "
                "Download VB-Audio Cable from https://vb-audio.com/Cable/ to use 5s anticipation mode."
            )
            infos["input_device_id"] = default_in
            infos["output_device_id"] = idx_out if idx_out is not None else default_out
            infos["fakeDelay"] = 5.0

    elif preset == "aux":
        idx_in, name_in = find_device(["line in", "entrée ligne", "line-in", "aux"], kind="input")
        if idx_in is None:
            idx_in = default_in
            name_in = devices[default_in]["name"] if default_in is not None and default_in >= 0 else "Default Mic"
        idx_out, name_out = windows_default_output()
        if idx_out is None:
            idx_out, name_out = find_device(
                ["speakers", "haut-parleur", "line out", "casque", "headphones"],
                kind="output",
                exclude_patterns=["cable", "vb-audio"]
            )
        infos["input_device_id"] = idx_in
        infos["output_device_id"] = idx_out if idx_out is not None else default_out
        infos["fakeDelay"] = 5.0
        logger.info(f"[AudioPreset: aux] In: '{name_in}' (idx={idx_in}), Out: '{name_out}' (idx={infos['output_device_id']}), fakeDelay=5.0s")

    elif preset == "mic":
        infos["input_device_id"] = default_in
        infos["output_device_id"] = None
        infos["fakeDelay"] = 0.0
        infos["audio_output_latency"] = 0.0     # the sound heard comes from the room, not from this computer
        mic_name = devices[default_in]["name"] if default_in is not None and default_in >= 0 else "Default Mic"
        logger.info(f"[AudioPreset: mic] Using default microphone '{mic_name}' (idx={default_in}), fakeDelay=0.0s")

    elif preset == "live_computer":
        # connectors/Computer_sound.py finds the output; it is kept here for output_latency_by_device.
        infos["input_device_id"] = None
        infos["output_device_id"] = default_out
        infos["fakeDelay"] = 0.0
        logger.info("[AudioPreset: live_computer] In: what this computer plays, fakeDelay=0.0s")

    elif preset in ("live_aux", "live_usb"):
        # connectors/Local_Microphone.py finds the input each time it opens it: an input plugged in again changes number.
        infos["input_device_id"] = None
        infos["output_device_id"] = None
        infos["fakeDelay"] = 0.0
        infos["audio_output_latency"] = 0.0     # the sound heard does not come from this computer
        logger.info(f"[AudioPreset: {preset}] In: '{infos.get('live_input_name') or preset[5:]}', fakeDelay=0.0s")

    else:
        logger.warning(f"Unknown audio_preset '{preset}'. Keeping raw configuration.")

    _apply_output_latency_by_device(infos, devices, logger)
    return infos


def find_live_input(devices, kind: str, wanted=None) -> int:
    """The number of the input for 'aux' or 'usb': the one named `wanted`, or the first that looks like it."""
    def first(patterns, exclude=()):
        for idx, dev in enumerate(devices):
            name = dev["name"].lower()
            if dev["max_input_channels"] > 0 and any(p in name for p in patterns) and not any(x in name for x in exclude):
                return idx
        return None

    line = ["line in", "line-in", "entrée ligne", "entrée de ligne", "aux"]
    if wanted:
        found = first([wanted.lower()[:28]])        # Windows cuts some names after 31 characters
    elif kind == "usb":
        found = first(["usb"], exclude=["cam"])
    else:
        found = first(line, exclude=["usb"])
        found = first(line) if found is None else found
    if found is None:
        inputs = ", ".join(sorted({dev["name"] for dev in devices if dev["max_input_channels"] > 0}))
        raise RuntimeError(f"No input named '{wanted or kind}'. Give a part of the right name with --live-name. Inputs: {inputs}")
    return found


def _apply_output_latency_by_device(infos: dict, devices, logger) -> None:
    """
    Sets 'audio_output_latency' from 'output_latency_by_device' when the chosen
    output's name contains one of its keys (case-insensitive), e.g.
    {"JBL": 0.2} for a Bluetooth speaker. Bluetooth delay is not reported by the
    driver, so it has to be given here; without a match the value is left as is.
    """
    table = infos.get("output_latency_by_device")
    idx = infos.get("output_device_id")
    if not isinstance(table, dict) or not table or idx is None:
        return
    try:
        name = devices[int(idx)]["name"]
    except (TypeError, ValueError, IndexError, KeyError):
        return
    for pattern, latency in table.items():
        if str(pattern).lower() in name.lower():
            infos["audio_output_latency"] = float(latency)
            logger.info(f"[AudioPreset] Output '{name}' matches '{pattern}': audio_output_latency={float(latency):.3f}s")
            return