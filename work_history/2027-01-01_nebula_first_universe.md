# [2027-01-01] The first universe of a MADRIX NEBULA

> **Date:** 2027-01-01  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Choosing "MADRIX NEBULA" lights every LED, without a deep setting.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-465t36`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The app started the NEBULA at Art-Net universe 1. A real one (firmware 6.4.0889) answers from 0: only the last 3 of 173 LEDs would have lit.
* Its own page writes 1 for Art-Net 0, 2 for Art-Net 1, and so on. The manual gives 1 to 4 for Port 1 and 5 to 8 for Port 2, which is Art-Net 0 to 3 and 4 to 7.
* The simulated NEBULA counted from 1 too, so no test could see the fault.

## 2. Changes Made

* **[MODIFY]** `light_guard/patch_lists.py`: each controller has its `numbering` (NEBULA 0, the others 1 as before) and `page_adds`, the difference with the numbers of its own page.
* **[MODIFY]** `app/pages/devices_output.js`: choosing another controller takes its numbering. Coming back to the saved controller brings the saved one back. A new column gives the numbers to write on the controller's own page.
* **[MODIFY]** `app/pages/devices_check.js`: the sentence about the controller's own page uses its numbers, and a hint says where the output must start.
* **[MODIFY]** `simulated_strips`, `patch_trial`, `devices_trial`, `chandelier_trial`: the simulated NEBULA begins at Art-Net 0. In `devices_trial` output 1 stays there whatever the page sends.
* A saved `config/patch.json` holds its own numbering: nothing changes for it.

## 3. Verification & Testing

* `patch_trial` 18 of 18, `devices_trial` 12 of 12 and 14 of 14, `chandelier_trial --quick` 16 of 16, on Linux with simulated lamps. 1,783 tests pass.

## 4. Known Limits

* Output 2 was never lit on a real NEBULA. Its default is from the manual.
* On the real NEBULA that was read, both ports had universes 1 to 4, so Port 2 repeats Port 1 until Port 2 gets 5 to 8 on the NEBULA's own page. Nobody knows if this is the factory setting.
* `january` has the same default in its Patch page (`light_guard/patch.html`). It is not changed here.
