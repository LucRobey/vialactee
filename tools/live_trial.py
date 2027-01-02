"""Plays the agreed test of the page By hand, in a real browser, without lamps and without sound.

    python tools/live_trial.py              (the living room, then an invented chandelier: about 15 minutes)
    python tools/live_trial.py --quick      (5 minutes of music become 20 seconds: about 5 minutes)

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the
project. Two browser windows that nobody sees have the page open; everything is pressed there:

1. An effect on one zone is there in half a second, and no other strip changes its effect.
2. Every effect and every color list can be chosen, and the lamps show them.
3. What was chosen is still there after 5 minutes of music, with a change of song.
4. A running Cue List pauses at the first press, and comes back at the same cue with its time left.
5. Master and Blackout work meanwhile.
6. The engine is stopped by force: the same light by hand is back in 10 seconds.
7. The two windows show the same thing.

`--only living` or `--only other` plays one chandelier. `--pictures FOLDER` keeps pictures of the page.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import app_trial
import chandelier_trial
import rehearsal
from music_trial import browser_of
from playwright.sync_api import sync_playwright

AT_ONCE_S = 0.5
MUSIC_S, QUICK_S, SONG_S = 300, 20, 150
RED = "Trial red"
PRESSED = """box => [...document.querySelectorAll(`[data-id=${box}] [aria-pressed=true]`)].map(b => b.textContent)"""


class Live(chandelier_trial.Trial):
    def __init__(self, play, folder, windows, seconds, pictures):
        super().__init__(play, folder, [])
        self.window, self.other = windows
        self.seconds, self.pictures = seconds, pictures

    # ---- the page ----

    def press(self, box, name):
        self.window.locator(f"[data-id={box}] button", has_text=name).filter(
            has=self.window.locator(f"xpath=self::*[normalize-space()='{name}']")).first.click()

    def shown(self, window):
        return {box: window.evaluate(PRESSED, box) for box in ("effects", "room", "colors")} | {
            "told": window.inner_text("[data-id=told]"), "stage": window.inner_text("#stage")}

    def picture(self, name):
        if self.pictures:
            self.window.screenshot(path=str(self.pictures / f"{name}.png"))

    # ---- the engine and the lamps ----

    def playing(self):
        return {strip: one["effect"] for one in self.page.engine()["playing"] for strip in one["strips"]}

    def wait(self, good, seconds):
        """Seconds until good(), or None."""
        since = time.perf_counter()
        while time.perf_counter() < since + seconds:
            if good():
                return time.perf_counter() - since
            time.sleep(0.02)
        return None

    def lit(self):
        """The colours seen on the lamps in the last second."""
        seen = b"".join(p for at, p in list(self.play.nebula.seen) if at > time.perf_counter() - 1)
        return max(seen[0::3], default=0), max(seen[1::3], default=0), max(seen[2::3], default=0)

    def open(self):
        for window in (self.window, self.other):
            window.wait_for_selector("[data-id=effects] button")
            window.wait_for_timeout(1500)

    def run(self, name):
        def check(passed, what, measured):
            self.check(passed, f"{name}: {what}", measured)
        self.open()
        book = self.act("scene_book")
        everything = {s["id"] for s in book["strips"]}
        zone = next(g for g in book["groups"] if len(g["strips"]) < len(everything))
        mine = set(zone["strips"])

        # a Cue List runs
        scenes = [s for s in self.page.engine()["places"] if s != "Free"][:3]
        saved = self.act("cue_list_save", list={"name": f"Evening {name}", "loop": True, "cues": [
            {"scene": f"place:{s}", "duration": 1200, "fade": "smooth", "time": 1} for s in scenes]})["list"]
        self.act("cue_run", list=saved["id"], cue=saved["cues"][1]["id"])
        time.sleep(6)
        self.picture(f"{name} before")
        left = self.page.engine()["desk"]["cues"]["left"]

        # 1 and 4: the first press
        self.press("zones", zone["name"])
        slowest, moved = 0.0, []
        strip_effects = [e["name"] for e in book["effects"] if not e["room"]]
        for effect in strip_effects[::4]:
            before = self.playing()
            since = time.perf_counter()
            self.press("effects", effect)
            there = self.wait(lambda: all(self.playing()[s] == effect for s in mine), 3)
            slowest = max(slowest, time.perf_counter() - since if there is not None else 99)
            now = self.playing()
            moved += [s for s in everything - mine if now[s] != before[s]]
        check(slowest < AT_ONCE_S and not moved, f"an effect on {zone['name']}",
              f"there in {slowest:.2f} s at most, other strips that changed: {moved or 'none'}")
        cues = self.page.engine()["desk"]["cues"]
        check(cues["paused"] and not cues["running"] and cues["cue"] == saved["cues"][1]["id"],
              "the Cue List pauses", f"at cue {cues['number']}")
        self.window.wait_for_timeout(900)
        self.picture(f"{name} by hand")

        # 2: every effect, every color list
        self.press("zones", "Everything")
        wrong = []
        for one in book["effects"]:
            self.press("room" if one["room"] else "effects", one["name"])
            came = self.wait(lambda: set(self.playing().values()) == {one["name"]}, 2)
            light = self.wait(lambda: max(self.lit()) > 0, 6)
            time.sleep(0.3)
            sent, moment = self.page.ask("/app/picture")[1], time.perf_counter()
            time.sleep(0.07)
            if came is None or light is None or not self.play.nebula.showed(sent, moment):
                wrong.append(one["name"])
        check(not wrong and not self.page.engine()["broken"], f"{len(book['effects'])} effects",
              f"wrong: {wrong or 'none'}")
        wrong, lists = [], [c["name"] for c in (*book["color_lists"], *book["app_colors"])]
        ids = {c["name"]: c["id"] for c in (*book["color_lists"], *book["app_colors"])}
        for colors in lists:
            self.press("colors", colors)
            if self.wait(lambda: self.page.engine()["live"]["color"] == ids[colors], 2) is None:
                wrong.append(colors)
        self.press("effects", "Coloured Middle Wave")      # no white in it, unlike Middle Bar
        self.press("colors", RED)
        time.sleep(2.5)
        red, green, blue = self.lit()
        check(not wrong and red > 20 and green == blue == 0, f"{len(lists)} color lists",
              f"wrong: {wrong or 'none'}. All red gives red {red}, green {green}, blue {blue} on the lamps")

        # 3: it stays
        self.press("zones", zone["name"])
        self.press("effects", "Rainbow")
        self.press("colors", "Deep Ocean")
        time.sleep(1)
        look, since, changed = self.playing(), time.time(), []
        while time.time() < since + self.seconds:
            if self.playing() != look or self.page.engine()["live"] != {"on": True, "color": "Deep Ocean"}:
                changed.append(round(time.time() - since))
            time.sleep(0.5)
        songs = json.loads((self.play.orders / "songs.json").read_text(encoding="utf-8"))
        first, last = ((at - songs["begin"]) // SONG_S for at in (since, time.time()))
        check(not changed and (last > first or self.seconds < SONG_S), f"after {self.seconds} s of music",
              f"nothing changed, {last - first:.0f} changes of song" if not changed else f"changed at {changed[:5]} s")

        # 7: the other window, that nobody touched
        self.other.wait_for_timeout(1000)
        one, two = self.shown(self.window), self.shown(self.other)
        two_at_zone = self.other.evaluate(PRESSED, "zones")
        self.other.locator(f"[data-zone='{zone['id']}']").click()
        two = self.shown(self.other)
        self.other.locator("[data-zone='']").click()
        check(one == two and one["colors"] == ["Deep Ocean"] and "By hand" in one["stage"] and two_at_zone == ["Everything"],
              "two windows", f"both say {one['stage']!r}, {one['effects']}, {one['colors']}")

        # 5: Master and Blackout
        self.page.do({"master": 10})
        time.sleep(1.5)
        low = max(self.lit())
        self.window.click("#blackout")
        time.sleep(1.5)
        dark = max(self.lit())
        self.window.click("#blackout")
        self.page.do({"master": 30})
        time.sleep(1.5)
        check(0 < low <= 25 and dark == 0 < max(self.lit()) and self.playing() == look, "Master and Blackout",
              f"brightest {low} at 10 %, {dark} during Blackout, then the same light by hand")

        # 6: stopped by force
        time.sleep(1)
        since, stopped = time.perf_counter(), rehearsal.app_programs()
        rehearsal.kill(stopped)
        self.play.show_is_back(since, 30)
        while time.perf_counter() < since + 30 and (
                set(stopped) & set(rehearsal.app_programs()) or self.page.engine() is None):
            time.sleep(0.1)
        back, state = time.perf_counter() - since, self.page.engine() or {}
        same = self.playing() == look and state["live"] == {"on": True, "color": "Deep Ocean"}
        time.sleep(12)
        check(stopped and back < app_trial.BACK_S and same and self.playing() == look, "stopped by force",
              f"back in {back:.1f} s, the same light by hand: {'yes' if same else 'no'}")

        # 4 again: back to the show
        self.window.wait_for_timeout(1000)
        self.window.click("[data-id=back]")
        time.sleep(4)
        state = self.page.engine()
        cues = state["desk"]["cues"]
        lost = left - cues["left"]
        check(cues["running"] and cues["cue"] == saved["cues"][1]["id"] and state["place"] == scenes[1]
              and not state["live"]["on"] and 0 < lost < 9, "Back to the show",
              f"cue {cues['number']}, {state['place']}, {cues['left']:.0f} s left ({left:.0f} at the first press)")
        self.act("cue_pause")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--only", choices=("living", "other"))
    parser.add_argument("--pictures", type=Path)
    chosen = parser.parse_args()
    if chosen.pictures:
        chosen.pictures.mkdir(parents=True, exist_ok=True)
    rehearsal.Nebula = chandelier_trial.Strips
    checks, problems = [], []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place, sync_playwright() as play_wright:
        folder, orders = Path(place) / "project", Path(place) / "orders"
        settings = rehearsal.copy_project(folder, orders)
        rehearsal.write_songs(orders, 5)
        songs = json.loads((orders / "songs.json").read_text(encoding="utf-8"))
        for song in songs["songs"]:
            song["seconds"] = min(song["seconds"], SONG_S)
        (orders / "songs.json").write_text(json.dumps(songs), encoding="utf-8")
        play = rehearsal.Rehearsal(folder, orders, settings)
        try:
            play.start()
            browser = browser_of(play_wright)
            windows = []
            pin = json.loads((folder / "config" / "page_pin.json").read_text(encoding="utf-8"))["pin"]
            for size in ({"width": 1366, "height": 800}, {"width": 390, "height": 844}):
                window = browser.new_context(viewport=size).new_page()
                window.on("pageerror", lambda error: problems.append(str(error)))
                window.goto(f"http://127.0.0.1:{settings['page_port']}/app/#live")
                window.fill("#pin", pin)
                window.click("#door button")
                windows.append(window)
            trial = Live(play, folder, windows, QUICK_S if chosen.quick else MUSIC_S, chosen.pictures)
            checks = trial.checks
            trial.play.nebula.connect(trial.patch()["table"])
            if chosen.only != "other":
                trial.act("color_list_save", item={"name": RED, "colors": ["#ff0000"] * 4})
                trial.run("Living room")
            if chosen.only != "living":
                trial.draw("Six strips", chandelier_trial.SIX_STRIPS)
                trial.act("color_list_save", item={"name": RED, "colors": ["#ff0000"] * 4})
                trial.run("Six strips")
            trial.check(not problems, "Errors in the page", problems or "none")
            browser.close()
        finally:
            play.show.stop()
            play.nebula.close()
    print(f"\n{sum(checks)} of {len(checks)} checks passed.")
    sys.exit(0 if checks and all(checks) else 1)


if __name__ == "__main__":
    main()
