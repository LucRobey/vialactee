"""The clip page of the choreography lab, with only the clips built by build.py here."""
from research.choreography import clip_server
_all = clip_server.list_clips
clip_server.list_clips = lambda *a, **k: [c for c in _all(*a, **k) if c["id"].endswith("_Stalagmites_hat")]
clip_server.waiting_queue = lambda *a, **k: {"waiting": []}
if __name__ == "__main__":
    print("http://127.0.0.1:8768", flush=True)
    clip_server.ThreadingHTTPServer(("127.0.0.1", 8768), clip_server.Handler).serve_forever()
