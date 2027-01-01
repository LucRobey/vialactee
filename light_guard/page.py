"""The simple page, for a phone. Served by Light Guard, so it works with a stuck app.

Buttons say what they want ("Blackout on"), never "the other way round": pressing
twice, or on two phones, cannot do the opposite.
"""
import json
import socket
import sys
import threading
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from light_guard import full_app as app_files

FOLDER = Path(__file__).parent
FILES = {       # open to everyone on the Wi-Fi: nothing private in them
    "/": ("page.html", "text/html; charset=utf-8"),
    "/shared.css": ("shared.css", "text/css; charset=utf-8"),
    "/shared.js": ("shared.js", "text/javascript; charset=utf-8"),
}
COOKIE = "light_guard_pass"
COOKIE_S = 30 * 24 * 3600
BIGGEST_REQUEST = 2000
CONNECTIONS = 40            # more are refused: phones must not slow down the light
COLOURS = 48                # in the band of light at the top of the page
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; style-src 'self' 'unsafe-inline'; "
                               "script-src 'self' 'unsafe-inline'; connect-src 'self'; "
                               "img-src 'self' data:; font-src 'self'; frame-ancestors 'none'",
}


class Desk:
    """What the page can see and do."""

    def __init__(self, guard, light, app, simulated=lambda: False, keeper=None):
        self._keeper = keeper       # None when the app was started by itself
        self._simulated = simulated
        self._guard = guard
        self._light = light
        self._app = app

    def state(self):
        light = self._light
        now = time.perf_counter()
        return {
            "clock": time.time(),
            "blackout": light.blackout,
            "plain": light.plain_pressed,
            "checking": light.check is not None,
            "playing": light.app_is_playing(now),
            "master": light.brightness,
            "limit": light.brightness_limit,
            "lamps": self._guard.lamps_answer(now),
            "simulated": self._simulated(),
            "colours": band(self._guard.sent, light.brightness_limit),
            "app": self._app.state(),
            "gave_up": self._gave_up(),
        }

    def do(self, wish):
        """Do one thing, such as {"blackout": true}. Returns why not, or ""."""
        if not isinstance(wish, dict) or len(wish) != 1:
            return "Not understood."
        [(name, value)] = wish.items()
        light = self._light
        if name == "blackout" and isinstance(value, bool):
            light.blackout = value
        elif name == "plain" and isinstance(value, bool):
            light.press_plain(value)
        elif name == "restart" and value is True:
            if self._gave_up():             # a second press must not stop the app that starts
                self._keeper.restart()
        elif name == "master" and type(value) is int:
            light.set_brightness(value)
        elif name == "place" and isinstance(value, str):
            why_not = self._ask_app("start_storage_place", name=value)
            if not why_not:
                light.plain_pressed = False     # choosing a place is asking to see it
            return why_not
        elif name == "tap" and type(value) in (int, float):
            return self._ask_app("tap_beat", at=value)
        elif name == "auto" and value is True:
            return self._ask_app("auto_beat")
        else:
            return "Not understood."
        return ""

    def _gave_up(self):
        """The app stopped too often: it stays stopped until a person asks for it."""
        return self._keeper is not None and self._keeper.gave_up

    def _ask_app(self, action, **payload):
        result = self._app.ask(action, **payload)
        if result is None:
            return "The app does not answer."
        if result.get("applied"):
            return ""
        if result.get("reason") == "sound_not_live":
            return "Tap only works with live sound."
        return result.get("message") or "The app refused."


def band(sent, limit):
    """A few of the lamps, as sent, made brighter to be seen on a phone."""
    if not sent:
        return []
    lamps = np.frombuffer(sent, np.uint8).reshape(-1, 3)
    chosen = lamps[np.linspace(0, len(lamps) - 1, COLOURS).astype(int)]
    bright = np.minimum(255, chosen * (100 / max(limit, 1))).astype(np.uint8)
    return [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in bright.tolist()]


def page_server(desk, pin, port, address="", patch_desk=None, full_app=None):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 10            # a silent phone gives its place back

        def do_GET(self):
            private = {"/state": desk.state}
            if patch_desk:
                private |= {"/patch/state": patch_desk.state, "/patch/lists": patch_desk.lists}
            if self.path == "/patch":       # its place before the page Sound and lamps
                self._send(302, b"", "text/plain", {"Location": "/app/#devices"})
            elif full_app and self.path.startswith("/app"):
                self._get_app(self.path)
            elif self.path in FILES:
                name, kind = FILES[self.path]
                self._send(200, (FOLDER / name).read_bytes(), kind)
            elif self.path not in private:
                self._json(404, {})
            elif self._has_pass():
                self._json(200, private[self.path]())
            else:
                self._json(401, {})

        def do_POST(self):
            if full_app and self.path.startswith("/app/engine/"):
                self._post_engine()
                return
            wish = self._read_json()
            if wish is None:
                self.close_connection = True
                self._json(400, {})
            elif self.path == "/pin":
                self._enter(wish.get("pin") if isinstance(wish, dict) else None)
            elif self.path == "/app/show" and full_app and self._has_pass():
                self._json(200, {"why_not": full_app.show(wish)})
            elif self.path not in ("/do", "/patch/do", "/app/show"):
                self._json(404, {})
            elif self._has_pass() and self.path == "/patch/do":
                self._json(200, patch_desk.do(wish) if patch_desk else {})
            elif self._has_pass():
                why_not = desk.do(wish)
                self._json(200, {"why_not": why_not, "state": desk.state()})
            else:
                self._json(401, {})

        def _get_app(self, path):
            """The files are open to everyone, like the simple page. The rest needs the PIN."""
            if path == "/app":
                self._send(302, b"", "text/plain", {"Location": "/app/"})
            elif path in ("/app/strips", "/app/picture", "/app/limits") or path.startswith("/app/engine/"):
                if not self._has_pass():
                    self._json(401, {})
                elif path == "/app/strips":
                    self._json(200, full_app.strips())
                elif path == "/app/limits":
                    self._json(200, full_app.limits())
                elif path == "/app/picture":
                    self._send(200, full_app.picture(), "application/octet-stream")
                else:
                    self._send_engine("GET")
            elif found := app_files.page_file(path.removeprefix("/app/")):
                self._send(200, *found)
            else:
                self._json(404, {})

        def _post_engine(self):
            if not self._has_pass():
                self.close_connection = True        # its content was not read
                self._json(401, {})
                return
            body = self._read_body(app_files.BIGGEST_REQUEST)
            if body is None:
                self.close_connection = True
                self._json(400, {})
            else:
                self._send_engine("POST", body)

        def _send_engine(self, method, body=None):
            path = self.path.removeprefix("/app/engine")
            code, answer = full_app.ask_engine(method, path, body)
            binary = path == "/pictures" and code == 200
            self._send(code, answer, "application/octet-stream" if binary else "application/json")

        def _enter(self, typed):
            card, wait = pin.enter(typed)
            if card is None:
                self._json(403, {"wait": wait})
            else:
                self._json(200, {}, {"Set-Cookie": f"{COOKIE}={card}; Max-Age={COOKIE_S}; "
                                                   "Path=/; HttpOnly; SameSite=Strict"})

        def _has_pass(self):
            try:
                card = SimpleCookie(self.headers.get("Cookie", "")).get(COOKIE)
            except CookieError:
                return False
            return card is not None and pin.is_pass(card.value)

        def _read_json(self):
            try:
                return json.loads(self._read_body(BIGGEST_REQUEST) or b"")
            except (ValueError, RecursionError):
                return None

        def _read_body(self, biggest):
            # Another web site cannot send this type to us without asking first.
            if self.headers.get_content_type() != "application/json":
                return None
            try:
                size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return None
            return self.rfile.read(size) if 0 < size <= biggest else None

        def _json(self, code, value, headers=()):
            self._send(code, json.dumps(value).encode(), "application/json", headers)

        def _send(self, code, body, kind, headers=()):
            self.send_response(code)
            for name, value in {**HEADERS, **dict(headers), "Content-Type": kind,
                                "Content-Length": str(len(body))}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        # On Windows, "reuse" would let two programs take the same port.
        allow_reuse_address = sys.platform != "win32"
        places = threading.BoundedSemaphore(CONNECTIONS)

        def process_request(self, request, client_address):
            if not self.places.acquire(blocking=False):
                self.shutdown_request(request)
                return
            try:
                super().process_request(request, client_address)
            except BaseException:
                self.places.release()
                raise

        def process_request_thread(self, request, client_address):
            try:
                super().process_request_thread(request, client_address)
            finally:
                self.places.release()

        def handle_error(self, request, client_address):
            # A phone that leaves in the middle of an answer is not a problem.
            if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
                super().handle_error(request, client_address)

    return Server((address, port), Handler)


def own_address():
    """This computer's address on the network that the phones use, most likely."""
    # Connecting a UDP socket sends nothing: it only picks our address.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def open_page(desk, pin, port, patch_desk=None, full_app=None):
    """Start the page. Returns what to tell in the window: the light goes on anyway."""
    try:
        server = page_server(desk, pin, port, patch_desk=patch_desk, full_app=full_app)
    except OSError as error:
        return f"NO PAGE for the phone: port {port} cannot be used ({error})."
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return (f"The app, on this computer: http://127.0.0.1:{port}/app/\n"
            f"The app, on another one: http://{own_address()}:{port}/app/\n"
            f"Page for the phone: http://{own_address()}:{port}   PIN: {pin.pin}")
