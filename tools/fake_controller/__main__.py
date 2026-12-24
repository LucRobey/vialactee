"""Fake Art-Net LED controller. Start it with:

    python tools/fake_controller

Then send Art-Net to 127.0.0.2, port 6454. See docs/manuals/fake_controller.md.
"""
import argparse
import csv
import json
import socket
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from artnet_rules import ART_NET_PORT
from controller import Controller
from network import Receiver, open_socket

PAGE = Path(__file__).with_name("page.html")


def universe_list(text):
    """"1-4,8" becomes [1, 2, 3, 4, 8]."""
    numbers = set()
    for part in text.split(","):
        first, _, last = part.partition("-")
        numbers.update(range(int(first), int(last or first) + 1))
    if not numbers or not all(0 <= n <= 32767 for n in numbers):
        raise ValueError(text)
    return sorted(numbers)


def options():
    parser = argparse.ArgumentParser(description="Fake Art-Net LED controller")
    parser.add_argument("--universes", type=universe_list, default=[1, 2, 3, 4],
                        help="the universes it owns, such as 1-4 or 1,2,8")
    parser.add_argument("--channels", type=int, choices=(3, 4), default=3,
                        help="3 for RGB lamps, 4 for RGBW")
    parser.add_argument("--listen", default="127.0.0.2",
                        help="its address; 0.0.0.0 to receive from other computers")
    parser.add_argument("--max-rate", type=int, default=44,
                        help="pictures per second that it can take")
    parser.add_argument("--page-port", type=int, default=8017)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--record", type=Path,
                        help="write every accepted picture to this CSV file")
    return parser.parse_args()


def own_address(listen):
    if listen != "0.0.0.0":
        return listen
    # Connecting a UDP socket sends nothing: it only picks our address.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("2.255.255.254", ART_NET_PORT))
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def page_server(controller, port):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            if self.path == "/":
                self._send("text/html; charset=utf-8", PAGE.read_bytes())
            elif self.path == "/state":
                state = controller.state(time.perf_counter())
                self._send("application/json", json.dumps(state).encode())
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path == "/start-again":
                controller.start_again(time.perf_counter())
                self._send("application/json", b"{}")
            else:
                self.send_error(404)

        def _send(self, kind, body):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request, client_address):
            # Closing the page in the middle of an answer is not a problem.
            if not isinstance(sys.exc_info()[1], ConnectionError):
                super().handle_error(request, client_address)

    return Server(("127.0.0.1", port), Handler)


def main():
    chosen = options()
    record_file = None
    on_accept = None
    if chosen.record:
        record_file = open(chosen.record, "w", newline="", buffering=1)
        writer = csv.writer(record_file)
        writer.writerow(["time", "universe", "sequence", "length", "values"])

        def on_accept(now, message):
            writer.writerow([f"{now:.6f}", message.universe, message.sequence,
                             len(message.values), message.values.hex()])

    try:
        sock = open_socket(chosen.listen, ART_NET_PORT)
    except OSError as error:
        sys.exit(f"Cannot listen on {chosen.listen} port {ART_NET_PORT}: {error}\n"
                 "Is another fake controller or lighting program already open?")
    receiver = Receiver(sock)
    controller = Controller(chosen.universes, chosen.channels,
                            own_address(chosen.listen), chosen.max_rate,
                            on_accept=on_accept)
    controller.can_see_broadcast = receiver.can_see_broadcast

    try:
        server = page_server(controller, chosen.page_port)
    except OSError as error:
        sys.exit(f"Cannot show the page on port {chosen.page_port}: {error}\n"
                 "Try another one with --page-port.")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{chosen.page_port}/"
    print(f"Fake controller ready: send Art-Net to {chosen.listen}, port "
          f"{ART_NET_PORT}, universes {', '.join(map(str, chosen.universes))}.")
    print(f"Lamps and counts: {address}")
    print("Press Ctrl+C to stop.", flush=True)
    if not chosen.no_browser:
        webbrowser.open(address)

    try:
        while True:
            received = receiver.next(0.05)
            now = time.perf_counter()
            if received:
                data, (ip, port), broadcast = received
                controller.receive(data, ip, port, now, broadcast)
            else:
                controller.tick(now)
            for reply, ip in controller.due_replies(now):
                sock.sendto(reply, (ip, ART_NET_PORT))
    except KeyboardInterrupt:
        pass
    finally:
        sock.close()
        if record_file:
            record_file.close()


if __name__ == "__main__":
    main()
