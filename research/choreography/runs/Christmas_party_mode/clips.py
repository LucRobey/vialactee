"""Clips of the Christmas modes for the clip page, on September, hearing today's analyzer.

    PYTHONPATH=. research/analyzer_trials/.venv/Scripts/python.exe research/choreography/runs/Christmas_party_mode/clips.py
"""
import numpy as np

from research.choreography.build_clips import REPO, TRACKS, Passage, feeds_clip, load_mode
from research.choreography.layout import load_layout
from research.choreography.render import CLIP_FPS
from research.tests.test_choreography_candidate_christmas import NAMES
from tools.choreography_probe import load_audio_mono

path = REPO / TRACKS["audio_dir"] / "September.mp3"
mono, layout = load_audio_mono(str(path)), load_layout()
for name in NAMES:
    dur = 120.0 if name == "Christmas_party_mode" else 35.0
    p = Passage({"id": "september", "file": path.name, "group": None}, mono, layout, 10.0, dur, [],
                np.zeros(int(dur * CLIP_FPS), dtype=bool), 0.25, path)
    feeds_clip(p, name, load_mode(name), {"today": None}, errors=None)
