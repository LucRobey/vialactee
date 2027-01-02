# [2027-01-01] The full app: three places, and when each effect comes up

> **Date:** 2027-01-01  
> **Session ID:** `017gQnkep78DvBDUGVUX333r`  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Build the version of the full app that the owner agreed on: three places instead of seven pages, and a style and an energy for each effect and each transition.  
> **Status:** COMPLETED (waits for the owner's merge into `full-app`)  
> **Commits:** in the pull request of the branch `claude/project-thread-uc5gqj`  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Owner, 2027-01-01, 19:32: no more pages in the app, a better order, and a way to say in what music each mode and each transition should come up. A drawing was made first. At 20:56 the owner kept today's Scene List as it is, and asked for a middle ground. At 22:02: "ok, build the new version of the app".
* Before this, `full-app` and `january` had gone apart on 2026-12-28: `full-app` had no `style` and 9 effects fewer. They are joined first (commit `55773ac`).
* Replaces the style part of [`2027-01-01_style_chooses_modes.md`](2027-01-01_style_chooses_modes.md): `transitions/style.py` is now `transitions/when.py`.

---

## 2. Changes Made

### When each one comes up (engine)
* **[NEW]** [`transitions/when.py`](../transitions/when.py) (was `style.py`): each effect and each transition has a place, style (rock to electronic) and moment (calm to strong). It changes its chance, never to zero. One alone takes 18 % at most of what the music shares out.
* **[NEW]** [`core/Moment.py`](../core/Moment.py): calm, normal or strong, the last 8 s against the last 3 min of this music.
* **[NEW]** [`core/WhenBook.py`](../core/WhenBook.py), [`core/WhenCommands.py`](../core/WhenCommands.py): the places that a person moved, in the section `when` of the saved setup.
* **[MODIFY]** [`config/modes.json`](../config/modes.json): `when` for the 38 effects, in place of `style` and `style_exceptions`. Transitions: `when=` in `transitions/catalog/`.
* **[MODIFY]** [`core/SceneDraw.py`](../core/SceneDraw.py): a scene made in the app now counts with the style and the energy too. `party` and `calm` in the rules follow the map.
* **[MODIFY]** [`transitions/manager.py`](../transitions/manager.py): the four fixed pools are gone. The 19 transitions with a place are all drawn, with a chance that follows the music.

### The app
* **[MODIFY]** [`app/main.js`](../app/main.js): Tonight (Scene List, By hand), Create (Scenes, Effects, Transitions, Colors), Setup (Sound and lamps, Chandelier, What it hears). The guide opens over the page from the "?". The bottom line did not change.
* **[NEW]** [`app/pages/when_map.js`](../app/pages/when_map.js), `builder_transitions.js`, `app/when.js`, `app/film.js`, `app/looks.js`, `app/films/`: the map where a card is dragged, "What would come up?", and a small moving picture of each one. The pictures come from [`tools/make_films.py`](../tools/make_films.py).
* **[MODIFY]** [`app/pages/decks.js`](../app/pages/decks.js), [`app/pages/scenes.js`](../app/pages/scenes.js): only two things more on Scene List, as agreed: what it hears, and beside each effect on stage why it plays, with Adjust.

---

## 3. Verification & Testing

* **Simulated lamps:** `python tools/scene_trial.py`: 9 of 9. `python tools/desk_trial.py`: 9 of 9.
* **Tests:** `python -m pytest -q`: 1953 passed, 2 skipped, 629 subtests passed (4 minutes).
* **Draws:** 1,500 draws for each music: the most favoured effect gets 13 to 15 % on strong techno or rock, and 37 or 38 of the 38 effects still come up.
* **Energy:** on 12 songs of the owner, 20 % calm, 58 % normal, 22 % strong, 0.6 to 4.6 changes a minute.
* **Browser:** the real engine with simulated lamps, computer and phone width: dragging, Undo, Adjust, the guide and every page, without an error.

---

## 4. Architecture Decisions & Trade-offs

* **The effect says when, the scene says how much.** So a scene needs no new setting, and one correction counts everywhere.
* **Energy compared with the song itself**, not with a fixed limit: with one, 10 of 12 songs had almost no strong moment.
* **No "only at a drop":** drops are not recognised well enough (4 of 100).
* **The first places are guesses.** They are for the owner to correct on the map. They stay in the code; only the moved ones are saved, so a better first guess later reaches the others.

---

## 5. Pitfalls & Lessons Learned

* The number of effects wanted in a change of one zone must count the zones that stay, or no new effect ever comes.
* The page rules of Light Guard (CSP) refused pictures from a file: `img-src 'self' data:`.
* The energy comes out wrong on some songs: the hard part of Bohemian Rhapsody is heard as normal.

---

## 6. Open Items & Next Steps

* [ ] Owner: correct the places on the map, and look at it on the real lamps.
* [ ] Try it with the style network running: it was not in the place where this was tested, so the style was simulated on the pages.
* [ ] 11 transitions have no place and only play when a scene names them.
