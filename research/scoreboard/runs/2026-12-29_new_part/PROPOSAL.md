# Proposal to the owner: `section_change` (run `2026-12-29_new_part`, second version, 2026-12-30)

## What is proposed
Put the new rule in the main analyzer, in place of today's `section_change`. In a blind listening it was right more often and found more new parts. It is late, by about 1.5 s.

## Results
**The owner's ear**, 33 marks of both rules, mixed and unnamed (Where Is My Mind, Bohemian Rhapsody, Stayin' Alive). Two yes answers within 2 s of each other are one part, which gives 25 parts.

| | Today | New rule |
|---|---|---|
| Marks the owner called a new part | 15 of 20 | 20 of 21 |
| Of the 25 parts, found within 5 s | 15 | 20 |
| Of the 25 parts, found within 2 s | 11 | 11 |
| Middle lateness of the marks near a part | 0.0 s | 1.5 s |

**The scoreboard** (0 to 100, a mark counts within 2 s), with those answers in the reference:

| | Today | New rule |
|---|---|---|
| Open songs | 27.1 | 44.4 |
| Check songs | 36.2 | 42.8 |
| Check songs, no look-ahead | 36.2 | 39.3 |

Before those answers the check songs gave 31.3 and 39.1.

## What I ask you
May the new rule replace today's `section_change` in the main analyzer, through a pull request into `january`?

## What this result does not tell you
- At the 2 s of the scoreboard the two rules are equal on the songs just heard. The new rule wins by what it hears, not by when.
- The parts nobody marked are only known from the owner's "no missing part".
- The three songs were chosen, not drawn: one where the new rule scored better, one worse, one about equal.
- No light reads `section_change` today.
