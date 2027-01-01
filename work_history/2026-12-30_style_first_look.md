# [2026-12-30] Music lab: what style of music is playing?

> **Date:** 2026-12-30  
> **Session ID:** lab agent  
> **Agent / Model:** Claude  
> **Primary Goal:** See whether a ready-made network can tell rock and roll, pop, electro and techno.  
> **Status:** DONE, goes on in `2027-01-01_style_techno.md`  
> **Commits:** branch `claude/project-thread-ab4f9n`  
> **Skills Used:** `dataviz`  
> **Skill Friction:** none

## 1. Context
The owner asked for it on 2026-12-30, and said the project will never be sold, so a non-commercial licence is fine.

## 2. Changes
- `research/analyzer_trials/run_style.py`: Discogs-EffNet (18 MB, 400 styles, CC BY-NC-SA 4.0, not in Git), one answer every 2 s.
- `research/analyzer_trials/style_chart.py`: the picture and the seconds needed.
- `onnxruntime` added to the lab environment. Nothing changes in `music/`.

## 3. The method
For each of the 400 styles the network gives a value between 0 and 1. Each style belongs to one family (`family()`, written before looking at any answer). `share(family) = sum of its values / sum of all values`, averaged over the song; the biggest share is the answer.

## 4. Results (69 songs of the owner's folder)
- 39 rock and roll, 11 electro, 1 pop, 0 techno, 18 other. No one has checked these by ear: there is no score yet.
- A sliding answer agrees with the answer on the whole song 80% of the time with 2 s of music, 86% with 10 s, 92% with 30 s. From the very start of a song: 55%, 58%, 78%. This measures how steady it is, not whether it is right.
- About 13 ms of computing for one answer on this PC (the network alone).

## 5. Lessons
Adding values favours families with many styles: electro has about 80, techno 8. Pop loses because the network files most pop songs under "Pop Rock". The sums need weights, to be set on the owner's answers.

## 6. Next
- [x] 2027-01-01: the owner looked at the chart: "the chart looks good". A general yes, not a score song by song: the groups stay as drawn.
- [x] How far can the weights move before one of the 69 groups changes? Techno: up to 1.9 times (first to move: Plastic People, from electro). Pop: almost not at all (1.02 times: Stayin' Alive, from rock). Dividing each sum by its number of styles changes 24 of the 69 groups, so it is dropped.
- [x] No song of the folder is known to be techno, so "0 techno" may be right: techno needs songs whose style is known. Candidate: the MTG-Jamendo list (Creative Commons; style given by the artists): 1181 songs are techno without pop, rock, house or trance, by 247 artists. Plan: 40 songs for each of the four styles, one per artist, half to set the weights, half to check. Done: `2027-01-01_style_techno.md`.
- [ ] Weights for pop and techno, checked on songs not used to set them.
