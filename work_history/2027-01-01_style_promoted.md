# [2027-01-01] `style` enters the main analyzer

> **Date:** 2027-01-01  
> **Session ID:** lab agent  
> **Agent / Model:** Claude  
> **Primary Goal:** A new signal, `listener.signals.style`: rock and roll, pop, electro, techno or other. Approved by the owner on 2027-01-01 ("yes").  
> **Status:** COMPLETED  
> **Commits:** branch `claude/project-thread-ab4f9n`  
> **Skills Used:** `blast-radius`  
> **Skill Friction:** none

## 1. Context
The method and its scores: `2027-01-01_style_techno.md`, `2027-01-01_style_live.md`, `2027-01-01_style_in_a_row.md` (M55).

## 2. Changes
- `music/StyleSignal.py` (new), called last by the main analyzer; `music/StyleRule.npz` (4 kB: bands, families, techno rule; made by `research/analyzer_trials/style_export.py`).
- `AudioIngestion.latest_audio`: the samples of the tick, for this signal only.
- `onnxruntime` in `requirements.txt`. The network (18 MB, CC BY-NC-SA 4.0) is in `~/.vialactee`, outside Git: `python tools/get_style_network.py`. Without either, the slot stays `None`.
- The list of signals has 37 entries: code, JSON, contract, governance test, skills, manuals. `STYLES` is exported by `music/api.py`.
- Truth: `research/truth/styles.json`, copied in the 20 truth files. It is the network's own group for the whole song, so it grades steadiness only; the owner's word on 17 and 20.
- The scoreboard keeps a style as its place in `STYLES`; `research/choreography/feeds.py` turns it back into a name.

## 3. What differs from the lab version
Nothing is asked of the network during 2 s of full silence: the last style is kept. An answer is used 0.5 s after the question.

## 4. Verification
- The owner's 69 songs in a row: same style as the lab version on 99.2% of 8,674 answers.
- 20 songs, with and without the look-ahead, before and after the change: 678,044 moments, every other signal identical.
- Scoreboard: 94 of 100 against the style of the whole song.
- The real program (`Main.py`, live input code, no lamp), four extracts of about 70 s without silence: rock after 12 s, electro 13.5 s after the change (4 s of "pop" on the way), rock again after 9 s. September, the last one, was still called rock after 65 s; the lab version says the same on that sound.
- Ticks there: 1.25 ms (median), 3.5 ms (99%), 12.4 ms at most, 60 a second.
- `tests/test_style_signal.py`: 11 tests.

## 5. Limits
Pop is almost never said. Songs mixed without a silence are noticed late. Not measured on the Raspberry Pi. No mode reads it yet.
