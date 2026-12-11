"""Christmas Street on songs the truth does not cover: September (drums) and a drumless song standing in for a carol.

Builds a clip for the clip page, hearing today's analyzer, and checks the canes against the kicks the mode heard.
From the repository root:
    PYTHONPATH=. research/analyzer_trials/.venv/Scripts/python.exe research/choreography/runs/Christmas_street_mode/songs.py
"""
import numpy as np

from research.choreography import pictures
from research.choreography.build_clips import REPO, TRACKS, Passage, feeds_clip
from research.choreography.candidates.Christmas_street_mode import Christmas_street_mode
from research.choreography.layout import load_layout
from research.choreography.render import CLIP_FPS
from tools.choreography_probe import load_audio_mono

SONGS = (("september", "September.mp3", 40.0, 24.0), ("auvergnat", "Chanson pour l'auvergnat.mp3", 30.0, 24.0))
LOG = []


class Watched(Christmas_street_mode):
    """The mode, noting what the first inner pillar heard and did."""

    def on_frame(self, ctx, dt):
        before, step = self.climbs, self.clock.step
        super().on_frame(ctx, dt)
        if self.spatial.seg_id == "v2":
            sig = self.listener.signals
            LOG.append((float(sig.kick or 0.0), self.climbs - before, self.heard.drumless, self.heard.no_beat, self.clock.step - step))


if __name__ == "__main__":
    layout = load_layout()
    v2 = next(s for s in layout.segments if s.seg_id == "v2")
    for name, file, start, dur in SONGS:
        LOG.clear()
        path = REPO / TRACKS["audio_dir"] / file
        p = Passage({"id": name, "file": file, "group": None}, load_audio_mono(str(path)), layout, start, dur, [],
                    np.zeros(int(dur * CLIP_FPS), dtype=bool), 0.25, path)
        dest = feeds_clip(p, "Christmas_street_mode", Watched, {"today": None})
        n = int(dur * CLIP_FPS)
        log = np.array(LOG[-n:], dtype=float)
        frames = np.fromfile(dest / "today.bin", dtype=np.uint8).reshape(n, layout.total, 3)
        cane = frames[:, v2.offset : v2.offset + v2.size].astype(int)
        moved = np.r_[False, np.abs(np.diff(cane, axis=0)).max(axis=(1, 2)) > 20]
        kicks = np.flatnonzero(log[:, 0] > 0)
        climbed = log[:, 1] > 0
        steps = np.flatnonzero(log[:, 4] > 0)
        print(f"{name}: heard kicks {len(kicks)}, climbs {int(climbed.sum())}, kicks with a climb on the same frame "
              f"{int(climbed[kicks].sum())}, with moving stripes on that frame {int((climbed & moved)[kicks].sum())}; "
              f"kick away {log[:, 2].mean():.0%}, no beat {log[:, 3].mean():.0%}; garland swaps {len(steps)}, "
              f"longest wait {np.diff(np.r_[0, steps, n]).max() / CLIP_FPS:.1f} s; longest wait between climbs "
              f"{np.diff(np.r_[0, np.flatnonzero(climbed), n]).max() / CLIP_FPS:.1f} s")
        k = int(kicks[len(kicks) // 2]) if len(kicks) else n // 2
        pictures.contact_sheet(frames, layout, [("before", k - 2), ("kick", k), ("+50 ms", k + 3), ("+150 ms", k + 9)],
                               dest / "sheet.png", name)
