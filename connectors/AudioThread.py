"""
connectors/AudioThread.py - One thread that opens and closes the sound card, so that the lights never wait for it.

Opening an input takes up to a second on Windows, and closing one whose cable was pulled may never return. Every call
is made on the same thread, because some Windows sound drivers refuse a stream touched from another one. A call that
does not return in time is given up with its thread, and the next call gets a new one.
"""
import asyncio
import queue
import threading
from typing import Any, Callable, Optional


class AudioThread:
    def __init__(self) -> None:
        self._calls: Optional["queue.SimpleQueue[Any]"] = None

    async def run(self, call: Callable[..., Any], *args: Any, timeout: float, late: Optional[Callable[[Any], None]] = None) -> Any:
        """The result of `call(*args)`. After `timeout` seconds raises TimeoutError; a result that comes later goes to `late`."""
        if self._calls is None:
            self._calls = queue.SimpleQueue()
            threading.Thread(target=self._work, args=(self._calls,), name="AudioThread", daemon=True).start()
        loop = asyncio.get_running_loop()
        answer: "asyncio.Future[Any]" = loop.create_future()

        def deliver(result: Any, error: Optional[BaseException]) -> None:
            if not answer.done():
                answer.set_exception(error) if error is not None else answer.set_result(result)
            elif error is None and late is not None:
                self._send(late, result)

        def job() -> None:
            result, error = None, None
            try:
                result = call(*args)
            except Exception as exc:
                error = exc
            try:
                loop.call_soon_threadsafe(deliver, result, error)
            except RuntimeError:            # the program has stopped meanwhile
                pass

        self._calls.put(job)
        try:
            return await asyncio.wait_for(answer, timeout)
        except asyncio.TimeoutError:
            self.stop()
            raise TimeoutError("The sound card does not answer") from None

    @staticmethod
    def _send(call: Callable[[Any], None], result: Any) -> None:
        threading.Thread(target=call, args=(result,), daemon=True).start()

    def stop(self) -> None:
        """Lets the thread end after the calls it already has."""
        if self._calls is not None:
            self._calls.put(None)
            self._calls = None

    @staticmethod
    def _work(calls: "queue.SimpleQueue[Any]") -> None:
        while (job := calls.get()) is not None:
            job()
