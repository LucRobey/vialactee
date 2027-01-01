# [2027-01-01] The style of the music steers which modes come up

> **Date:** 2027-01-01  
> **Session ID:** `session_017gQnkeSRPgpsR1icwMDWTk`  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Automatic changes favour the modes that suit the style heard, without becoming rigid.  
> **Status:** IN REVIEW (not tried on the real lamps, nor with the style network)  
> **Commits:** branch `claude/project-thread-9rbr0m`  
> **Skills Used:** none  
> **Skill Friction:** none

## 1. Context
Owner, 2027-01-01: the style should influence which modes play, not what a mode does; not rigid, still random. After a review the plan was reduced to the 18 strip modes and the style only. Owner on new songs: no second change a few seconds later, and "we change according to the current style all the time". So every change uses the style known at that moment.

## 2. Changes
- **[NEW]** `transitions/style.py`: each mode leans from -2 (rock) to 2 (electronic); its chance is multiplied by exp(0.7 x lean), the other way round on rock. Never zero.
- `config/modes.json`: `style` and `style_exceptions` of the 18 strip modes. First guesses by Claude.
- `transitions/`: door fields `MusicSnapshot.style`, `ModeProfile.style`, `TransitionStatus.style...`, and `set_style_choice`. A wildcard draw (8%) leaves the style out.
- Switch (`style_choice` in `app_config.json`, on by default) and live display, in the web page (Live Deck, in place of the fixed text "Live Random DNA") and in the desktop panel (hotkey `S`).

## 3. Verification
- The real draw, 1,500 draws a style on a steady groove: rock and techno share 63% of their choices (96% between two styles that change nothing, which is the noise of the measure). Electro and techno share 97%. The rarest mode still gets 2.6% of the strips.
- `tests/transitions/test_style.py`; the switch in `tests/test_panel_show_control.py`.

## 4. Limits
- At a new song the change uses the style of the song before, until the next change.
- Pop, other and unknown change nothing. Without the network file (`tools/get_style_network.py`) nothing changes at all.
- Whole-room modes have no lean, and transitions do not follow the style.
