"""Facts behind the findings: marks against the owner's answers, found / right / lateness, marks a minute. After the check."""
import json, os, sys
import numpy as np
from research.scoreboard import grade
SONGS = [f"{i:02d}" for i in range(1, 21)]
def times(folder, k):
    z = np.load(f"research/scoreboard/output/{folder}/{k}.npz", allow_pickle=True)
    return grade.rising_edges(z["section_change"], 60.0), len(z["beat"]) / 3600
T = {k: json.load(open(f"research/truth/tracks/{k}.json", encoding="utf-8"))["sections"]["items"] for k in SONGS}
for name, folder in (("today", "MultiBandOnsetAudioAnalyzer"), ("candidate", "NewPartAudioAnalyzer")):
    for group, songs in (("open", SONGS[::2]), ("check", SONGS[1::2]), ("ear songs", ["05", "13", "17"]), ("open, not by ear", ["01", "03", "07", "09", "11", "15", "19"])):
        r = [grade.event_score(times(folder, k)[0], [i["t"] for i in T[k]], 2.0, [i["level"] != "W" for i in T[k]]) for k in songs]
        hit = sum(round(q["found"] * q["n_truth"]) for q in r)
        print(f"{name:10s}{group:18s} f1 {100*np.mean([q['f1'] for q in r]):.1f}  found {hit}/{sum(q['n_truth'] for q in r)}  marks {sum(q['n_est'] for q in r)} ({sum(q['n_est'] for q in r)/sum(times(folder,k)[1] for k in songs):.2f} a minute)  right {np.nanmean([q['right'] for q in r]):.2f}  late {np.nanmedian([q['offset_ms'] for q in r]):.0f} ms")
answers = json.load(open(sys.argv[1]))
for name, folder in (("today", "MultiBandOnsetAudioAnalyzer"), ("candidate", "NewPartAudioAnalyzer")):
    for k in ("05", "13", "17"):
        m = {float(t): v for t, v in answers[k]["moments"].items()}
        said = []
        for t in times(folder, k)[0]:
            b = min(m, key=lambda x: abs(x - t))
            said.append((round(float(t), 1), m[b] if abs(b - t) <= 2.0 else "not heard"))
        print(name, k, said)
