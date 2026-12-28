"""Plays the agreed test of part 1 of the full app, without lamps and without sound (about 2 minutes).

    python tools/app_trial.py

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the
project. This program does what the page does, with the same messages:

1. Nothing private is given without the PIN.
2. Each Storage Place starts, and only its effects play.
3. Preview Output is exactly a picture that the simulated strips showed at that moment.
4. Master and Blackout reach the strips.
5. The engine is stopped by force twice: the page is still there, and the show is back in 10 seconds.

`--keep` leaves everything open at the end, to try the page by hand.
"""
import argparse
import collections
import http.client
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rehearsal
from light_guard.full_app import strip_places

LAMPS = {1: 785, 7: 519}        # first universe of each output: its lamps
BACK_S = 10.0
SAME_MOMENT_S = 0.3


class Page:
    def __init__(self, port, pin):
        self._port = port
        self._cookie = ""
        self.refused = [self.ask(path)[0] for path in ("/app/picture", "/app/strips", "/app/engine/state")]
        self._cookie = self.ask("/pin", {"pin": pin})[2].split(";")[0]

    def ask(self, path, body=None):
        """(code, content, cookie)"""
        line = http.client.HTTPConnection("127.0.0.1", self._port, timeout=5)
        try:
            line.request("GET" if body is None else "POST", path, body and json.dumps(body),
                         {"Cookie": self._cookie, "Content-Type": "application/json"})
            answer = line.getresponse()
            return answer.status, answer.read(), answer.getheader("Set-Cookie") or ""
        finally:
            line.close()

    def do(self, wish):
        return json.loads(self.ask("/do", wish)[1])

    def engine(self):
        code, content, _ = self.ask("/app/engine/state")
        return json.loads(content) if code == 200 else None


class Strips(rehearsal.Nebula):
    """Also keeps the last pictures, in the order of the lamps of the app."""

    def __init__(self, brightest):
        self.seen = collections.deque(maxlen=200)
        super().__init__(brightest)

    def _look(self, now):
        super()._look(now)
        picture = b""
        shown = {number: universe.shown for number, universe in self.controller._universes.items()}
        for first, lamps in LAMPS.items():
            output = b"".join(bytes(shown[n][:510]).ljust(510, b"\0") for n in range(first, first + -(-lamps // 170)))
            picture += output[:lamps * 3]
        self.seen.append((now, picture))

    def showed(self, picture, moment):
        return any(p == picture and abs(at - moment) < SAME_MOMENT_S for at, p in list(self.seen))


def allowed(folder, place):
    if place == "Free":
        return None
    places = json.loads((folder / "config" / "storage_places.json").read_text(encoding="utf-8"))["places"]
    layers = next(p for p in places if p["name"] == place)["layers"]
    return {name for layer in layers for name in layer.get("allowed", []) or [layer["effect"]]}


def trial(play, folder, checks):
    def check(passed, name, measured):
        checks.append(bool(passed))
        print(f"  {'pass' if passed else 'FAIL'}  {name}: {measured}", flush=True)

    settings = json.loads((folder / "config" / "light_guard.json").read_text(encoding="utf-8"))
    pin = json.loads((folder / "config" / "page_pin.json").read_text(encoding="utf-8"))["pin"]
    page = Page(settings["page_port"], pin)
    check(page.refused == [401, 401, 401], "Without the PIN", page.refused)
    check(page.ask("/app/")[0] == 200, "The app opens", page.ask("/app/")[0])
    check(json.loads(page.ask("/app/strips")[1]) == strip_places("full"), "Places of the strips", "as in the file")

    names = page.engine()["places"]
    for name in names:
        refused = page.do({"place": name})["why_not"]
        time.sleep(6)       # the change waits for a beat, then fades
        state = page.engine()
        effects, may = {p["effect"] for p in state["playing"]}, allowed(folder, name)
        good = not refused and state["place"] == name and (may is None or effects <= may)
        check(good, f"Storage Place {name}", ", ".join(sorted(effects)))
        same = 0
        for _ in range(20):
            picture, moment = page.ask("/app/picture")[1], time.perf_counter()
            time.sleep(0.07)
            same += play.nebula.showed(picture, moment)
        check(same == 20, f"Preview Output during {name}", f"{same} of 20 pictures are the ones of the strips")

    page.do({"master": 10})
    time.sleep(1)
    play.nebula.seen.clear()
    time.sleep(1)
    brightest = max(max(p) for _, p in list(play.nebula.seen))
    check(0 < brightest <= 25, "Master at 10 %", f"brightest channel {brightest} of 255")
    page.do({"blackout": True})
    time.sleep(0.5)
    check(not play.nebula.lamps().any() and not any(page.ask("/app/picture")[1]), "Blackout", "strips and preview are black")
    page.do({"blackout": False})
    page.do({"master": settings["brightness"]})

    page.do({"place": names[-1]})
    time.sleep(6)
    for number in (1, 2):
        since, stopped = time.perf_counter(), rehearsal.app_programs()
        rehearsal.kill(stopped)
        stays = page.ask("/app/")[0] == 200
        play.show_is_back(since, 30)
        while time.perf_counter() < since + 30 and (
                set(stopped) & set(rehearsal.app_programs()) or page.engine() is None):
            time.sleep(0.1)
        back = time.perf_counter() - since
        state = page.engine() or {}
        check(stopped and stays and back <= BACK_S and state.get("place") == names[-1],
              f"Engine stopped by force, {number}", f"back in {back:.1f} s on {state.get('place')}")
        time.sleep(8)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only-keep", action="store_true", help="no test: only to try the page by hand")
    parser.add_argument("--keep", action="store_true", help="leave it open at the end")
    chosen = parser.parse_args()
    rehearsal.Nebula = Strips
    checks = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        folder, orders = Path(place) / "project", Path(place) / "orders"
        settings = rehearsal.copy_project(folder, orders)
        rehearsal.write_songs(orders, 5)
        play = rehearsal.Rehearsal(folder, orders, settings)
        try:
            play.start()
            if not chosen.only_keep:
                trial(play, folder, checks)
            if chosen.keep or chosen.only_keep:
                pin = json.loads((folder / "config" / "page_pin.json").read_text())["pin"]
                print(f"\nOpen http://127.0.0.1:{settings['page_port']}/app/   PIN {pin}\nCtrl+C stops.", flush=True)
                while True:
                    time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            play.show.stop()
            play.nebula.close()
    print(f"\n{sum(checks)} of {len(checks)} checks passed.")
    sys.exit(0 if checks and all(checks) else 1)


if __name__ == "__main__":
    main()
