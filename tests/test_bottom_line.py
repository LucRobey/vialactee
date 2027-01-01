"""tests/test_bottom_line.py - On every screen, the bottom line of the app shows all its buttons.

The real page and its style sheets, in a real browser, without the engine. Needs `playwright`; skipped without it.
"""
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api", reason="playwright is not installed")
PAGE = Path(__file__).parents[1] / "app" / "index.html"
# What main.js and pages/cues.js put there when the Cue List is paused and Plain light is on.
FILL = """dark => {
    document.getElementById('desk').hidden = document.getElementById('foot').hidden = false;
    document.body.classList.toggle('dark', dark);
    document.getElementById('stage').textContent = dark ? 'Blackout: the lights are off' : 'On stage: Dinner with candles, waiting for music';
    document.getElementById('plainoff').hidden = false;
    document.getElementById('cues').innerHTML = '<span class="psd">Cue List paused at cue 12</span><button class="pri">▶ Resume</button>';
    document.getElementById('percent').textContent = '30%';
}"""
OUTSIDE = """() => [...document.querySelectorAll('#show button, #master')].filter(part => {
    const {left, right, top, bottom, width} = part.getBoundingClientRect();
    return !width || left < 0 || right > innerWidth || top < 0 || bottom > innerHeight;
}).map(part => part.textContent || part.id)"""


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as player:
        try:
            started = player.chromium.launch()
        except playwright.Error as error:
            pytest.skip(f"no browser: {error}")
        yield started
        started.close()


@pytest.mark.parametrize("dark", [False, True])
def test_every_button_is_on_the_screen(browser, dark):
    page = browser.new_page()
    page.route("**/*.js", lambda route: route.abort())
    page.goto(PAGE.as_uri())
    page.evaluate(FILL, dark)
    wrong = {}
    for width in (360, 390, 600, 760, 761, 768, 820, 900, 960, 1000, 1040, 1041, 1100, 1180, 1280, 1366, 1920):
        page.set_viewport_size({"width": width, "height": 800})
        if missing := page.evaluate(OUTSIDE):
            wrong[width] = missing
    page.close()
    assert not wrong
