"""
connectors/Light_Guard_Link.py - Answers Light Guard, which serves the simple page.

Light Guard (light_guard/app_link.py) sends one question by UDP on this computer and gets one
answer: {"result": ..., "state": ...}. The few actions of the page go through the same CommandRouter
as the web app. A thread waits for the questions; the answers are made on the show's own loop, so a
stuck show does not answer and the page says so.
"""
import asyncio
import json
import logging
import socket
import sys
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

ADDRESS = ("127.0.0.1", 9011)
ACTIONS = ("start_storage_place", "tap_beat", "auto_beat")
TOO_LATE_S = 1.0        # Light Guard has stopped waiting: doing it now would surprise
SAMPLES_WITHIN_S = 2.0
HEARD_WITHIN_S = 3.0    # a short stop in the music is not "no sound"


class LightGuardLink:
    def __init__(self, mode_master: Any) -> None:
        self.mode_master = mode_master
        self._last_heard: Optional[float] = None

    async def run(self) -> None:
        """Answer until cancelled."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            if sys.platform == "win32":
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            sock.bind(ADDRESS)
            sock.settimeout(0.5)
            stop = threading.Event()
            thread = threading.Thread(target=self._serve, args=(sock, asyncio.get_running_loop(), stop), daemon=True)
            thread.start()
            try:
                await asyncio.Event().wait()
            finally:
                stop.set()
        finally:
            sock.close()

    def _serve(self, sock: socket.socket, loop: asyncio.AbstractEventLoop, stop: threading.Event) -> None:
        while not stop.is_set():
            try:
                message, sender = sock.recvfrom(65535)
            except (socket.timeout, ConnectionError):   # Windows: an earlier answer found nobody
                continue
            except OSError:                             # closed
                return
            try:
                question = json.loads(message)
                sent, action, payload = float(question["sent"]), question["action"], question["payload"]
                held = question.get("held") is True
            except (ValueError, KeyError, TypeError):
                continue
            work = self.answer_in_time(sent, action, payload, held)
            try:
                future = asyncio.run_coroutine_threadsafe(work, loop)
            except RuntimeError:                        # the show has ended
                work.close()
                return
            try:
                answer = future.result(TOO_LATE_S)
                if answer is not None:
                    sock.sendto(json.dumps(answer).encode(), sender)
            except Exception as exc:
                future.cancel()
                logger.debug("(LGL) No answer given to Light Guard: %r", exc)

    async def answer_in_time(self, sent: float, action: Any, payload: Any, held: bool = False) -> Optional[Dict[str, Any]]:
        """
        None, and nothing done, when the show was stuck and the question is now too old. It is checked here,
        on the show's loop, because up to Python 3.12 a cancelled question still runs when the loop is free again.
        """
        if abs(time.time() - sent) > TOO_LATE_S:
            return None
        self.mode_master.cues.hold(held)
        return await self.answer(action, payload)

    async def answer(self, action: Any, payload: Any) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        if action in ACTIONS:
            result = await self.mode_master.process_instruction(
                {"page": "live_deck", "action": action, "payload": payload})
        elif action is not None:
            result = {"applied": False, "message": "This action is not on the page."}
        return {"result": result, "state": self.state(time.time())}

    def state(self, now: float) -> Dict[str, Any]:
        master = self.mode_master
        return {
            "place": master._storage_place,
            "by_hand": master.decks.live.by_hand is not None,
            "places": list(master._storage_places),
            "sound": self.sound_heard(now),
            "tap": master.listener.tap_status(),
        }

    def sound_heard(self, now: float) -> bool:
        """True when sound arrives and was not silent in the last seconds."""
        listener = self.mode_master.listener
        heard = getattr(listener, "sound_heard", None)
        if isinstance(heard, bool):                     # the Listener's own rule, once it has one
            return heard
        arrived = getattr(listener, "last_audio_callback_time", None)
        if arrived is None or now - arrived > SAMPLES_WITHIN_S:
            self._last_heard = None
            return False
        if (listener.signals.loudness or 0.0) > 0.0:
            self._last_heard = now
        return self._last_heard is not None and now - self._last_heard <= HEARD_WITHIN_S
