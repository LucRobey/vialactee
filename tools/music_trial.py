"""Plays the agreed test of the Music Analyser page, in a real browser, without lamps and without sound (about 3 minutes).

    python tools/music_trial.py

The real engine and Light Guard play on the simulated NEBULA of tools/rehearsal.py, on a copy of the project. The
music is given to the engine as if it came from a USB input. A browser that nobody sees has the page open:

1. The heart of the page beats with the engine, and on 3 known songs with the beats of the song (research/truth),
   as well as the engine itself does: the engine's own mistakes are printed, and are not those of the page.
2. Each value of the table is the one that the engine had for that picture.
3. With the music paused, the page says that there is no sound, and its heart stops. It comes back with the music.
4. Another sound input is chosen on the page: the show does not stop, and the choice is still there after a crash.
5. When the engine is stopped by force, the page says so, then shows the music again.

It needs `playwright`. `--pictures FOLDER` keeps pictures of the page on a computer and on a phone.
"""
import argparse
import json
import statistics
import sys
import tempfile
import time
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rehearsal
from playwright.sync_api import sync_playwright

SONGS = ("08", "12", "10")      # research/truth/tracks
LISTENED_S = 35
SETTLE_S = 12                   # a new song takes some seconds to be followed
NEAR_S = 0.07
WORSE = 2                       # beats of a song: the page may miss or add this many more than the engine
MIDDLE_S = 0.05
QUIET_WITHIN_S = 4.0
# Added to the copy of the engine: what it had for each picture, written by the engine and not by the page.
NOTES = '''

def _note_values():
    from core.MusicView import KEPT, MusicView, SIGNALS, plain
    note = MusicView.note

    def note_and_write(self):
        before = self._count
        note(self)
        if self._count != before:
            values = {n: plain(getattr(self._listener.signals, n)) for n in SIGNALS}
            _values.append((self._time[(self._count - 1) % KEPT], self._count, values))
            if len(_values) >= 15:
                with open(FOLDER / "values.txt", "a", encoding="utf-8") as file:
                    file.write("".join(json.dumps(v) + "\\n" for v in _values))
                _values.clear()

    MusicView.note = note_and_write


_values = []
_note_values()
'''
READ_TABLE = """() => ({number: +document.querySelector('[data-id=signals]').dataset.number,
  cells: Object.fromEntries([...document.querySelectorAll('[data-signal]')].map(e => [e.dataset.signal, e.textContent]))})"""
NOTE_BEATS = """() => { window.beats = []; let last = '';
  const look = () => { const b = document.querySelector('canvas[data-id=river]')?.dataset.beat || '';
    if (b !== last) { last = b; if (b) window.beats.push(Date.now() / 1000) } requestAnimationFrame(look) }; look() }"""


def known_songs(orders):
    """The start of the 3 songs, one after the other, again and again. Returns (when it begins, [(name, its beats)])."""
    import soundfile
    files = json.loads((ROOT / "research" / "scoreboard" / "scores.json").read_text(encoding="utf-8"))["tracks"]
    songs, known = [], []
    for number in SONGS:
        truth = json.loads((ROOT / "research" / "truth" / "tracks" / f"{number}.json").read_text(encoding="utf-8"))
        sound, rate = soundfile.read(str(rehearsal.SONGS / files[number]["file"]), frames=LISTENED_S * 44100, always_2d=True)
        path = orders / f"{number}.wav"
        soundfile.write(str(path), sound, rate)
        songs.append({"path": str(path), "seconds": LISTENED_S})
        known.append((files[number]["file"][:-4], [beat["t"] for beat in truth["beats"] if beat["main"]]))
    begin = time.time() - LISTENED_S + 12       # the first whole song begins when the page is open
    (orders / "songs.json").write_text(json.dumps({"begin": begin, "songs": songs}), encoding="utf-8")
    return begin, known


def shown(value, kind):
    """The words of app/pages/music.js `written`, written again here on purpose."""
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, str):
        return value
    return str(int(value)) if value == int(value) else str(Decimal(value).quantize(Decimal("0.01"), ROUND_HALF_UP))


def compare_beats(seen, real):
    """(share of the real beats seen, share of the seen beats that are real, middle distance in s)"""
    near = lambda t, others: min((t - o for o in others), key=abs, default=9.0)
    distances = [near(t, real) for t in seen]
    good = [d for d in distances if abs(d) <= NEAR_S]
    found = sum(abs(near(t, seen)) <= NEAR_S for t in real)
    return (100 * found / max(1, len(real)), 100 * len(good) / max(1, len(seen)),
            statistics.median(distances) if distances else 9.0)


def trial(play, folder, orders, songs, page, checks, pictures):
    def check(passed, name, measured):
        checks.append(bool(passed))
        print(f"  {'pass' if passed else 'FAIL'}  {name}: {measured}", flush=True)

    begin, known = songs
    text = lambda name: page.locator(f"[data-id={name}]").inner_text()

    def within(seconds, test):
        since = time.perf_counter()
        while time.perf_counter() < since + seconds:
            if test():
                return time.perf_counter() - since
            page.wait_for_timeout(50)
        return None

    page.evaluate(NOTE_BEATS)
    page.click("[data-id=more]")
    tables, length = [], LISTENED_S * len(known)
    # Whole rounds of the 3 songs: the first one may already have begun.
    start = begin + LISTENED_S * (int((time.time() - begin) / LISTENED_S) + 1)
    while time.time() < start + length:
        page.wait_for_timeout(700)
        tables.append(page.evaluate(READ_TABLE))
        if pictures and len(tables) == 40:
            page.screenshot(path=str(pictures / "music_page.png"), full_page=True)
    beats = page.evaluate("window.beats")
    page.wait_for_timeout(1500)
    engine, engine_beats = {}, []
    for line in (orders / "values.txt").read_text(encoding="utf-8").splitlines():
        moment, number, values = json.loads(line)
        engine[number] = values
        if values["beat"]:
            engine_beats.append(moment)
    # In the first seconds of a song the engine itself changes its mind about the beats that come.
    settled = lambda moments: [t for t in moments if start < t < beats[-1] and SETTLE_S <= (t - start) % LISTENED_S < LISTENED_S - 1]
    shown_too, right_too, late = compare_beats(settled(beats), settled(engine_beats))
    check(shown_too >= 95 and right_too >= 95, "The beats of the page and of the engine",
          f"{shown_too:.0f} of 100 beats shown, {right_too:.0f} of 100 are right, {1000 * late:+.0f} ms in the middle")
    alone = sum(min(abs(t - e) for e in engine_beats) > NEAR_S for t in beats if t > start)
    print(f"        shown by the page only, first seconds of the songs included: {alone} of {len(beats)}", flush=True)
    for turn in range(len(known)):
        begins = start + turn * LISTENED_S
        name, real = known[int(round((begins - begin) / LISTENED_S)) % len(known)]
        a, b = SETTLE_S, LISTENED_S - 1
        real = [t for t in real if a <= t < b]
        found, right, middle = compare_beats([t - begins for t in beats if a <= t - begins < b], real)
        found_there, right_there, _ = compare_beats([t - begins for t in engine_beats if a <= t - begins < b], real)
        worse = 100 * WORSE / len(real)
        check(found >= found_there - worse and right >= right_there - worse and abs(middle) <= MIDDLE_S, f"The beat on the page, {name}",
              f"{found:.0f} of 100 beats shown (engine {found_there:.0f}), {right:.0f} of 100 are right (engine {right_there:.0f}), "
              f"{1000 * middle:+.0f} ms in the middle")

    kinds = {s["name"]: s["kind"] for s in json.loads((ROOT / "config" / "music_signals.json").read_text(encoding="utf-8"))["signals"]}
    compared, wrong = 0, []
    for table in tables:
        if table["number"] in engine:
            for name, cell in table["cells"].items():
                if kinds[name] != "event":
                    compared += 1
                    if cell != shown(engine[table["number"]][name], kinds[name]):
                        wrong.append((name, cell, engine[table["number"]][name]))
    check(compared > 2000 and not wrong, "Values of the table and of the engine", f"{compared} compared, {len(wrong)} different {wrong[:3] or ''}")

    (orders / "paused").touch()
    calm = within(8, lambda: text("mood") == "Silence" and "No sound" in text("arrives"))
    check(calm is not None and calm <= QUIET_WITHIN_S, "The page says that there is no sound", rehearsal.seconds(calm))
    count = page.evaluate("window.beats.length")
    page.wait_for_timeout(4000)
    more = page.evaluate("window.beats.length") - count
    check(more == 0, "No beat during the silence", more)
    if pictures:
        page.screenshot(path=str(pictures / "music_no_sound.png"))
    (orders / "paused").unlink()
    back = within(12, lambda: text("arrives") == "Sound heard." and text("mood") != "Silence")
    check(back is not None and back <= 5, "The music is back on the page", rehearsal.seconds(back))

    stopped = play.show.said("The app st", 0)
    opened = lambda: (folder / "vialactee.log").read_text(encoding="utf-8", errors="replace").count("Sound input started")
    before = opened()
    page.click("[data-id=change]")
    page.click("[data-input=aux]:enabled")
    changed = within(8, lambda: page.locator("[data-input=aux]").get_attribute("aria-pressed") == "true" and opened() > before
                     and "Sound heard" in page.locator("[aria-label='Audio input'] [data-id=says]").inner_text())
    page.evaluate("location.hash = 'music'")
    page.wait_for_timeout(3000)
    kept = json.loads((folder / "config" / "sound_input.json").read_text(encoding="utf-8"))["input"]
    check(changed is not None and kept == "aux" and play.show.said("The app st", 0) == stopped, "Another sound input, without stopping the show",
          rehearsal.seconds(changed))

    page.route("**/app/engine/**", lambda route: route.abort())
    told = within(5, lambda: text("mood") == "No answer")
    check(told is not None, "The page says that the engine does not answer", rehearsal.seconds(told))
    page.unroute("**/app/engine/**")

    since, stopped = time.perf_counter(), rehearsal.app_programs()
    rehearsal.kill(stopped)
    within(20, lambda: set(rehearsal.app_programs()) - set(stopped))
    before = page.evaluate("window.beats.length")
    within(20, lambda: page.evaluate("window.beats.length") > before + 2 and text("arrives") == "Sound heard.")
    back = time.perf_counter() - since
    now = text("input")
    check(back <= 12 and now == "Aux input", "The page is back after a crash, on the same input", f"{back:.1f} s, {now}")
    if pictures:
        page.click("[data-id=more]")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(5000)
        page.screenshot(path=str(pictures / "music_phone.png"), full_page=True)
        page.set_viewport_size({"width": 1440, "height": 900})


def browser_of(play_wright):
    here = Path("/opt/pw-browsers/chromium")
    if here.exists():
        return play_wright.chromium.launch(executable_path=str(here))
    return play_wright.chromium.launch(channel="msedge" if rehearsal.WINDOWS else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pictures", type=Path, help="a folder for pictures of the page")
    chosen = parser.parse_args()
    if chosen.pictures:
        chosen.pictures.mkdir(parents=True, exist_ok=True)
    checks, problems = [], []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place, sync_playwright() as play_wright:
        folder, orders = Path(place) / "project", Path(place) / "orders"
        settings = rehearsal.copy_project(folder, orders)
        (folder / "config" / "sound_input.json").unlink(missing_ok=True)
        with open(folder / "rehearsal_hooks.py", "a", encoding="utf-8") as file:
            file.write(NOTES)
        songs = known_songs(orders)
        play = rehearsal.Rehearsal(folder, orders, settings)
        try:
            play.start()
            browser = browser_of(play_wright)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda error: problems.append(str(error)))
            page.goto(f"http://127.0.0.1:{settings['page_port']}/app/#music")
            page.fill("#pin", json.loads((folder / "config" / "page_pin.json").read_text())["pin"])
            page.click("#door button")
            page.wait_for_selector("[data-id=mood]")
            page.wait_for_timeout(1500)
            trial(play, folder, orders, songs, page, checks, chosen.pictures)
            checks.append(not problems)
            print(f"  {'FAIL' if problems else 'pass'}  Errors in the page: {problems or 'none'}")
            browser.close()
        finally:
            play.show.stop()
            play.nebula.close()
    print(f"\n{sum(checks)} of {len(checks)} checks passed.")
    sys.exit(0 if checks and all(checks) else 1)


if __name__ == "__main__":
    main()
