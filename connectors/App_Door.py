"""
connectors/App_Door.py - The full app's way into the engine: HTTP on this computer only.

Light Guard serves the app and checks the PIN, then passes on what the app asks
(light_guard/full_app.py), so this door has no PIN and listens on 127.0.0.1 only.

- GET  /state  what plays now, twice a second.
- GET  /pictures  the light of each deck, for its preview.
- POST /do     {"action": ..., "payload": {...}}, done by core/CommandRouter.py on the page "app".

A question older than TOO_LATE_S is thrown away: after a stuck moment, an old press would surprise.
"""
import asyncio
import json
import time
from typing import Any, Dict, List

from aiohttp import web

import core.AppCommands  # noqa: F401  registers the actions of the page "app"
import core.MusicCommands  # noqa: F401
import core.ChandelierCommands  # noqa: F401
import core.DeskCommands as DeskCommands
import core.LiveCommands  # noqa: F401
import core.ByHand as ByHand
import core.WhenCommands as WhenCommands
from core.SceneCommands import scene_state
from connectors.Light_Guard_Link import LightGuardLink

HOST, PORT = "127.0.0.1", 9012
TOO_LATE_S = 2.0        # Light Guard has stopped waiting
BIGGEST_REQUEST = 2_000_000


def app_state(mode_master: Any, link: LightGuardLink) -> Dict[str, Any]:
    now = time.time()
    status = mode_master.transitions.get_status()
    return {
        **link.state(now),
        "playing": what_plays(mode_master.segments_list),
        "calm": mode_master.calm.cover > 0.5,
        "bpm": round(float(mode_master.listener.bpm or 0.0), 1),
        "locked": bool(status.is_locked),
        "broken": dict(mode_master.broken_effects.reasons),
        "hears": WhenCommands.hears(mode_master),
        **scene_state(mode_master),
        "revision": mode_master.setup.revision,
        "chandelier": mode_master.hardware_profile,
        "live": ByHand.state(mode_master),
        "desk": DeskCommands.desk_state(mode_master),
    }


def what_plays(segments: Any) -> List[Dict[str, Any]]:
    """The effects on stage and the strips of each. During a change, the one that comes in."""
    strips: Dict[str, List[str]] = {}
    for segment in segments:
        effect = segment.target_mode_name if segment.is_in_transition else segment.activ_mode
        strips.setdefault(effect, []).append(segment.id)
    return [{"effect": effect, "strips": ids} for effect, ids in strips.items()]


class AppDoor:
    def __init__(self, mode_master: Any, host: str = HOST, port: int = PORT) -> None:
        self._mode_master = mode_master
        self._link = LightGuardLink(mode_master)
        self._host, self._port = host, port

    def application(self) -> web.Application:
        application = web.Application(client_max_size=BIGGEST_REQUEST, middlewares=[self._only_light_guard])
        application.router.add_get("/state", self._state)
        application.router.add_get("/pictures", self._pictures)
        application.router.add_post("/do", self._do)
        return application

    async def run(self) -> None:
        """Answer until cancelled."""
        runner = web.AppRunner(self.application(), access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner, self._host, self._port).start()
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()

    @web.middleware
    async def _only_light_guard(self, request: web.Request, handler: Any) -> web.StreamResponse:
        """A web site open in this computer's browser cannot send this header without our permission."""
        try:
            sent = float(request.headers["X-Sent"])
        except (KeyError, ValueError):
            return web.json_response({"applied": False, "message": "Not understood."}, status=403)
        if abs(time.time() - sent) > TOO_LATE_S:
            return web.json_response({"applied": False, "message": "Too late."}, status=408)
        return await handler(request)

    async def _state(self, request: web.Request) -> web.Response:
        return web.json_response(app_state(self._mode_master, self._link))

    async def _pictures(self, request: web.Request) -> web.Response:
        return web.Response(body=self._mode_master.decks.pictures(), content_type="application/octet-stream")

    async def _do(self, request: web.Request) -> web.Response:
        try:
            wish = json.loads(await request.text())
            action, payload = wish["action"], wish.get("payload", {})
            if not isinstance(action, str):
                raise TypeError(action)
        except (ValueError, KeyError, TypeError, AttributeError):
            return web.json_response({"applied": False, "message": "Not understood."}, status=400)
        result = await self._mode_master.process_instruction({"page": "app", "action": action, "payload": payload})
        return web.json_response({"result": result, "state": app_state(self._mode_master, self._link)})
