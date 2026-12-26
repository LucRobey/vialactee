"""The clip page of the choreography lab, with only the clips built here (the older waiting comparisons are not mentioned)."""
from research.choreography import clip_server
clip_server.waiting_queue = lambda *a, **k: {"waiting": []}
if __name__ == "__main__":
    print("http://127.0.0.1:8768", flush=True)
    clip_server.ThreadingHTTPServer(("127.0.0.1", 8768), clip_server.Handler).serve_forever()
