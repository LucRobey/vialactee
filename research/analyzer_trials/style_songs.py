"""160 songs whose style is known, for run_style.py: 40 each of rock and roll, pop, electro and techno, one per artist, from the MTG-Jamendo list
(https://github.com/MTG/mtg-jamendo-dataset, style tags given by the artists, Creative Commons songs; download approved by the owner on 2027-01-01).
The choice is fixed by GROUPS and a hash of the track number, before any answer of the network. Odd places set the weights ("set"), even places check ("check").
Writes output/style_songs/list.json and <style> <track>.mp3 (not committed).     PY research/analyzer_trials/style_songs.py"""
import hashlib, json, time, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "output" / "style_songs"
LIST = "https://raw.githubusercontent.com/MTG/mtg-jamendo-dataset/master/data/autotagging_genre.tsv"
ROCK = {"rock", "rocknroll", "hardrock", "classicrock", "alternativerock", "punkrock", "indierock", "bluesrock"}
POP = {"pop", "synthpop", "electropop", "poprock", "popfolk", "indiepop", "instrumentalpop"}
ELECTRO = {"house", "trance", "dance", "edm", "deephouse", "club", "electrohouse", "progressivehouse"}
ANY_ELECTRONIC = ELECTRO | {"electronic", "electronica", "techno", "minimal", "ambient", "downtempo", "chillout", "industrial", "drumnbass", "dubstep"}
GROUPS = {
    "techno": lambda s: "techno" in s and not s & (ROCK | POP | ELECTRO),
    "electro": lambda s: s & ELECTRO and not s & (ROCK | POP | {"techno", "minimal"}),
    "pop": lambda s: "pop" in s and not s & (ROCK | ANY_ELECTRONIC | {"poprock", "popfolk", "hiphop", "rap"}),
    "rock and roll": lambda s: s & ROCK and not s & (POP | ANY_ELECTRONIC),
}
EACH = 40


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
        return r.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [l.split("\t") for l in get(LIST).decode("utf-8").splitlines()[1:]]
    rows = [(int(r[0][6:]), r[1], float(r[4]), {t.split("---")[1] for t in r[5:]}) for r in rows]
    rows = sorted((r for r in rows if 120 < r[2] < 480), key=lambda r: hashlib.sha256(str(r[0]).encode()).hexdigest())
    used, chosen = set(), []
    for style, fits in GROUPS.items():
        n = 0
        for track, artist, _, tags in rows:
            if n == EACH:
                break
            if artist in used or not fits(tags):
                continue
            dest = OUT / f"{style} {track}.mp3"
            if not dest.exists():
                try:
                    b = get(f"https://mp3d.jamendo.com/download/track/{track}/mp32")
                except OSError as e:
                    print("no file", track, e, flush=True); continue
                if len(b) < 500000:
                    print("too small", track, len(b), flush=True); continue
                dest.write_bytes(b); time.sleep(0.3)
            used.add(artist); n += 1
            chosen.append({"track": track, "artist": artist, "style": style, "tags": sorted(tags), "use": "set" if n % 2 else "check"})
        print(style, n, flush=True)
    (OUT / "list.json").write_text(json.dumps(chosen, indent=1), encoding="utf-8")
    print(len(chosen), "songs,", round(sum(f.stat().st_size for f in OUT.glob("*.mp3")) / 1e6), "MB")


if __name__ == "__main__":
    main()
