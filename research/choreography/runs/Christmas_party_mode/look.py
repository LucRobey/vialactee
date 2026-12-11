"""Stills of every Christmas mode, to check by eye. Writes research/choreography/output/christmas_<n>.png.

    PYTHONPATH=. research/analyzer_trials/.venv/Scripts/python.exe research/choreography/runs/Christmas_party_mode/look.py
"""
from pathlib import Path

from research.choreography import pictures
from research.tests.test_choreography_candidate_christmas import LAYOUT, draw

SHOTS = {"Santa_train_mode": (2, 4, 8), "Santa_sleigh_mode": (2, 19.5, 26), "Grinch_mode": (10, 17.3, 22),
         "Snowball_fight_mode": (4, 8.4, 14), "Snow_globe_mode": (6, 18, 21), "Christmas_trees_mode": (2, 13, 18.9),
         "Fireplace_mode": (2, 3, 5), "Northern_lights_mode": (3, 5.7, 14), "Advent_calendar_mode": (2, 5, 10)}
out = Path("research/choreography/output")
names = list(SHOTS)
for page in range(3):
    frames, instants = None, []
    import numpy as np
    for name in names[3 * page:3 * page + 3]:
        f, _ = draw(name, max(SHOTS[name]) + 0.5, fps=30.0)
        for s in SHOTS[name]:
            instants.append((f"{name} {s} s", 0 if frames is None else len(frames)))
            one = f[int(s * 30)][None]
            frames = one if frames is None else np.concatenate([frames, one])
    pictures.contact_sheet(frames, LAYOUT, instants, out / f"christmas_{page}.png", "Christmas modes")
