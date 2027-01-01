"""Plays the agreed test of the Sound and lamps page, in a real browser, without lamps and without sound (about 5 minutes).

    python tools/devices_trial.py

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the project, with
the living room and then with an invented chandelier. Two browser windows that nobody sees have the page open, one
as large as a phone. Everything is pressed there. The strips on the NEBULA have a length and a colour order that the
page does not know: this program only looks at them, and answers what a person would.

1. Each sound input can be chosen, the show does not stop, and the choice is there after a restart.
2. The music stops and comes back: the page says so.
3. The network cable is pulled and put back: the page says so.
4. The page finds the controller, and the check finds the colour order and the number of LEDs.
5. Nothing is saved before Save: Cancel, Stop the check and a phone that leaves bring the old light back.
6. The engine is stopped: the LED output still works, and the audio input says that it does not know.
7. The two windows show the same thing, and no other page can choose.
8. Master and Blackout work during a check.

`--only living` or `--only other` plays one chandelier. `--pictures FOLDER` keeps pictures of the page.
"""
import argparse
import json
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import chandelier_trial
import rehearsal
from music_trial import browser_of
from playwright.sync_api import sync_playwright
from simulated_strips import Strip

SILENT_S, CABLE_S = 4, 10
NAMES = {"R": "Red", "G": "Green", "B": "Blue"}
APP = ROOT / "app" / "pages"


class Devices(chandelier_trial.Trial):
    def __init__(self, play, folder, windows, pictures):
        super().__init__(play, folder, [])
        self.window, self.phone = windows
        self.pictures = pictures
        self.file = folder / "config" / "patch.json"

    # ---- the page ----

    def text(self, name, window=None):
        return (window or self.window).locator(f"[data-id={name}]").first.inner_text()

    def half(self, side, name, window=None):
        return (window or self.window).locator(f"[aria-label='{side}'] [data-id={name}]").first.inner_text()

    def sound(self, window=None):
        return self.half("Audio input", "says", window)

    def output(self, window=None):
        return self.half("LED output", "says", window)

    def click(self, name, window=None):
        (window or self.window).click(f"[data-id={name}]")

    def wait(self, good, seconds):
        """Seconds until good(), or None."""
        since = time.perf_counter()
        while time.perf_counter() < since + seconds:
            if good():
                return time.perf_counter() - since
            self.window.wait_for_timeout(40)
        return None

    def picture(self, name):
        if self.pictures:
            self.window.screenshot(path=str(self.pictures / f"{name}.png"), full_page=True)

    def said(self):
        return self.window.inner_text("#msg")

    # ---- the strips, as eyes see them ----

    def shown(self):
        """The LEDs of each strip. Output 1 of a NEBULA is at Art-Net 0, whatever the page sends. For output 2,
        the person has copied the universes of the page to the page of the controller."""
        with self.play.nebula._lock:
            universes = {n: bytes(u.shown) for n, u in self.play.nebula.controller._universes.items()}
        firsts = {row["output"]: row["first"] for row in self.patch()["table"]} | {1: 0}
        return {output: [lamp[:3] for lamp in Strip(firsts.get(output, 0), length, self.order, 6).colours(universes)]
                for output, length in self.lengths.items()}

    def color_seen(self):
        lamps = [lamp for strip in self.shown().values() for lamp in strip]
        lit = {"RGB"[i] for lamp in lamps for i in range(3) if lamp[i]}
        return lit.pop() if len(lit) == 1 and all(any(lamp) for lamp in lamps) else None

    def ends_seen(self, output):
        """(is a green one first, is the last LED of the strip red, how many are lit)"""
        strips = self.shown()
        lit = sum(any(lamp) for strip in strips.values() for lamp in strip)
        first, last = strips[output][0], strips[output][-1]
        return bool(first[1] and not first[0]), bool(last[0] and not last[1]), lit

    def is_show(self):
        """The strips show what Preview Output shows, with the right colours, and it moves."""
        for _ in range(40):
            strips, places = self.shown(), self.strips()
            sent = self.page.ask("/app/picture")[1]
            start, wanted = 0, {}
            for place in places:
                wanted.setdefault(place["output"], []).extend(
                    tuple(sent[i:i + 3]) for i in range(start, start + place["lamps"] * 3, 3))
                start += place["lamps"] * 3
            if any(max(lamp) for strip in strips.values() for lamp in strip) and all(
                    strip == wanted[output][:len(strip)] for output, strip in strips.items()):
                return True
            time.sleep(0.02)
        return False

    # ---- the check, as a person does it ----

    def answer_colors(self):
        last = None
        for step in range(3):
            self.wait(lambda: self.text("step") == f"Color {step + 1} of 3", 3)
            self.wait(lambda: self.color_seen() not in (None, last), 3)
            last = self.color_seen()
            if last is None:
                return False
            self.window.click(f"[data-id=colors] button:text-is('{NAMES[last]}')")
        return self.wait(lambda: self.text("step").startswith("Output"), 4) is not None

    def answer_lengths(self):
        """Type about the right number, then press − until the last LED is red."""
        for output in sorted(self.lengths):
            if self.wait(lambda: self.text("step") == f"Output {output}", 4) is None:
                return False
            self.window.fill("[data-id=count]", str(self.lengths[output] + 3))
            self.wait(lambda: self.ends_seen(output)[0] and self.patch()["patch"]["lamps"][output - 1] == self.lengths[output] + 3, 4)
            for _ in range(8):
                self.window.wait_for_timeout(150)
                if self.ends_seen(output) == (True, True, 2):
                    break
                self.click("less")
                self.window.wait_for_timeout(600)
            else:
                return False
            if output == 1:
                self.told = self.text("question").partition("own page: ")[2]
                self.picture("check")
            self.click("right")
        return self.wait(lambda: self.window.locator("[data-id=form]").is_visible(), 5) is not None

    # ---- the test ----

    def run(self, name, order, lengths):
        def check(passed, what, measured):
            self.check(passed, f"{name}: {what}", measured)
        self.order, self.lengths = order, lengths
        orders, nebula = self.play.orders, self.play.nebula
        saved = lambda: json.loads(self.file.read_text(encoding="utf-8"))
        self.wait(lambda: "Sound heard" in self.sound() and self.window.locator("[data-id=form]").is_visible(), 15)
        engine = rehearsal.app_programs()

        # 1: the sound inputs
        log = lambda: (self.folder / "vialactee.log").read_text(encoding="utf-8", errors="replace")
        slowest, wrong = 0.0, []
        kinds = [k for k in ("aux", "computer", "usb", "aux") if self.window.locator(f"[data-input={k}]").is_enabled()]
        if self.window.locator(f"[data-input={kinds[0]}]").get_attribute("aria-pressed") == "true":
            kinds.pop(0)            # chosen already: pressing it changes nothing
        for kind in kinds:
            before = log().count("Sound input started")
            self.window.click(f"[data-input={kind}]")
            took = self.wait(lambda: self.window.locator(f"[data-input={kind}]").get_attribute("aria-pressed") == "true"
                             and log().count("Sound input started") > before and "Sound heard" in self.sound(), 8)
            slowest = max(slowest, took or 99)
            kept = json.loads((self.folder / "config" / "sound_input.json").read_text(encoding="utf-8"))["input"]
            if kept != kind or self.half("Audio input", "now") != self.window.locator(f"[data-input={kind}] b").inner_text():
                wrong.append(kind)
        check(not wrong and slowest < 8 and rehearsal.app_programs() == engine, "each audio input",
              f"{len(set(kinds))} chosen, {slowest:.1f} s at most, the engine never stopped: {rehearsal.app_programs() == engine}. Wrong: {wrong or 'none'}")

        # 2: silence
        (orders / "paused").touch()
        told = self.wait(lambda: self.sound().startswith("No sound"), 10)
        self.picture(f"{name} no sound")
        (orders / "paused").unlink()
        back = self.wait(lambda: self.sound().startswith("Sound heard"), 10)
        check(told is not None and told < SILENT_S and back is not None and back < 6, "the music stops and comes back",
              f"told in {rehearsal.seconds(told)}, then in {rehearsal.seconds(back)}")

        # 4: find the controller, then the check
        self.click("search")
        found = self.wait(lambda: self.window.locator("[data-id=found] button").count() > 0, 9)
        self.window.locator("[data-id=found] button").first.click()
        self.window.select_option("[data-id=controller]", "nebula")
        firsts = {}
        for controller in ("nebula", "other", "nebula"):
            self.window.select_option("[data-id=controller]", controller)
            firsts[controller] = self.window.locator("[data-id=numbering]").input_value()
        check(firsts == {"nebula": "0", "other": "1"}, "the first universe of a controller", firsts)
        self.window.select_option("[data-id=led]", "ws2812b")
        self.wait(lambda: self.window.locator("[data-id=checkfirst]").is_enabled(), 3)
        before = self.file.read_bytes() if self.file.exists() else None
        waits = "Not saved" in self.text("unsaved")
        self.click("checkfirst")
        colors = self.answer_colors()

        # 8: Master and Blackout during the check
        self.page.do({"master": 10})
        self.window.wait_for_timeout(1500)
        low = max(max(lamp) for strip in self.shown().values() for lamp in strip)
        self.window.click("#blackout")
        self.window.wait_for_timeout(1500)
        dark = max(max(lamp) for strip in self.shown().values() for lamp in strip)
        warned = self.wait(lambda: "Blackout is on" in self.text("warning"), 3)
        self.window.click("#blackout")
        self.page.do({"master": 30})
        self.window.wait_for_timeout(1500)
        check(0 < low <= 25 and dark == 0 and warned is not None, "Master and Blackout during the check",
              f"brightest {low} at 10 %, {dark} during Blackout")
        busy = self.wait(lambda: self.phone.locator("[data-id=busy]").is_visible(), 5)
        untouched = (self.file.read_bytes() if self.file.exists() else None) == before
        lamps = self.answer_lengths()
        patch = saved()
        self.window.wait_for_timeout(1500)
        shows = self.is_show()
        check(found is not None and waits and untouched and colors and lamps and patch["colour_order"] == order
              and {i + 1: n for i, n in enumerate(patch["lamps"]) if n} == lengths and shows,
              "the controller, the colors and the LEDs",
              f"found in {rehearsal.seconds(found)}, {patch['controller']} at {patch['controller_ip']}, {patch['colour_order']} (secret: {order}), "
              f"{patch['lamps']} (secret: {list(lengths.values())}), the strips show {'the show' if shows else 'SOMETHING ELSE'}")

        if name == "Living room":       # from 5 universes on output 1 to 2: output 2 moves, in the numbers of a NEBULA
            check(self.told == "output 1 starts at 1, output 2 starts at 5.", "the universes to write on the NEBULA", self.told)

        # 3: the network cable
        nebula.cable = False
        away = self.wait(lambda: "does not answer" in self.output(), 15)
        self.picture(f"{name} no controller")
        top = "controller does not answer" in self.window.inner_text("#trouble")
        nebula.cable = True
        back = self.wait(lambda: self.output().startswith("Controller answering"), 15)
        check(away is not None and away < CABLE_S and top and back is not None and back < CABLE_S, "the cable of the controller",
              f"told in {rehearsal.seconds(away)}, then in {rehearsal.seconds(back)}")

        # 5: nothing before Save
        good, ends = self.file.read_bytes(), {}
        self.window.select_option("[data-id=led]", "sk6812w")
        self.window.wait_for_timeout(500)
        ends["Cancel"] = self.window.locator("[data-id=save]").is_visible()
        self.click("cancel")
        ends["Cancel"] &= self.is_show() and self.window.locator("[data-id=led]").input_value() == "ws2812b"
        self.click("check")
        self.wait(lambda: self.text("step") == "Color 1 of 3", 3)
        during = self.wait(lambda: self.color_seen() is not None, 3)
        self.click("stop")
        self.window.wait_for_timeout(1500)
        ends["Stop the check"] = during is not None and self.is_show()
        self.click("check")
        self.wait(lambda: self.color_seen() is not None, 3)
        self.window.evaluate("location.hash = 'music'")
        self.window.wait_for_timeout(1500)
        ends["Another page"] = self.is_show() and not self.patch()["trying"]
        self.window.evaluate("location.hash = 'devices'")
        self.wait(lambda: self.window.locator("[data-id=form]").is_visible(), 5)
        check(all(ends.values()) and self.file.read_bytes() == good, "nothing before Save", ", ".join(f"{k}: {'yes' if v else 'NO'}" for k, v in ends.items()))

        # 7: the other window, that nobody touched, and the other pages
        self.wait(lambda: self.phone.locator("[data-id=form]").is_visible(), 5)
        self.window.wait_for_timeout(2500)
        see = lambda window: [self.half("Audio input", "now", window), self.half("LED output", "now", window), self.output(window),
                              window.locator("[data-id=controller]").input_value(), window.locator("[data-id=led]").input_value(),
                              window.locator("[data-id=order]").input_value(), window.locator(".outs").inner_text(),
                              window.locator("[data-input][aria-pressed=true]").get_attribute("data-input")]
        one, two = see(self.window), see(self.phone)
        others = [file.name for file in APP.glob("*.js") if not file.name.startswith("devices")
                  and re.search(r"choose_sound_input|patch/do", file.read_text(encoding="utf-8"))]
        check(one == two and busy is not None and not others, "two windows", f"the same: {one == two}, {one[0]}, {one[1]}. "
              f"Told on the other one during the check: {busy is not None}. Other pages that choose: {others or 'none'}")

        # 1 again, and 6: the engine is stopped by force
        self.window.route("**/app/engine/**", lambda route: route.abort())
        unknown = self.wait(lambda: self.sound().startswith("No answer") and self.window.locator("[data-input=aux]").is_disabled(), 6)
        self.window.select_option("[data-id=led]", "ws2815")
        self.wait(lambda: self.window.locator("[data-id=keep]").is_enabled(), 3)
        self.click("keep")
        works = self.wait(lambda: saved()["led"] == "ws2815" and "WS2815" in self.output(), 4)
        self.window.unroute("**/app/engine/**")
        stopped = rehearsal.app_programs()
        rehearsal.kill(stopped)
        since = time.perf_counter()
        self.wait(lambda: set(rehearsal.app_programs()) - set(stopped), 20)
        self.wait(lambda: self.page.engine() is not None and "Sound heard" in self.sound(), 20)
        back = time.perf_counter() - since
        self.window.wait_for_timeout(2500)          # the page has forgotten the engine of before
        alive = self.sound().startswith("Sound heard")
        check(unknown is not None and works is not None, "without the engine", "the audio input says that it does not know, the LED output saves")
        pressed = self.window.locator("[data-input][aria-pressed=true]")
        kept = pressed.get_attribute("data-input") if pressed.count() else "none"
        check(alive and kept == kinds[-1] and back < 15, "the choice after a restart", f"{kept}, back in {back:.1f} s")
        self.window.wait_for_timeout(1500)
        self.picture(name)
        if self.pictures:
            self.phone.wait_for_timeout(1500)
            self.phone.screenshot(path=str(self.pictures / f"{name} phone.png"), full_page=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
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
        play = rehearsal.Rehearsal(folder, orders, settings)
        try:
            play.start()
            browser = browser_of(play_wright)
            windows = []
            pin = json.loads((folder / "config" / "page_pin.json").read_text(encoding="utf-8"))["pin"]
            for size in ({"width": 1366, "height": 800}, {"width": 390, "height": 844}):
                window = browser.new_context(viewport=size).new_page()
                window.on("pageerror", lambda error: problems.append(str(error)))
                window.goto(f"http://127.0.0.1:{settings['page_port']}/patch")         # the old address leads here
                window.fill("#pin", pin)
                window.click("#door button")
                window.wait_for_selector("[data-id=wave]")
                windows.append(window)
            trial = Devices(play, folder, windows, chosen.pictures)
            checks = trial.checks
            play.nebula.connect(trial.patch()["table"])
            if chosen.only != "other":
                trial.run("Living room", "BRG", {1: 263, 2: 141})
            if chosen.only != "living":
                trial.draw("Six strips", chandelier_trial.SIX_STRIPS)
                trial.run("Six strips", "RBG", {1: 171, 2: 96})
            trial.check(not problems, "Errors in the page", problems or "none")
            browser.close()
        finally:
            play.show.stop()
            play.nebula.close()
    print(f"\n{sum(checks)} of {len(checks)} checks passed.")
    sys.exit(0 if checks and all(checks) else 1)


if __name__ == "__main__":
    main()
