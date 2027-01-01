"""The maps of the page Create have a film and a sentence for each effect and each transition (app/film.js, app/looks.js)."""
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from transitions.api import transition_places

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
MODES = json.loads((ROOT / "config" / "modes.json").read_text(encoding="utf-8"))
NAMES = {"effects": [m["name"] for kind in ("standard_modes", "global_modes") for m in MODES[kind]],
         "transitions": list(transition_places())}


@pytest.mark.parametrize("kind", NAMES)
def test_each_one_has_a_film(kind):
    text = (APP / "films" / "films.js").read_text(encoding="utf-8")
    points = json.loads(re.search(r"POINTS = (.*);", text)[1])
    frames, names = re.search(kind.upper() + r" = \{frames: (\d+), names: (.*)\};", text).groups()
    assert set(json.loads(names)) == set(NAMES[kind]), "run python tools/make_films.py"
    assert Image.open(APP / "films" / f"{kind}.png").size == (len(points), int(frames) * len(NAMES[kind]))


@pytest.mark.parametrize("kind", NAMES)
def test_each_one_has_a_sentence(kind):
    text = (APP / "looks.js").read_text(encoding="utf-8").split(f"export const {kind.upper()} = ")[1].split("};")[0]
    told = {quoted or plain for quoted, plain in re.findall(r'^  (?:"([^"]+)"|(\w+)): "', text, re.M)}
    assert told == set(NAMES[kind])
