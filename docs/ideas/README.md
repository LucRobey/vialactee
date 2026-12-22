# 💡 Vialactée Ideas Hub (`docs/ideas/`)

> [!CAUTION]
> **TIER 4 — NOT SYSTEM TRUTH.** Everything in this folder is prospective brainstorming. None of it describes current production behavior. Do **not** cite these files as specification and do **not** implement anything from them unless the user explicitly asks.
> When an idea is implemented, remove it from here and document the real feature in `docs/` (Tier 1/2) and `work_history/`.

| File | Domain | Content |
|:---|:---|:---|
| [`IDEAS.md`](./IDEAS.md) | General / Visuals | Luc's personal next-session scratchpad (transition choreography, reminders). |
| [`transition_potential_ideas.md`](./transition_potential_ideas.md) | Transitions | Probabilistic gate, Gravity Cannon, Venetian Blinds, Black Hole, Pendulum. |
| [`music_events_potential_ideas.md`](./music_events_potential_ideas.md) | Music events | Hard Song Cuts, HPS vocal isolation, multi-song mood triad. |
| [`tools/try_roles.py`](../../tools/try_roles.py) | Interface | Can a scene name roles (standing, top, the rest) instead of today's groups? Computes the tags from fixture positions, then plays one scene on five shapes with the engine's own caster. Run it to see the numbers. Supports the proposal to split the app into Scene list, Scene builder and Music analyser, which waits for the owner. |
| [`fake_app/`](./fake_app/index.html) | Interface | Clickable fake app (2026-12-22, asked for by the owner before any more engine work): 5 views and 28 windows in the MADRIX 5 layout, with everything simulated in the page. Open `index.html` in a browser. The Scene Editor (`scene.js`) is the page for complex automatic scenes; it brings back the scene and composition editors of `frontend_spec_v3.html` and adds combination rules. Help > Feature List names each feature, says whether the engine has it today, and takes the owner's Keep, Later or Drop. `engine_data.js` is a copy of the effects, parameters and music signals of that day. `check_clicks.py` clicks every control, `check_behaviour.py` tests the main gestures (both need Playwright and Edge, and are not in the pytest suite). |
| [`frontend_spec_v4.html`](./frontend_spec_v4.html) | Interface | Current proposal (2026-12-22): a clickable main window in the MADRIX 5 layout with MADRIX names ("Storage Place" replaces "scene", agreed), with Deck A, Deck B and the Storage grid (chosen by the owner on 2026-12-22 over Now and Next with the queue), and one addition, AUTO in the effect list of a layer. Holds the name table, the changes to the twelve decisions of version 3, risks and build plan. Open it in a browser. |
| [`frontend_spec_v3.html`](./frontend_spec_v3.html) | Interface | Previous proposal (2026-12-22): the app built around a list of scenes, where a scene is fixed or automatic. Live page with Now, Next, the list as a queue with an "Add a scene" panel, and an "In charge" selector. Scene list, one scene editor with three lists (strip effects, room effects, compositions) and a lock per zone, composition editor, Setup. Pro edition only. Follows the owner's twelve decisions of that day. Open it in a browser. |
| [`core_model.html`](./core_model.html) | Interface, concepts | Study of 2026-12-22: the objects of today's engine, three rival core models (saved looks, the chooser, the zone grid) with their own criticism, the model they converge on, a glossary, a first screen from a simulated user test, and six decisions left to the owner. Replaces the concepts of the two screen specs below. Open it in a browser. |
| [`frontend_spec_v2.html`](./frontend_spec_v2.html) | Interface | Current proposal (2026-12-21) for a MADRIX-style front end: nine workspaces, palette editor, timeline and bar edition, with nine engine changes drawn in (operator tempo control, layers, typed fixtures, positions in metres, output processing, show file). Open it in a browser. |
| [`frontend_spec.html`](./frontend_spec.html) | Interface | Version 1 of the same proposal, kept for comparison: today's engine unchanged inside the MADRIX layout. Replaced by version 2. |

## Related (intentionally kept elsewhere)

- [`research/research_potential_ideas.md`](../../research/research_potential_ideas.md): Luc's raw rhythm-research (MIR) ideas and elaborated leads; kept in `research/` on purpose.
- [`research/experiments/RESEARCH_IDEA_TREE.md`](../../research/experiments/RESEARCH_IDEA_TREE.md): living, status-tracked idea tree maintained by the research manager (read by `tools/eval_skills.py`).
