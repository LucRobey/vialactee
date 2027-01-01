"""The Guide of the full app (app/pages/guide.js) speaks only of what the app really has."""
import re
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
GUIDE = (APP / "pages" / "guide.js").read_text(encoding="utf-8")
TEXTS = GUIDE.split("/** The text, with the names")[0].split("const SECTIONS", 1)[1]
OTHERS = "\n".join(file.read_text(encoding="utf-8") for file in [APP / "index.html", *APP.rglob("*.js")] if file.name != "guide.js")


@pytest.mark.parametrize("name", sorted(set(re.findall(r"\*\*(.+?)\*\*", TEXTS))))
def test_every_button_that_it_names_is_in_the_app(name):
    name = re.escape(name)
    shown = rf"""[>'"`]\s*{name}|[{{,]\s*{name}:"""      # a text of the page, or the name of a choice
    assert re.search(shown, OTHERS), f"no button or title is called {name}"


def test_every_link_leads_to_a_page():
    pages = {"chandelier", "scenes", "live", "builder", "music", "devices"} | {f"builder/{tab}" for tab in ("combinations", "effects", "transitions", "colors")}
    linked = re.findall(r"', '([a-z/]+)'(?:, '(?:deep|Go to [^']+)')?\]", TEXTS)
    assert len(linked) > 40 and set(linked) <= pages
    assert pages <= set(linked)


def test_nothing_that_was_only_in_the_drawing_is_promised():
    for word in ("Freeze", "Autopilot", "SUB", "Timeline", "Touch", "Resync", "Colors tonight", "Color Filter", "Layer", "this browser"):
        assert word not in TEXTS, word
