"""After the second listening (2026-12-30): both rules on the 20 songs, at the scoreboard's 2 s and at wider tolerances, and how late each mark is."""
import json
import numpy as np
from research.scoreboard import grade

RULES = (("today", "MultiBandOnsetAudioAnalyzer"), ("new", "NewPartAudioAnalyzer"))
EAR = ("04", "05", "06", "12", "13", "17")
SONGS = [f"{i:02d}" for i in range(1, 21)]


def score(folder, tid, tol):
    items = json.load(open(f"research/truth/tracks/{tid}.json", encoding="utf-8"))["sections"]["items"]
    hits = grade.rising_edges(np.load(f"research/scoreboard/output/{folder}/{tid}.npz", allow_pickle=True)["section_change"], 60.0)
    return grade.event_score(hits, [i["t"] for i in items], tol, [i["level"] != "W" for i in items])


for tol in (1.0, 2.0, 3.0, 4.0, 5.0):
    for name, folder in RULES:
        r = {k: score(folder, k, tol) for k in SONGS}
        mean = lambda ids: 100 * np.nanmean([r[k]["f1"] for k in ids])
        ear = [r[k] for k in EAR[:1] + EAR[2:4]]
        print(f"within {tol:.0f} s, {name:5s}: open {mean(SONGS[0::2]):.1f}  check {mean(SONGS[1::2]):.1f}  six songs judged by ear {mean(EAR):.1f}  second listening {mean(('04', '06', '12')):.1f}")
        if tol == 2.0:
            print("   ", {k: round(100 * r[k]["f1"]) for k in SONGS})
            print("    second listening, middle lateness ms:", [round(q["offset_ms"]) for q in ear])
