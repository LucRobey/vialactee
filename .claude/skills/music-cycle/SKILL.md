---
name: music-cycle
description: Run one research cycle of the music lab on your own - pick a signal from the work list, build a candidate analyzer, grade it against the source of truth, and report what was found, the mathematics behind it, and a proposal or a clear reason for dropping it. Use when asked to run a cycle of the music lab, or with /music-cycle.
---

Run one cycle of the Vialactée music lab, alone, from start to finish.

1. Read `.agents/skills/vialactee-researcher/SKILL.md` and follow it exactly. It is the whole procedure: what to read first, what you may change, the six steps, when to stop.
2. Work on the line of `research/scoreboard/BACKLOG.md` named in the arguments below; if none is named, take the first line whose state is `open`.
3. Do not ask questions along the way. If something blocks you, follow section 5 of the procedure (stop, write what you found) rather than waiting.
4. Do not commit or push unless the arguments say so.
5. End with the report described in section 6 of the procedure: the result, what you found, the mathematics, what was tried and the proposal, written in the chat and not only in files.
6. Always end with the before-and-after chart of all 20 songs (the 10 open songs and the 10 check songs), one chart per target signal: run `research/analyzer_trials/.venv/Scripts/python.exe -m research.scoreboard.run_chart <run>` once the run is checked, show each `TRACKS_<signal>.png` to the owner with the file-sending tool, and put the mean before and now in the report. The owner asked for it on 2026-12-04. If the run stopped before its check, say there is no chart and why.

Arguments: $ARGUMENTS
