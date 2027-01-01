"""Two simulated LED strips on a simulated MADRIX NEBULA, to try the Sound and lamps page without lamps.

    python tools/simulated_strips.py            (WS2812B strips)
    python tools/simulated_strips.py --white    (SK6812 RGBW strips)

The page http://127.0.0.1:8018 shows what the strips show. Their exact length and colour
order are a secret, new each time: the check of the Sound and lamps page must find them. Then start
Light Guard, and open its Sound and lamps page.

The messages go to the fake controller, unchanged. This program only does what a NEBULA with
its first settings and two strips do with the bytes: Art-Net universes 0 to 3 on output 1, and
4 to 7 on output 2. Its own page calls them 1 to 4 and 5 to 8.
"""
import argparse
import base64
import http.client
import itertools
import json
import random
import subprocess
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_UNIVERSES = (0, 4)
UNIVERSES_PER_OUTPUT = 4
PAGE_PORT = 8018


class Strip:
    def __init__(self, first_universe, lamps, colour_order, universes=UNIVERSES_PER_OUTPUT):
        self.first_universe = first_universe
        self.lamps = lamps
        self.colour_order = colour_order
        self.universes = universes      # that this output receives

    def colours(self, universes):
        """(red, green, blue, white) of each lamp. `universes`: {number: its 512 bytes}."""
        channels = len(self.colour_order)
        per_universe = 512 // channels
        places = [self.colour_order.find(letter) for letter in "RGBW"]
        lamps = []
        for lamp in range(self.lamps):
            number, place = divmod(lamp, per_universe)
            values = b""
            if number < self.universes:
                values = universes.get(self.first_universe + number, b"")
            got = values[place * channels:][:channels].ljust(channels, b"\0")
            lamps.append(tuple(got[p] if p >= 0 else 0 for p in places))
        return lamps


class FakeController:
    """The fake controller, as another program, and what it received."""

    def __init__(self, channels, universes="0-7"):
        self.program = subprocess.Popen(
            [sys.executable, str(ROOT / "tools" / "fake_controller"), "--no-browser",
             "--universes", universes, "--channels", str(channels)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                self.state()
                return
            except OSError:
                if self.program.poll() is not None:
                    break
                time.sleep(0.2)
        self.stop()
        sys.exit("The fake controller does not start. Is it already open?")

    def state(self):
        line = http.client.HTTPConnection("127.0.0.1", 8017, timeout=5)
        try:
            line.request("GET", "/state")
            return json.load(line.getresponse())
        finally:
            line.close()

    def universes(self, state=None):
        return {universe["number"]: base64.b64decode(universe["shown"])
                for universe in (state or self.state())["universes"]}

    def stop(self):
        self.program.kill()
        self.program.wait()


PAGE = """<!DOCTYPE html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width"><title>Simulated strips</title><style>
body{font:18px/1.5 system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 16px;
background:#0d0e10;color:#f1f1ee}h1{font-size:24px}h2{font-size:18px;margin:32px 0 8px}
.strip{display:flex;flex-wrap:wrap;gap:4px}.strip i{width:14px;height:14px;border-radius:50%;
background:#000;border:1px solid #34373c}p{color:#a6a9ae}b{color:#f1f1ee}</style>
<h1>Two simulated strips on a MADRIX NEBULA</h1>
<p>Address <b>127.0.0.2</b>. LED type <b>TYPE</b>. About <b>ABOUT1</b> LEDs on output 1 and
<b>ABOUT2</b> on output 2: the check finds the exact number.<br>
The light is shown brighter than it is sent. The first LED is at the top left.</p>
<h2>Output 1</h2><div class=strip></div><h2>Output 2</h2><div class=strip></div>
<p id=lost></p><script>
const boxes=[...document.querySelectorAll('.strip')];
async function look(){try{const strips=await(await fetch('/strips')).json();
document.getElementById('lost').textContent='';
strips.forEach((lamps,n)=>{while(boxes[n].children.length<lamps.length)boxes[n].append(document.createElement('i'));
lamps.forEach((c,i)=>{const s=boxes[n].children[i].style;const v=c.slice(0,3).map(x=>Math.min(255,(x+c[3])*3.3|0));
s.background=`rgb(${v})`;s.boxShadow=Math.max(...v)>60?`0 0 8px rgb(${v})`:''})})}
catch{document.getElementById('lost').textContent='This program is stopped.'}
setTimeout(look,60)}look()</script></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--white", action="store_true", help="strips with a white LED")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--secret", help="for a test: the order and the lengths, as GRB,150,60")
    chosen = parser.parse_args()
    if chosen.secret:
        order, *lengths = chosen.secret.split(",")
        lengths = list(map(int, lengths))
    else:
        order = "".join(random.choice(list(itertools.permutations(
            "RGBW" if chosen.white else "RGB"))))
        lengths = [random.randint(100, 300), random.randint(30, 100)]
    about = [round(length / 10) * 10 for length in lengths]
    page = (PAGE.replace("TYPE", "SK6812 RGBW" if len(order) == 4 else "WS2812B")
            .replace("ABOUT1", str(about[0])).replace("ABOUT2", str(about[1]))).encode()
    strips = [Strip(first, lamps, order) for first, lamps in zip(FIRST_UNIVERSES, lengths)]
    controller = FakeController(len(order))

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                body, kind = page, "text/html; charset=utf-8"
            elif self.path == "/strips":
                universes = controller.universes()
                body = json.dumps([strip.colours(universes) for strip in strips]).encode()
                kind = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    address = f"http://127.0.0.1:{PAGE_PORT}"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PAGE_PORT), Handler)
        print(f"The strips are at {address}\nNow start Light Guard: python -m light_guard\n"
              "Ctrl+C stops the strips.", flush=True)
        if not chosen.no_browser:
            webbrowser.open(address)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        controller.stop()


if __name__ == "__main__":
    main()
