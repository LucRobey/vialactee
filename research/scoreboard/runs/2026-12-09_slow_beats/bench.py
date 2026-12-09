import sys, time, json
import numpy as np
sys.path.insert(0, ".")
from music.api import Listener
from music.MultiBandOnsetAudioAnalyzer import MultiBandOnsetAudioAnalyzer
from research.experiments.models.HalfBeatAudioAnalyzer import HalfBeatAudioAnalyzer
from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
from tools.listener_config import build_listener_infos
T = json.load(open("research/analyzer_trials/tracks.json", encoding="utf-8"))
t = [x for x in T["tracks"] if x["id"] == "03"][0]
mono = load_audio_mono("research/analyzer_trials/" + "/".join([T["audio_dir"], t["file"]]) if False else str(__import__("pathlib").Path(T["audio_dir"]) / t["file"]))
n = min(len(mono) // HOP, 60 * 90)
for rep in range(2):
    for cls in (MultiBandOnsetAudioAnalyzer, HalfBeatAudioAnalyzer):
        with OfflineClock() as clock:
            L = Listener(build_listener_infos(), analyzer_class=cls)
            L.dynamic_audio_latency = 0.0
            t0 = time.perf_counter()
            for k in range(n):
                step_listener(L, mono, k * HOP, clock)
            dt = time.perf_counter() - t0
        print(f"{cls.__name__:32s} {1000 * dt / n:.3f} ms per step")
