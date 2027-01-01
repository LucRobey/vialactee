# research/scoreboard: the live analyzer against the source of truth

One question per signal: how far is what the installation hears from what is really in the music?

    research/analyzer_trials/.venv/Scripts/python.exe -m research.scoreboard.scoreboard [--model NAME] [--reuse] [track ids]

About 2 minutes for 2 models on 20 tracks (5 workers). Writes `SCOREBOARD.md` (read this one) and `scores.json`
(every number, track by track). Recordings go to `output/` (not committed). Tests:
`python -m pytest research/tests/test_scoreboard_grading.py`.

Without `--model` it scores two models (`scoreboard.DEFAULT_MODELS`): `MultiBandOnsetAudioAnalyzer`, the main
analyzer of the installation since 2026-11-27, and `DyadicMetricalAudioAnalyzer`, the same model plus the half-beat
"sub-pulse", which was the main one until then. On this page and in the lab's reports, "production" means the
main analyzer. `--out FOLDER` writes the two files to another folder (one per research run).

| File | Role |
|---|---|
| `record.py` | plays one song through the production `Listener` with the 5 s look-ahead and records every slot of `listener.signals` at speaker time, plus a few existing signals to try as candidates |
| `grade.py` | the grading of each kind of signal: moments (hits, misses, false alarms), stretches (right while on, right while off, delay at the edges), levels (how well the curve is followed, and how late), tempo (right level, double, half) |
| `scoreboard.py` | runs the tracks, grades each signal of `config/music_signals.json` against the truth value it mirrors, grades the candidates |
| `report.py` | writes `SCOREBOARD.md` |
| `live_path.py` | replays the road live sound takes (Spotify, aux) next to the audio-file road, as it was until 2026-11-27 (the display loop stepped the analyzer) and as it is now (the connector steps it by the audio received, and the display loop collects the one-frame signals), and what a 30 FPS display loop sees of the one-frame flags; see `runs/live_path/LIVE_PATH.md` |
| `live_beat.py` | does the light land on the beat with live sound and no delay: 20 known songs, 10 new ones, a DJ mix, a rough room, through the real microphone connector; writes `runs/live_beat/scores.json` |
| `live_input.py` | does the live beat score as well through a real input (the computer's own sound, aux, USB) as from the files: plays the known songs in real time on an output; writes `runs/live_input/<input>.json` |
| `live_kick.py` | is the kick lit in time with live sound: `kick` and `kick_present` at the lamps on the open and the check songs; writes `runs/live_kick/scores.json` |
| `live_signals.py` | `snare`, `bar_position` and `breakdown` with live sound, at the lamps, on the open and the check songs; writes `runs/live_signals/scores.json` |
| `compare.py` | before and after of two models of one run: the gate, the new signals on open and check tracks, the cost per tick |

## A research run

A candidate is a class in `research/experiments/models/` that subclasses an analyzer and writes slots of
`self.signals`. One run, one folder under `runs/`, one command per step (`cycle.py`):

    PY -m research.scoreboard.cycle start <name> --signal <signal> [--idea M03]     opens runs/<date>_<name>/ with PLAN.md
    PY -m research.scoreboard.cycle grade <run> --candidate <Class>                 the open tracks, as often as needed: OPEN.md
    PY -m research.scoreboard.cycle check <run> --candidate <Class>                 the check tracks, once: CHECK.md
    PY -m research.scoreboard.cycle close <run> --verdict propose|archive --summary "..."
    PY -m research.scoreboard.cycle decide <run> --decision approved|refused        the owner's answer

`PY` is `research/analyzer_trials/.venv/Scripts/python.exe`. The step-by-step procedure for an agent working
alone is `.agents/skills/vialactee-researcher/SKILL.md`.

- **The baseline** of every run (`cycle.BASELINE`, "production" in `OPEN.md`, `CHECK.md` and `STATUS.md`) is the
  main analyzer, `MultiBandOnsetAudioAnalyzer`.
- **Open and check tracks** are listed in `split.json`: 10 open tracks (the odd numbers) and 10 check tracks (the
  even numbers). The list is provisional: it is the owner's to fix. `grade`
  never plays the check tracks. `check` gives one number per signal and no track detail, and freezes the run:
  a new idea is a new run. The track detail of a check is kept in `output/check/` (not committed).
- **The gate**: no signal production already has may lose more than 1 point on average (`compare.GATE_MARGIN`,
  a proposal). It is applied on the open tracks at every grade and on the check tracks at the check.
- **Findings**: every run closes with a `FINDINGS.md` for the owner (what was found, the mathematics, a worked
  moment, what was tried, what is open); `close` writes its skeleton and refuses to close while a `TODO` is left.
- **A proposal** needs a passed check; `close` writes the skeleton of `PROPOSAL.md` with the numbers and refuses
  to close while a `TODO` is left. A proposed run appears in `research/INBOX.md` until `decide`.
- Production recordings are reused between grades while `music/` and the grading tools are unchanged.
- `run.json` in each run folder is the record the tools read.

| File | Role |
|---|---|
| `cycle.py` | the steps of a run |
| `split.json` | the open and the check tracks |
| `run_chart.py` -> `runs/<run>/TRACKS_<signal>.png`, `TRACKS.md` | the owner's chart after a check: each of the 20 songs, before and now (refuses a run not yet checked) |
| `status.py` -> `STATUS.md` | where every signal stands and every run made (rebuilt by `close` and `decide`) |
| `BACKLOG.md` | the work list, kept by hand: what to work on next and what is blocked |

`runs/2026-11-27_bands_kick/` is the first run, done by hand before the tool existed; its `tune_kick.py` shows
how to try many settings on one recording. `compare.py` still writes a full before/after of a scoreboard run
that holds two models.

## Rules of the grading

- Everything is compared on the song's own clock, at speaker time: frame k of the run is the music heard at
  k / 60 s minus the look-ahead.
- **Checked truth** counts only truth allowed to grade (levels H, A, M2, X of `research/truth/README.md`).
  **All truth** adds what one tool alone says (M1) and is indicative. Weak truth (W) is never used, for moments and for stretches alike
  (the build-ups and the possible drops of `research/truth/buildups.py` are W). A moment reported on a truth value
  that may not grade is ignored, not counted as a false alarm.
- A beat reported inside a no-beat stretch is not graded.
- A stretch signal (silence, no beat, kick present) is graded only on tracks where the truth has such a stretch. On the
  other tracks a wrong "on" costs nothing: a known gap, to be measured by hand for now.
- A stretch signal is summarised by its balanced score: the average of "right while on" and "right while off",
  so a signal stuck on one answer gets 50.
- Levels are compared on shape only (correlation at the best lag within 1 s), because the truth is in dB and
  the live values are between 0 and 1. The lag is tried in steps of 50 ms, so a delay of 50 ms or more costs little
  or nothing in the score: read the delay column too.
- A level measured on a separated stem is one tool's opinion (M1). Since 2026-12-01 the kick level (`curves.kick_db`)
  is measured by two separation models; it is graded as checked only on the moments where they agree
  (`curves.kick_agree`), and only on a track where they agree on at least a quarter of the audible time
  (`scoreboard.AGREED_CURVES`, `AGREED_MIN_SHARE`). 18 of the 20 tracks pass; Sugar and Sucker for Pain do not. Since 2026-12-22 the level of the whole drum stem
  (`curves.stem_drums_db`) is graded the same way, with `curves.drums_agree`, and so are the bass, the voice and the other instruments
  (`curves.stem_bass_db`, `stem_vocals_db`, `stem_other_db`).
- `vocal_present` (someone sings, yes or no) is graded the same way since 2026-12-22: as checked only on the moments where both
  separation models give the same answer, and only on a track with at least 5 s of each answer (`scoreboard.AGREED_PRESENCE`,
  `AGREED_MIN_S`). For the owner a voice reported where there is none is the worse mistake: read `when_off` before `when_on`.
- A truth curve has 20 values a second and a run 60: each truth value is compared with the mean of the three frames
  around its instant (the one before, the one at it, the one after). Until 2026-11-29 it was the frame at the instant
  and the two after it, which favoured a signal 17 ms late; level scores in the records of earlier runs were made that
  way and are not comparable with today's.
- Tolerances (50 ms for a hit, 0.5 s for a drop, 2 s for a section change, 4% for tempo) are proposals, not
  owner decisions.

## Candidates

Some existing signals are close to an empty slot without meaning quite the same thing. They are graded as if
they filled it, to tell cheap wins from real research: the beat tag as kick / snare / hat, "not locked" and low
beat trust as `no_beat`, the 16 bands grouped as bass / mid / high, sudden rises of the lowest band as kicks, the lowest band as
`kick_level`, the "song change" flag as `section_change`.
