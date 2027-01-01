# [2027-01-01] Music lab: techno or electro?

> **Date:** 2027-01-01  
> **Session ID:** lab agent  
> **Agent / Model:** Claude  
> **Primary Goal:** Give techno a fair chance in the style of music, and score the four styles on songs whose style is known.  
> **Status:** WAITS FOR THE OWNER (Genesis and Nobody Rules the Streets: techno or electro?)  
> **Commits:** branch `claude/project-thread-ab4f9n`  
> **Skills Used:** `dataviz`  
> **Skill Friction:** none

## 1. Context
Follows `2026-12-30_style_first_look.md` (M55). The owner approved the download of 160 Jamendo songs on 2027-01-01.

## 2. Changes
- `research/analyzer_trials/style_songs.py`: 40 songs for each style from the MTG-Jamendo list, one per artist, chosen by a hash before any answer; 80 to set, 80 to check. 975 MB in `output/style_songs/`, not in Git.
- `research/analyzer_trials/style_techno.py`: the two rules and their score. `run_style.py` can write to another folder. Nothing changes in `music/`.

## 3. The method
1. The biggest of the five shares answers first, with techno counted inside electro. Rock, pop and other are untouched.
2. If the answer is electronic: techno when `b + sum a_i z_i > 0`, `z_i = (sqrt(p_i) - mean_i) / spread_i` over the 88 electronic styles. Logistic regression, C = 0.01, learned on the 40 techno and electro songs of the "set" half. Chosen on that half only (about 75% right in cross-validation; the best simple weight, 4, about 62%).

## 4. Results (check half, 20 songs per style, whole songs, looked at once)
| | techno | electro | rock and roll | pop | all |
| :--- | :--- | :--- | :--- | :--- | :--- |
| before | 0 | 20 | 17 | 0 | 46% |
| techno weight of 4 | 3 | 20 | 17 | 0 | 50% |
| learned rule | 16 | 17 | 17 | 0 | 62% |

- With only 30 s of music, learned rule: techno 65%, electro 80%, rock 86%, pop 0%.
- Owner's 69 songs: two move from electro to techno, Genesis and Nobody Rules the Streets. Plastic People stays electro.

## 5. How far to trust it
- 33 of 40 techno and electro songs right; with so few songs the true rate may be anywhere from about 67 to 93%.
- The reference is the artist's own label: loose between techno, hard styles and house. "other" counts as wrong here.
- Pop: 8 of the 20 pop songs are called rock, 12 other. Jamendo pop is mostly soft songs, unlike chart pop. A pop rule learned the same way is 88% right inside Jamendo's set half but calls 30 of the owner's 38 rock songs pop (Sultans Of Swing, Hotel California), so it is dropped.

## 6. Next
- [ ] The owner says whether Genesis and Nobody Rules the Streets are techno or electro.
- [ ] Then a live version as a new signal, with an answer after about 30 s. Needs the owner's yes.
