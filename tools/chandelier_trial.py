"""Plays the agreed test of part 5 of the full app, without lamps and without sound (about 5 minutes).

    python tools/chandelier_trial.py

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the
project. This program sends the same messages as the Chandelier page:

1. It draws the LED strip of the NEBULA test, then an invented chandelier of 6 strips, wired both ways.
2. On each one: "Show it on the lamps" lights the right LEDs of the right output, every effect plays on
   every strip without an error, and the strips show what Preview Output shows.
3. It opens the living room again: its strips, its lamps and its effects are the ones of before.

`--quick` plays 6 effects on each chandelier instead of all (about 1 minute).
"""
import argparse
import collections
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app_trial
import rehearsal
from light_guard.full_app import strip_places

BACK_S = 15.0
PLAYS_WITHIN_S = 10.0
NEBULA_STRIP = [{"id": "strip", "lamps": 60, "x": 0, "y": 0, "angle": 0, "output": 1}]
SIX_STRIPS = [
    {"id": "pole", "lamps": 100, "x": 100, "y": 0, "angle": 270, "output": 1},      # wired from the top
    {"id": "low", "lamps": 60, "x": 100, "y": 100, "angle": 180, "output": 1},      # wired from the right
    {"id": "top", "lamps": 90, "x": 40, "y": 0, "angle": 0, "output": 1},
    {"id": "arm", "lamps": 50, "x": 200, "y": 80, "angle": 135, "output": 2},
    {"id": "tube", "lamps": 700, "x": 220, "y": 10, "angle": 270, "output": 2},     # more than before on this output
    {"id": "small", "lamps": 9, "x": 220, "y": 80, "angle": 0, "output": 2}]
QUICK = ("Bar Clock", "Mosaic", "Rainbow", "Stalagmites", "Tableaux", "Flip-Flop")


class Strips(rehearsal.Nebula):
    """The strips as the Sound and lamps page says they are connected."""

    table = []

    def __init__(self, brightest):
        self.seen = collections.deque(maxlen=200)
        rehearsal.UNIVERSES = tuple(range(13))          # 6 on each output, counted from 0 or from 1
        super().__init__(brightest)
        rehearsal.UNIVERSES = (10,)                     # the last message of each picture

    def _look(self, now):
        super()._look(now)
        self.seen.append((now, self._picture_now()))

    def _picture_now(self):
        shown = {number: universe.shown for number, universe in self.controller._universes.items()}
        return b"".join(b"".join(bytes(shown[n][:510]).ljust(510, b"\0") for n in range(line["first"], line["last"] + 1)
                                 )[:line["lamps"] * 3] for line in self.table)

    def showed(self, picture, moment):
        return any(p == picture and abs(at - moment) < app_trial.SAME_MOMENT_S for at, p in list(self.seen))

    def connect(self, table):
        self.table = table
        rehearsal.UNIVERSES = (table[-1]["last"],)
        self.seen.clear()

    def outputs(self):
        with self._lock:
            picture = self._picture_now()
        found, start = {}, 0
        for line in self.table:
            found[line["output"]] = [tuple(picture[i:i + 3]) for i in range(start, start + line["lamps"] * 3, 3)]
            start += line["lamps"] * 3
        return found


class Trial:
    def __init__(self, play, folder, effects):
        self.play, self.folder, self.effects = play, folder, effects
        self.checks = []
        settings = json.loads((folder / "config" / "light_guard.json").read_text(encoding="utf-8"))
        pin = json.loads((folder / "config" / "page_pin.json").read_text(encoding="utf-8"))["pin"]
        self.page = app_trial.Page(settings["page_port"], pin)

    def check(self, passed, name, measured):
        self.checks.append(bool(passed))
        print(f"  {'pass' if passed else 'FAIL'}  {name}: {measured}", flush=True)

    def act(self, action, **payload):
        code, content, _ = self.page.ask("/app/engine/do", {"action": action, "payload": payload})
        answer = json.loads(content)
        return answer.get("result", answer)

    def strips(self):
        return json.loads(self.page.ask("/app/strips")[1])

    def patch(self):
        return json.loads(self.page.ask("/patch/state")[1])

    def wait_for_chandelier(self, profile, strips):
        """Seconds until the engine plays on these strips again, and Light Guard with it."""
        since = time.perf_counter()
        time.sleep(0.6)         # the old engine still answers for a moment
        while time.perf_counter() < since + BACK_S:
            state = self.page.engine()
            if state and state["chandelier"] == profile and [s["id"] for s in self.strips()] == [s["id"] for s in strips] \
                    and self.act("chandelier").get("id") == profile and self.guard()["playing"]:
                self.play.nebula.connect(self.patch()["table"])
                return time.perf_counter() - since
            time.sleep(0.1)
        return None

    def guard(self):
        return json.loads(self.page.ask("/state")[1])

    def draw(self, name, strips):
        """Make a chandelier and draw it, as the page does."""
        made = self.act("chandelier_new", name=name)
        profile = [one for one in self.act("chandelier")["list"] if one["name"] == name]
        self.check(made.get("applied") and profile, f"{name}: made", made.get("message", "yes"))
        profile = profile[0]["id"]
        self.wait_for_chandelier(profile, [{"id": "strip 1"}])
        drawing = self.act("chandelier")["chandelier"]
        drawing["strips"] = strips
        drawing["zones"] = [{"id": "z1", "name": "First", "color": "#22b8e6", "start": True, "strips": [strips[0]["id"]]}]
        done = self.act("chandelier_save", id=profile, chandelier=drawing)
        back = self.wait_for_chandelier(profile, strips)
        self.check(done.get("applied") and back, f"{name}: drawn", f"{len(strips)} strips, the show is back in {back or 99:.1f} s")
        lamps = [sum(s["lamps"] for s in strips if s["output"] == line["output"]) for line in self.play.nebula.table]
        self.check([line["lamps"] for line in self.play.nebula.table] == lamps, f"{name}: the patch followed", lamps)

    def right_places(self, name, strips):
        wrong, first = [], {}
        for strip in strips:
            start = first.get(strip["output"], 0)
            first[strip["output"]] = start + strip["lamps"]
            why_not = json.loads(self.page.ask("/app/show", {"strip": strip["id"]})[1])["why_not"]
            time.sleep(0.6)
            seen = self.play.nebula.outputs()
            lit = {(output, i) for output, lamps in seen.items() for i, lamp in enumerate(lamps) if any(lamp)}
            wanted = {(strip["output"], i) for i in range(start, start + strip["lamps"])}
            ends = seen[strip["output"]][start], seen[strip["output"]][start + strip["lamps"] - 1]
            green_red = ends[0][1] > ends[0][0] == ends[0][2] == 0 and ends[1][0] > ends[1][1] == ends[1][2] == 0
            if why_not or lit != wanted or not green_red:
                wrong.append(strip["id"])
        self.check(not wrong, f"{name}: each strip lights at its place", ", ".join(wrong) or f"{len(strips)} strips")
        time.sleep(6.5)         # the last one goes out by itself

    def play_effects(self, name, strips):
        wrong, slowest, same, looked = [], 0.0, 0, 0
        places = strip_order(self.strips())
        for effect in self.effects:
            since = time.perf_counter()
            why_not = self.page.do({"place": effect})["why_not"]
            lit, right = set(), False
            while time.perf_counter() < since + PLAYS_WITHIN_S:
                playing = self.page.engine()["playing"]
                right = right or [p["effect"] for p in playing] == [effect] and len(playing[0]["strips"]) == len(strips)
                picture, moment = self.page.ask("/app/picture")[1], time.perf_counter()
                if right:
                    lit |= {strip for strip, (start, stop) in places.items() if any(picture[start * 3:stop * 3])}
                    time.sleep(0.07)
                    looked += 1
                    same += self.play.nebula.showed(picture, moment)
                    if len(lit) == len(strips):
                        break
                time.sleep(0.05)
            slowest = max(slowest, time.perf_counter() - since)
            if why_not or not right or not lit:
                wrong.append(f"{effect} ({why_not or ('dark' if right else 'did not come')})")
        broken = self.page.engine()["broken"]
        self.check(not wrong and not broken, f"{name}: {len(self.effects)} effects",
                   "; ".join(wrong) or broken or f"no error, the slowest came in {slowest:.1f} s")
        self.check(looked and same >= looked * 0.95, f"{name}: Preview Output is what the strips show", f"{same} of {looked} pictures")

    def run(self):
        done = json.loads(self.page.ask("/patch/do", {"action": "keep", "patch": {
            "controller": "nebula", "controller_ip": "127.0.0.2", "led": "ws2812b", "lamps": [785, 519],
            "colour_order": "RGB", "numbering": 0, "universes": None}})[1])
        before = self.strips(), self.patch()["table"]
        self.play.nebula.connect(before[1])
        self.check(not done["why_not"], "The living room is connected", before[1])
        for name, strips in (("NEBULA strip", NEBULA_STRIP), ("6 invented strips", SIX_STRIPS)):
            self.draw(name, strips)
            self.right_places(name, strips)
            self.play_effects(name, strips)
        self.act("chandelier_open", id="full")
        self.wait_for_chandelier("full", before[0])
        after = self.strips(), self.patch()["table"]
        self.check(after == before == (strip_places("full"), after[1]), "The living room is as before", "same places, same lamps")
        self.play_effects("The living room", before[0])


def strip_order(strips):
    places, start = {}, 0
    for strip in strips:
        places[strip["id"]] = start, start + strip["lamps"]
        start += strip["lamps"]
    return places


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true", help="6 effects instead of all")
    chosen = parser.parse_args()
    rehearsal.Nebula = Strips
    checks = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        folder, orders = Path(place) / "project", Path(place) / "orders"
        settings = rehearsal.copy_project(folder, orders)
        modes = json.loads((folder / "config" / "modes.json").read_text(encoding="utf-8"))
        effects = [mode["name"] for kind in ("standard_modes", "global_modes") for mode in modes[kind]]
        effects = [name for name in effects if not chosen.quick or name in QUICK]
        # One Storage Place for each effect, to call them one by one.
        (folder / "config" / "storage_places.json").write_text(json.dumps({"places": [
            {"name": name, "layers": [{"group": "all", "effect": name}]} for name in effects]}), encoding="utf-8")
        rehearsal.write_songs(orders, 5)
        play = rehearsal.Rehearsal(folder, orders, settings)
        try:
            play.start()
            trial = Trial(play, folder, effects)
            checks = trial.checks
            trial.run()
        except KeyboardInterrupt:
            pass
        finally:
            play.show.stop()
            play.nebula.close()
    print(f"\n{sum(checks)} of {len(checks)} checks passed.")
    sys.exit(0 if checks and all(checks) else 1)


if __name__ == "__main__":
    main()
