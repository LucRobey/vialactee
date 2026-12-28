# [2026-12-28] Scenes made by a person, and the Scene Builder (part 2 of 5)

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Create, change, copy, delete, save and play scenes from the full app.  
> **Status:** IN REVIEW  
> **Commits:** on branch `claude/project-thread-6oqae6`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* Agreed test: one scene built without help; over one simulated hour no refused effect, no lock that moves, and Often more than Rarely; after a restart the scene is identical.
* The pages follow `docs/ideas/fake_app`, with less on the everyday page. Fine settings are behind "Deep settings".

---

## 2. Changes Made

* **[NEW]** `core/SceneShape.py`, `SceneBook.py`, `SceneGroups.py`, `SceneDraw.py`, `ScenePlay.py`, `SceneCommands.py`: what a scene is, where it is kept, how looks are drawn, how it plays, and what the pages ask.
* **[MODIFY]** `transitions/`: door `set_scene`. The scene draws, the sector keeps the timing, the beat and the fades. `mood/`: doors `define_palette` and `curated_palettes`.
* **[MODIFY]** `core/EffectGuard.py`, `core/Segment.py`: the hidden effect `Off`, for a zone that stays dark.
* **[NEW]** `app/pages/builder*.js`, `app/builder.css`, `app/effect_music.js`: Scenes, Combinations, Effects, Colors.
* **[MODIFY]** `app/main.js`: the app stayed empty after a reload once the PIN was accepted. Repaired.
* **[NEW]** `tests/test_scenes.py`, `tools/scene_trial.py`.

---

## 3. Verification & Testing

* `tests/test_scenes.py`: the agreed test on the real Mode_master and effects, one simulated hour of invented music at 10 pictures per second.
* `python tools/scene_trial.py`, in the cloud, simulated NEBULA: 9 of 9. Engine killed: back in 1.3 s on the same scene.
* The pages in Chromium, 1440 and 1280 pixels wide and 390 as a phone: every kind of save, two screens at once, reload with a draft.
* 200 looks are drawn in less than 0.1 s in the cloud. Not timed on the owner's PC.
* Not tested: Windows, a real phone, real lamps.

---

## 4. Architecture Decisions & Trade-offs

* **A scene is not in the coherence policy:** it draws by its own rules, so what a person refused can never come back through a policy.
* **No simulated light in the page:** the fake app had one. Here only Preview Output shows light, and it is the real one. A scene that is not on stage is described in words.
* **A room effect never plays while a zone is locked,** because it would cover the lock.

---

## 5. Pitfalls & Lessons Learned

* A page that keeps an unchanged copy of an item takes it for a change once another screen saves. A draft exists only while it differs from what is saved.
