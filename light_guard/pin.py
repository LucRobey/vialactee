"""The PIN of the page. It is made at the first start and kept in a private file.

Delete config/page_pin.json to get a new PIN: every phone must then enter it.
"""
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "config" / "page_pin.json"
WRONG_PINS_ALLOWED = 10
WAIT_S = 60


class Pin:
    def __init__(self, file=FILE):
        self.pin, secret = _read(file) or _make(file)
        self._pass = hmac.new(secret.encode(), self.pin.encode(), hashlib.sha256).hexdigest()
        self._lock = threading.Lock()
        self._wrong = 0
        self._wait_until = 0.0

    def enter(self, pin):
        """Returns (pass for this phone or None, seconds to wait before trying again).

        Wrong PINs are counted for everybody together: changing address does not help
        to guess. Phones that already have their pass are never stopped.
        """
        with self._lock:
            now = time.perf_counter()
            if now < self._wait_until:
                return None, int(self._wait_until - now) + 1
            if isinstance(pin, str) and _same(pin, self.pin):
                self._wrong = 0
                return self._pass, 0
            self._wrong += 1
            if self._wrong < WRONG_PINS_ALLOWED:
                return None, 0
            self._wrong = 0
            self._wait_until = now + WAIT_S
            return None, WAIT_S

    def is_pass(self, value):
        return _same(value, self._pass)


def _same(a, b):
    return hmac.compare_digest(a.encode("utf-8", "replace"), b.encode())


def _read(file):
    try:
        saved = json.loads(Path(file).read_text(encoding="utf-8"))
        pin, secret = saved["pin"], saved["secret"]
        good = re.fullmatch("[0-9]{4,8}", pin) and len(secret) >= 32
        return (pin, secret) if good else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _make(file):
    pin, secret = f"{secrets.randbelow(10000):04d}", secrets.token_hex(16)
    try:
        Path(file).write_text(json.dumps({"pin": pin, "secret": secret}), encoding="utf-8")
    except OSError:         # the page still works, with another PIN at the next start
        pass
    return pin, secret
