# [2027-01-01] Music lab: a steadier style, tested on songs in a row

> **Date:** 2027-01-01  
> **Session ID:** lab agent  
> **Agent / Model:** Claude  
> **Primary Goal:** Make the live style change its mind less, and measure how long it takes to notice a new song (both asked by the owner).  
> **Status:** WAITS FOR THE OWNER (goes in the main analyzer, or not)  
> **Commits:** branch `claude/project-thread-ab4f9n`  
> **Skills Used:** `dataviz` (earlier the same day)  
> **Skill Friction:** none

## 1. The test
The owner's 69 songs, whole, one after another, in three random orders (14.7 h), as one continuous sound through the live ear (`style_playlist.py`). 116 of the 204 changes of song go to another style. "Right" is the style given to the whole song; Genesis and Nobody Rules the Streets may be electro or techno.

## 2. What was tried (chosen on the Jamendo "set" half, in random orders)
- A longer memory alone: steady, but slow (61 s: new style after 43 s).
- Confidence built up answer by answer (a Markov chain with five states): as good as the next one at best, longer waits in the worst cases.
- A lead to beat before changing: a wrong first answer stays too long. Dropped.
- **Kept:** a memory of 2 minutes that starts again after 0.3 s of silence or when the sound becomes unlike the memory; the equations are in `style_in_a_row.py`.

## 3. Results on the owner's songs
| | before | steadier | steadier, no silence heard |
| :--- | :--- | :--- | :--- |
| changes of mind a minute | 0.47 | 0.22 | 0.14 |
| songs that never change | 47% | 62% | 77% |
| style of the whole song, share of the time | 87% | 89% | 87% |
| new style shown after (half of the time) | 15 s | 8 s | 23 s |
| 3 in 4 | 28 s | 31 s | 58 s |
| 9 in 10 | 37 s | 44 s | 92 s |
| within 10 s | 27% | 59% | 40% |

Jamendo check half, with a perfect silence between songs: changes a minute 0.56 to 0.20, new style after 16 s to 8 s, the artist's style 55% to 59% of the time.

## 4. What stays weak
- The slow ones are songs that start in another style: Money For Nothing (keyboards), Bohemian Rhapsody (voices), Hooked On A Feeling.
- Without a silence (songs mixed into each other) the change is noticed late.
- "Right" is what the network says of the whole song, not an ear. The silence limit is a guess, and about 30 of 100 silences fall inside songs.

## 5. Next
- [ ] The owner says yes or no to `style` in the main analyzer (what it needs: section 6 of `2027-01-01_style_live.md`).
