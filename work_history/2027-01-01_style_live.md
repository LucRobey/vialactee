# [2027-01-01] Music lab: the style of music, live

> **Date:** 2027-01-01  
> **Session ID:** lab agent  
> **Agent / Model:** Claude  
> **Primary Goal:** The style answer of `2027-01-01_style_techno.md`, heard moment by moment like the live analyzer, steady, and light enough.  
> **Status:** DONE, goes on in `2027-01-01_style_in_a_row.md`  
> **Commits:** branch `claude/project-thread-ab4f9n`  
> **Skills Used:** `dataviz`  
> **Skill Friction:** none

## 1. Context
On Genesis and Nobody Rules the Streets the owner answered: "more electro but kind of techno too. It doesn't really matter". So electro against techno is a soft border.

## 2. Changes
- `research/analyzer_trials/live_style.py`: the live ear. 32 ms of sound at 44.1 kHz (1411 samples) has the same 31.25 Hz steps as the 512 samples at 16 kHz the network wants, so nothing is resampled.
- `research/analyzer_trials/style_steady.py`: the steady answer and its score. Nothing changes in `music/`.

## 3. The method
`m(k)` = mean of the 400 values of the last 10 answers (20 s, first answer after 10 s); `a(k)` = the two questions of `style_techno.py`; the shown style changes when a new one has led for 3 answers (6 s). Both numbers chosen on the "set" half: 10 to 45 s of memory all give 61 to 64% right there, so the choice is for steadiness and speed.

## 4. Results
- Live ear against the lab version, 160 songs: likeness of the 400 values 1.000 (lowest 0.996), same group on all 160.
- Check half, share of the time right: rock 82%, pop 0%, electro 81%, techno 62%; all 56%. Electro and techno counted as one: 70% (electronic songs 98%).
- 0.6 change a minute; 34 of 80 songs never change. A new song of another style is shown after 16 s (median), 31 s (9 in 10).
- Owner's 69 songs: 88% of the time the group of the whole song.
- Cost on this PC: 55 microseconds a tick, and 5 ms every 2 s for the network.

## 5. How far to trust it
The check half was already seen once for the rule of `style_techno.py`; only the memory and the hold are new, chosen on the other half. Labels are the artists' own. Songs were read from files at an exact pace: in the program the ear must count the samples that really arrived.

## 6. What the main analyzer would need
- a new slot `style` ("rock and roll", "pop", "electro", "techno", "other", or None before the first 10 s), in the four lists;
- `onnxruntime` in the project environment, and the network file (18 MB, CC BY-NC-SA 4.0) next to the program but not in Git, since the repository is public; without them the slot stays None;
- the 5 ms run on a side thread, outside the 60 Hz tick (AXIOM-01, AXIOM-02).

## 7. Next
- [x] The owner asked for a steadier answer and a test on songs in a row first.
