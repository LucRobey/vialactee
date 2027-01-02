"""The same two rules with no look-ahead (the music is analysed as it is heard), on the 20 songs. After the check."""
import json, os
from multiprocessing import Pool
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import REPO, TRACKS

def job(a):
    model, tid, path = a
    from research.benchmarks.run_benchmark import load_model_class
    from research.scoreboard.record import record_track
    from tools.choreography_probe import load_audio_mono
    r = record_track(load_audio_mono(path), analyzer_class=load_model_class(model, str(REPO)), lookahead=0.0)
    return model, tid, grade.rising_edges(r["section_change"], 60.0).tolist(), float(r["frame_ms"])

if __name__ == "__main__":
    jobs = [(m, t["id"], os.path.join(REPO, TRACKS["audio_dir"], t["file"])) for m in ("MultiBandOnsetAudioAnalyzer", "NewPartAudioAnalyzer") for t in TRACKS["tracks"]]
    with Pool(5) as p: got = p.map(job, jobs, chunksize=1)
    for m in ("MultiBandOnsetAudioAnalyzer", "NewPartAudioAnalyzer"):
        f = {}
        for mm, tid, marks, ms in got:
            if mm == m:
                it = json.load(open(f"research/truth/tracks/{tid}.json", encoding="utf-8"))["sections"]["items"]
                q = grade.event_score(marks, [i["t"] for i in it], 2.0, [i["level"] != "W" for i in it]); f[tid] = (100 * q["f1"], ms)
        print(m, "open %.1f check %.1f" % tuple(np.mean([v[0] for k, v in f.items() if int(k) % 2 == o]) for o in (1, 0)), {k: round(v[0]) for k, v in f.items()})
