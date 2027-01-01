"""Plays the agreed test of part 3 of the full app: the decks and the Cue List (about 2 minutes, silent).

    python tools/desk_trial.py

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the
project. This program sends the messages of the page:

1. Deck B is prepared while Deck A plays: the strips show Deck A only, until the fade.
2. Five cues run in the right order and on time.
3. Clicking a scene pauses the list, and Resume continues it.
4. Closing the page does not stop the evening.
5. The engine is stopped by force twice: the same cue comes back, with its time left.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import app_trial
import rehearsal

ON_TIME_S = 0.5
DURATIONS = (5, 7, 4, 6, 5)


class Desk(app_trial.Page):
    def act(self, action, **payload):
        answer = json.loads(self.ask("/app/engine/do", {"action": action, "payload": payload})[1])["result"]
        assert answer["applied"], f"{action}: {answer.get('message')}"
        return answer

    def desk(self):
        state = self.engine()
        return state and state["desk"]

    def cues(self):
        return self.desk()["cues"]

    def wait_for(self, good, seconds):
        """The moment when `good(desk)` is true, or None."""
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            desk = self.desk()
            if desk and good(desk):
                return time.perf_counter()
            time.sleep(0.05)
        return None


def alike(page, strips):
    """How much the strips look like Deck A and like Deck B now (1: the same picture), and what the
    strips show of the light that is on one deck only: [only on Deck A, only on Deck B], from 0 to 1."""
    both = np.frombuffer(page.ask("/app/engine/pictures")[1], dtype=np.uint8).reshape(2, -1).astype(float)
    time.sleep(0.15)
    shown = np.array([np.frombuffer(p, dtype=np.uint8) for _, p in list(strips.seen)[-25:]], dtype=float)
    lengths = np.linalg.norm(shown, axis=1) + 1e-9
    near = np.array([shown @ deck / lengths / (np.linalg.norm(deck) + 1e-9) for deck in both])
    picture = shown[near.max(axis=0).argmax()]
    alone = [both[1 - i] == 0 for i in (0, 1)]
    return near.max(axis=1), [float(picture[only].sum() / (both[i][only].sum() + 1)) for i, only in enumerate(alone)]


def trial(play, folder, checks):
    def check(passed, name, measured):
        checks.append(bool(passed))
        print(f"  {'pass' if passed else 'FAIL'}  {name}: {measured}", flush=True)

    settings = json.loads((folder / "config" / "light_guard.json").read_text(encoding="utf-8"))
    pin = json.loads((folder / "config" / "page_pin.json").read_text(encoding="utf-8"))["pin"]
    page = Desk(settings["page_port"], pin)
    names = page.engine()["places"]

    # 1. Deck B is prepared, then comes in
    page.act("deck_play", scene="Metronome Pillars")
    time.sleep(4)
    before = page.desk()
    live = before["live"]
    other = "BA"["AB".index(live)]
    looks, prepared = [], [name for name in names if name != "Metronome Pillars"]
    for name in prepared:
        if page.desk()["decks"][other]["scene"] == name:
            page.act("deck_new_look", deck=other)
        else:
            page.act("deck_load", deck=other, scene=name)
        for _ in range(5):
            both, alone = alike(page, play.nebula)
            looks.append((both["AB".index(live)], alone["AB".index(other)]))
    after = page.desk()
    # When a scene flashes, the flash limit holds the strips back and the nearest picture is of another
    # moment: that look says nothing about a leak.
    exact = [b for a, b in looks if a > 0.99]
    same, leak = len(exact) / len(looks), max(exact, default=1.0)
    check(after["live"] == live and after["position"] == before["position"]
          and after["decks"][live] == before["decks"][live] and same >= 0.2 and leak < 0.01,
          f"Deck {other} prepared {len(prepared)} times",
          f"the strips show the very picture of Deck {live} in {len(exact)} of {len(looks)} looks, "
          f"and at most {leak:.2%} of Deck {other}")
    page.act("desk_set", fade="smooth", time=2)
    page.act("deck_fade", deck=other)
    done = page.wait_for(lambda desk: desk["live"] == other and not desk["fading"], 6)
    pictures = max(alike(page, play.nebula)[0]["AB".index(other)] for _ in range(5))
    check(done and pictures > 0.98, "Then the fade", f"the strips show Deck {other} (alike {pictures:.3f})")

    # 2. five cues
    scenes = [names[i % len(names)] for i in range(5)]
    saved = page.act("cue_list_save", list={"name": "Evening", "loop": True, "cues": [
        {"scene": f"place:{name}", "duration": seconds, "fade": "smooth", "time": 1}
        for name, seconds in zip(scenes, DURATIONS)]})["list"]
    ids = [cue["id"] for cue in saved["cues"]]
    page.act("cue_run", list=saved["id"])
    begin = time.perf_counter()
    late, order, due = [], [], 0.0
    for i, seconds in enumerate(DURATIONS):
        moment = page.wait_for(lambda desk: desk["cues"]["cue"] == ids[i], seconds + 10)
        desk = page.desk()
        order.append(desk["cues"]["scene"] if moment else None)
        late.append((moment or 1e9) - begin - due)
        due += seconds
    check(order == scenes and max(map(abs, late)) < ON_TIME_S, "Five cues",
          f"in order, at most {max(map(abs, late)):.2f} s off after {due - DURATIONS[-1]:.0f} s")
    again = page.wait_for(lambda desk: desk["cues"]["cue"] == ids[0], 15)
    check(again and abs(again - begin - due) < ON_TIME_S, "The loop starts again",
          f"{(again or 1e9) - begin - due:.2f} s off after {due:.0f} s")

    # 3. a scene is clicked
    page.wait_for(lambda desk: desk["cues"]["cue"] == ids[1], 15)
    time.sleep(2)
    page.act("deck_play", scene=names[-1])
    paused = page.cues()
    time.sleep(8)
    still = page.desk()
    stage = still["decks"][still["live"]]["scene"]
    check(paused["paused"] and still["cues"]["paused"] and still["cues"]["left"] == paused["left"]
          and still["cues"]["cue"] == ids[1] and stage == names[-1], "A scene is clicked",
          f"{stage} plays, the list waits at cue {still['cues']['number']}, {paused['left']} s left")
    page.act("cue_run")
    resumed = time.perf_counter()
    moment = page.wait_for(lambda desk: desk["cues"]["cue"] == ids[2], 15)
    off = (moment or 1e9) - resumed - paused["left"]
    check(moment and abs(off) < ON_TIME_S, "Resume", f"cue 2 finished its time, {off:.2f} s off, then cue 3")

    # 4. no page at all
    time.sleep(sum(DURATIONS) + 2)      # 2 s later: in the middle of a cue
    cues = page.cues()
    check(cues["running"] and cues["number"] == 3, "The page is closed for one whole list",
          f"{sum(DURATIONS)} s later the list runs, at cue {cues['number']} again")

    # 5. stopped by force
    listed = page.act("cue_lists")["lists"][0]
    for cue in listed["cues"]:
        cue["duration"] = 600
    page.act("cue_list_save", list=listed)
    page.act("cue_run", list=saved["id"], cue=ids[3])
    time.sleep(8)
    for number in (1, 2):
        before, since, stopped = page.cues(), time.perf_counter(), rehearsal.app_programs()
        rehearsal.kill(stopped)
        play.show_is_back(since, 30)
        while time.perf_counter() < since + 30 and (
                set(stopped) & set(rehearsal.app_programs()) or page.engine() is None):
            time.sleep(0.1)
        back, desk = time.perf_counter() - since, page.desk()
        cues = desk["cues"]
        lost = before["left"] - cues["left"]
        check(stopped and back < app_trial.BACK_S and cues["running"] and cues["cue"] == ids[3]
              and desk["decks"][desk["live"]]["scene"] == scenes[3] and -6 < lost < 15,
              f"Engine stopped by force, {number}",
              f"back in {back:.1f} s on cue {cues['number']}, {cues['scene']}, {cues['left']:.0f} s left ({before['left']:.0f} before)")
        time.sleep(8)


def main():
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    rehearsal.Nebula = app_trial.Strips
    checks = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        folder, orders = Path(place) / "project", Path(place) / "orders"
        settings = rehearsal.copy_project(folder, orders)
        rehearsal.write_songs(orders, 5)
        play = rehearsal.Rehearsal(folder, orders, settings)
        try:
            play.start()
            trial(play, folder, checks)
        finally:
            play.show.stop()
            play.nebula.close()
    print(f"\n{sum(checks)} of {len(checks)} checks passed.")
    sys.exit(0 if checks and all(checks) else 1)


if __name__ == "__main__":
    main()
