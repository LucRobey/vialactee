"""Plays the agreed test of the Scene Builder on the real programs, without lamps and without sound (about 2 minutes).

    python tools/scene_trial.py

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the
project. This program sends what the page sends:

1. A scene is built, saved and put on stage. For one minute, only its effects play and its lock does not move.
2. A scene that is not on stage is changed: the lights do not follow. The one on stage is changed: they do.
3. The engine is stopped by force: in 10 seconds the scene is back on stage, and everything saved is identical.

The simulated hour is in tests/test_scenes.py. `--only-keep` leaves everything open, to try the page by hand.
"""
import json
import sys
import time

import app_trial
import rehearsal

STANDING = "orientation:vertical"
WATCH_S = 60


def ask(page, action, **payload):
    return json.loads(page.ask("/app/engine/do", {"action": action, "payload": payload})[1])["result"]


def saved(page):
    book = ask(page, "scene_book")
    return {key: book[key] for key in ("scenes", "combinations", "color_lists")}


def effects_on(state, strips):
    return {p["effect"] for p in state["playing"] if strips & set(p["strips"])}


def trial(play, folder, checks):
    def check(passed, name, measured):
        checks.append(bool(passed))
        print(f"  {'pass' if passed else 'FAIL'}  {name}: {measured}", flush=True)

    settings = json.loads((folder / "config" / "light_guard.json").read_text(encoding="utf-8"))
    pin = json.loads((folder / "config" / "page_pin.json").read_text(encoding="utf-8"))["pin"]
    page = app_trial.Page(settings["page_port"], pin)
    book = ask(page, "scene_book")
    standing = set(next(g["strips"] for g in book["groups"] if g["id"] == STANDING))
    others = {s["id"] for s in book["strips"]} - standing

    colors = ask(page, "color_list_save", item={"name": "Trial", "colors": ["#00f0ff", "#ff0080", "#3c00b4", "#0064ff"]})["item"]
    rules = ask(page, "combination_save", item={"name": "Trial", "kind": "rules", "twice": "rarely"})["item"]
    allowed = {"Rainbow": "often", "Middle Bar": "normal", "Shining Stars": "rarely"}
    answer = ask(page, "scene_save", item={
        "name": "Trial scene", "every": 5, "strip_effects": allowed, "combinations": [rules["id"]], "colors": [colors["id"]],
        "zones": [{"group": STANDING, "lock": "Power Bar"}, {"group": "tier:canopy"}]})
    scene = answer["item"]
    check(answer["applied"], "The scene is saved", scene["id"])
    other = ask(page, "scene_save", item={"name": "Other scene", "strip_effects": {"Extending Waves": "normal"}})["item"]

    ask(page, "scene_play", id=scene["id"])
    time.sleep(6)       # the change waits for a beat, then fades
    looks, wrong, end = [], set(), time.monotonic() + WATCH_S
    while time.monotonic() < end:
        state = page.engine()
        wrong |= effects_on(state, standing) - {"Power Bar"} | effects_on(state, others) - set(allowed)
        if not looks or looks[-1] != state["playing"]:
            looks.append(state["playing"])
        time.sleep(0.2)
    check(state["scene"] == scene["id"] and not wrong, f"{WATCH_S} s of this scene", f"wrong effects: {sorted(wrong) or 'none'}")
    check(len(looks) >= 5, "The look changes", f"{len(looks)} looks")

    ask(page, "scene_save", item={**other, "strip_effects": {"Metronome": "often"}})
    time.sleep(4)
    seen = effects_on(page.engine(), others | standing)
    check("Metronome" not in seen, "A change in another scene", "the lights do not follow")
    ask(page, "scene_save", item={**scene, "zones": [{"group": STANDING, "lock": "Metronome"}, {"group": "tier:canopy"}]})
    time.sleep(6)
    seen = effects_on(page.engine(), standing)
    check(seen == {"Metronome"}, "A change in the scene on stage", f"the locked zone plays {', '.join(sorted(seen))}")
    refused = ask(page, "scene_delete", id=scene["id"])
    check(not refused["applied"], "Delete the scene on stage", refused.get("message"))

    before, since, stopped = saved(page), time.perf_counter(), rehearsal.app_programs()
    rehearsal.kill(stopped)
    play.show_is_back(since, 30)
    while time.perf_counter() < since + 30 and (
            set(stopped) & set(rehearsal.app_programs()) or page.engine() is None):
        time.sleep(0.1)
    back, state = time.perf_counter() - since, page.engine() or {}
    check(stopped and back <= app_trial.BACK_S and state.get("scene") == scene["id"], "Engine stopped by force",
          f"back in {back:.1f} s on {state.get('place')}")
    check(saved(page) == before, "After the restart", "scenes, combinations and colors are identical")
    time.sleep(8)
    seen = effects_on(page.engine(), standing)
    check(seen == {"Metronome"}, "The lock after the restart", ", ".join(sorted(seen)))


if __name__ == "__main__":
    app_trial.trial = trial
    sys.exit(app_trial.main())
