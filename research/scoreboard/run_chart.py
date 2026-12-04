"""Before and after, song by song: one chart per target signal of a music lab run, on all 20 truth songs.

For the owner, at the end of every cycle (asked on 2026-12-04): for each song, the score production had when the run
started ("before") and the candidate's score ("now"), the 10 open songs and the 10 check songs apart.

It reads the run's own records: `runs/<run>/open_scores.json` (open songs) and the hidden check record
`output/check/<run>.json` (check songs). It refuses a run that has not been checked: while a run is open, the
song-by-song detail of the check songs must stay hidden from the researcher (it would turn them into tuning songs).
Once checked, the run is frozen and the detail can be shown.

Writes, in the run folder: `TRACKS_<signal>.png` (the chart) and `TRACKS.md` (the same numbers as a table).

    PY -m research.scoreboard.run_chart <run>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from research.scoreboard import compare  # noqa: E402
from research.scoreboard.cycle import BASELINE, HIDDEN, RUNS, SPLIT, load  # noqa: E402

BEFORE, NOW = "#f47230", "#257de0"           # categorical slots 2 and 1 of the reference palette (validated pair)
INK, INK2, RULE = "#191919", "#666666", "#e5e5e5"


def _p(x: Optional[float]) -> str:
    return "-" if x is None else f"{100 * x:.1f}"


def _mean(v: List[Optional[float]]) -> Optional[float]:
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def rows_for(signal: str, opened: dict, checked: dict, candidate: str) -> list:
    rows = []
    for part, result in (("open", opened), ("check", checked)):
        base, cand = result["models"][BASELINE], result["models"][candidate]
        for t in SPLIT[part]:
            name = result["tracks"][t]["file"].rsplit(".", 1)[0]
            rows.append({"id": t, "name": f"{t} {name[:30]}", "part": part,
                         "before": compare._score(base[t]["signals"][signal]),
                         "now": compare._score(cand[t]["signals"][signal])})
    return rows


def draw(signal: str, rows: list, run: str, path: Path) -> None:
    n = len(rows)
    fig, ax = plt.subplots(figsize=(9.0, 0.36 * n + 1.9), dpi=150)
    fig.patch.set_facecolor("white")
    ys = []
    y = 0.0
    for i, r in enumerate(rows):
        if i and r["part"] != rows[i - 1]["part"]:
            y += 0.8                                                     # a gap between the open and the check songs
        ys.append(y)
        y += 1.0
    for r, yy in zip(rows, ys):
        b, c = r["before"], r["now"]
        if b is not None and c is not None:
            ax.plot([100 * b, 100 * c], [yy, yy], color="#bdbdbd", lw=2, zorder=1, solid_capstyle="round")
        if b is not None:
            ax.scatter(100 * b, yy, s=64, color=BEFORE, edgecolor="white", linewidth=2, zorder=3)
        if c is not None:
            ax.scatter(100 * c, yy, s=64, color=NOW, edgecolor="white", linewidth=2, zorder=4)
        note = ("was empty" if b is None else f"{100 * (c - b):+.1f}") if c is not None else "not graded"
        ax.text(102, yy, note, va="center", ha="left", fontsize=8, color=INK2)
    ax.set_yticks(ys, [r["name"] for r in rows], fontsize=8, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("score, 0 to 100", fontsize=8, color=INK2)
    ax.tick_params(axis="x", labelsize=8, colors=INK2)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=RULE, lw=1)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    for part in ("open", "check"):
        idx = [i for i, r in enumerate(rows) if r["part"] == part]
        if idx:
            label = "open songs (tuned on)" if part == "open" else "check songs (never tuned on)"
            ax.text(-0.01, ys[idx[0]] - 0.75, label, transform=ax.get_yaxis_transform(), ha="right", va="center",
                    fontsize=8, color=INK2, style="italic")
    o = [r for r in rows if r["part"] == "open"]
    k = [r for r in rows if r["part"] == "check"]
    def pair(part: list) -> str:
        b, c = _mean([r["before"] for r in part]), _mean([r["now"] for r in part])
        return f"{'empty' if b is None else _p(b)} before, {_p(c)} now"
    sub = f"mean of the open songs: {pair(o)}   |   mean of the check songs: {pair(k)}"
    height = 0.36 * n + 1.9
    top = lambda inches: 1.0 - inches / height                          # a height from the top, as a share
    fig.text(0.02, top(0.18), f"{signal}, song by song: before and now (run {run})", fontsize=11, color=INK,
             ha="left", va="top")
    fig.text(0.02, top(0.45), sub, fontsize=8, color=INK2, ha="left", va="top")
    handles = [plt.Line2D([], [], ls="", marker="o", ms=8, color=BEFORE), plt.Line2D([], [], ls="", marker="o", ms=8, color=NOW)]
    fig.legend(handles, ["before (production when the run started)", "now (the candidate)"], loc="upper left",
               bbox_to_anchor=(0.015, top(0.62)), ncol=2, frameon=False, fontsize=8, labelcolor=INK)
    fig.tight_layout(rect=(0, 0, 1, top(0.95)))
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: run_chart <run>")
    run = sys.argv[1]
    d = RUNS / run
    state = load(d)
    if state.get("check") is None:
        sys.exit(f"run {run} has not been checked yet: the song-by-song detail of the check songs stays hidden until then")
    checked_path = HIDDEN / f"{run}.json"
    if not checked_path.exists():
        sys.exit(f"{checked_path} is missing: it is written by 'cycle check' on this computer")
    opened = json.loads((d / "open_scores.json").read_text(encoding="utf-8"))
    checked = json.loads(checked_path.read_text(encoding="utf-8"))
    candidate = state["check"]["candidate"]
    lines = [f"# Song by song: before and now (run `{run}`)", "",
             f"Before: production (`{BASELINE}`) when the run started. Now: the candidate `{candidate}`. Scores 0 to 100; "
             "a dash means nothing was graded (an empty slot, or no truth for it on that song).", ""]
    for signal in state["signals"]:
        rows = rows_for(signal, opened, checked, candidate)
        png = d / f"TRACKS_{signal}.png"
        draw(signal, rows, run, png)
        lines += [f"## `{signal}`", "", f"![{signal}, song by song](TRACKS_{signal}.png)", "",
                  "| Song | Set | Before | Now | Change |", "|---|---|---|---|---|"]
        for r in rows:
            ch = "-" if r["before"] is None or r["now"] is None else f"{100 * (r['now'] - r['before']):+.1f}"
            lines.append(f"| {r['name']} | {r['part']} | {_p(r['before'])} | {_p(r['now'])} | {ch} |")
        lines.append("")
        print(f"wrote {png}")
    (d / "TRACKS.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {d / 'TRACKS.md'}")


if __name__ == "__main__":
    main()
