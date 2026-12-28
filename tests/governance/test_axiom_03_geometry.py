"""
tests/governance/test_axiom_03_geometry.py
Enforces AXIOM-03: Any Chandelier, Described in Its File, Wired Either Way
- One reader of the drawings: config/chandeliers.py
- The two chandeliers that come with the app keep their strips and their LEDs
- No effect names a strip
- The LEDs of a strip are turned over in one place
"""
import re
from pathlib import Path

import pytest

from config import chandeliers

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ("config", "connectors", "core", "hardware", "light_guard", "modes", "mood", "transitions", "utils")


def engine_files():
    return [file for folder in ENGINE for file in (ROOT / folder).rglob("*.py")
            if file.name != "fakes.py"]


@pytest.mark.parametrize("profile, outputs, strips", [("full", [785, 519], 11), ("small", [249], 3)])
def test_the_chandeliers_that_come_with_the_app(profile, outputs, strips):
    layout = chandeliers.original(profile)
    assert chandeliers.outputs_of(layout) == outputs
    found = [strip for _, strip in chandeliers.strips_of(layout)]
    assert len(found) == strips
    assert not any(strip.get("flip") for strip in found)
    assert all(strip["step"]["y"] == -1 for strip in found if strip["orientation"] == "vertical")


def test_one_reader_of_the_drawings():
    readers = [file.relative_to(ROOT).as_posix() for file in engine_files()
               if re.search(r"segments_(full|small|\{)", file.read_text(encoding="utf-8"))]
    assert readers == ["config/chandeliers.py"]


def test_no_effect_names_a_strip():
    for folder in ("modes", "utils"):
        for file in (ROOT / folder).glob("*.py"):
            named = re.findall(r"[\"'](?:v[1-4]|h[0-3][0-2]|s[1-3])[\"']", file.read_text(encoding="utf-8"))
            assert not named, f"{file.name} is written for one chandelier: {named}"


def test_the_leds_are_turned_over_in_one_place():
    users = [file.relative_to(ROOT).as_posix() for file in engine_files()
             if re.search(r"[\"']flip[\"']", file.read_text(encoding="utf-8"))]
    assert sorted(users) == ["config/chandeliers.py", "core/ChandelierSegments.py", "utils/room.py"]
