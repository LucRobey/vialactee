# [2026-12-29] Music lab: when does a song move to a new part?

> **Date:** 2026-12-29  
> **Session ID:** lab agent  
> **Agent / Model:** Claude  
> **Primary Goal:** Use the owner's listening answers to make `section_change` better.  
> **Status:** WAITS FOR THE OWNER (yes or no for the main analyzer)  
> **Commits:** branch `claude/project-thread-ab4f9n`  
> **Skills Used:** `vialactee-researcher`  
> **Skill Friction:** none

## 1. Context
`section_change` was one of the weakest signals (26), and its reference came from one tool only. The owner judged 36 moments of three open songs: 20 new parts, 13 not, 3 not sure.

## 2. Changes
- **Reference:** the owner's answers in `research/truth/labels/05, 13, 17.json`; the last 10 s of a song never grade (`sections.py`, `level_of`): the tool marks the song ending there in 19 of 20 songs. All 20 files rebuilt; only `sections` moved.
- **Lab:** candidate `NewPartAudioAnalyzer`, run `research/scoreboard/runs/2026-12-29_new_part` (plan, findings with the formulas, proposal, chart).
- Nothing changes in `music/`: the main analyzer is as it was.

## 3. Verification
Open songs 27.1 to 44.4, check songs 31.3 to 39.1, no other signal moves. Without look-ahead: 42.6 and 35.2. Lab tests passed.

## 4. Decisions
Not proposed for the main analyzer before the blind listening: five check songs get worse, and the reference works a little like the candidate.

## 5. Lessons
The strength the tool gives a mark does not tell the right ones from the wrong ones. Look at what a reference marks at the edges of a song before tuning on it.

## 6. Next
- [x] The owner listens to 33 moments (04, 06, 12), both rules mixed. The page is on the owner's computer, not in Git.
- [x] 2026-12-30: answers in the reference (`labels/04, 06, 12.json`, three songs rebuilt, only `sections` moved), scoreboard rebuilt.
- [ ] The owner says yes or no to the new rule in the main analyzer.

## 7. Second listening (2026-12-30)
The owner called 20 of the new rule's 21 marks a new part, and 15 of today's 20. The owner could drag each line to the exact start: the new rule is 1.5 s late (middle value), today's rule 0.0 s. Check songs with those answers: 36.2 today, 42.8 new (39.3 without look-ahead). Proposed for the main analyzer.
