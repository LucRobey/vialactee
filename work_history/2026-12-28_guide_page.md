# [2026-12-28] The Guide page of the full app

> **Date:** 2026-12-28  
> **Agent / Model:** Claude Opus 5.6  
> **Primary Goal:** Write the last empty page of the full app: its spirit, how to use it, each page, and every word.  
> **Status:** COMPLETED  
> **Commits:** on branch `claude/project-thread-7z3aqy`, for `full-app` (pushed: yes)  
> **Skills Used:** none  
> **Skill Friction:** none

---

## 1. Context & Motivation

* The owner said yes to writing it on 2026-12-28. The drawing of the app has a guide, but it names buttons that the real app does not have.

---

## 2. Changes Made

* **[MODIFY]** [`app/pages/guide.js`](../app/pages/guide.js): the six sections of the drawing's guide, rewritten from the real pages. The buttons open the page that is meant, and the glossary has a search.
* **[NEW]** [`tests/test_guide.py`](../tests/test_guide.py): each name in bold must be a text of the app, each link must lead to a page, and nothing that exists only in the drawing may be named.

---

## 3. Verification & Testing

* In a browser, at computer and phone size, on the simulated NEBULA: all 56 buttons open the right page, the search works, nothing is wider than the screen, no error.
* The full automatic tests: 1,717 passed. One speed limit failed while the processors were shared, and passes when run alone.

---

## 4. Architecture Decisions & Trade-offs

* When a button of the app changes its name, the test fails until the guide follows.

---

## 5. Pitfalls & Lessons Learned

* The test checks names, not explanations. Whoever changes how a page works must read the guide again.

---

## 6. Open Items & Next Steps

* [ ] The owner reads it.
