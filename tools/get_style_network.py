"""Puts the network that hears the style of music (music/StyleSignal.py) in ~/.vialactee, once per computer: 18 MB, outside Git.

Discogs-EffNet, Music Technology Group, Universitat Pompeu Fabra, CC BY-NC-SA 4.0: free, not for sale.
    python tools/get_style_network.py
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music.StyleSignal import NETWORK  # noqa: E402

URL = "https://essentia.upf.edu/models/feature-extractors/discogs-effnet/discogs-effnet-bsdynamic-1.onnx"
SHA256 = "a280825b334797cf677939db8cd5762c0392aedd0ca6415dbc1cd083f045e43c"


def main() -> int:
    if NETWORK.is_file() and hashlib.sha256(NETWORK.read_bytes()).hexdigest() == SHA256:
        print(f"already there: {NETWORK}")
        return 0
    with urllib.request.urlopen(URL, timeout=120) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        print("the file received is not the expected one: nothing written")
        return 1
    NETWORK.parent.mkdir(parents=True, exist_ok=True)
    NETWORK.write_bytes(data)
    print(f"written: {NETWORK}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
