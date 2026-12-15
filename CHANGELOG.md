# Changelog

What changed in this repo and when, newest first. The scanner I run has a longer history than this, and the parts worth reading are in the [write-up](https://github.com/ReadSunn/field-ai-systems/blob/main/systems/05-bid-scanner.md).

## Not in yet

- The first-screen fix. It's planned in [plans/2026-12-09-first-screen-fix.md](plans/2026-12-09-first-screen-fix.md) and the graded check fails on it until it's built.

## 2026-12-15

Nothing in this one changes what the scanner does. Plan: [plans/2026-12-15-process-files.md](plans/2026-12-15-process-files.md).

- Added `plans/`. Every change gets a dated plan with a definition of done before it gets built.
- Added `checks/`. `expected.json` has the right answer for each sample listing, and `grade.py` grades a run against it. `grade.py --self-test` hands the grader wrong answers and makes sure it catches every one.
- Added `runs/` with the record of the December 6 run. Graded, that run fails on the liner job.
- Added `PROJECT_NOTES.md`, the notes Claude gets pointed at before it touches anything here.
- The tests run on every push now, and the result shows at the top of the README.
- 16 new tests for the grader. 43 in all, up from 27.

## 2026-12-06

First version of this repo.

- The analysis pipeline, lifted out of the scanner I run. Two tiers, the seen list, the status file and the Word briefing. The login and the scraper stayed out, so listings come from a JSON file.
- Seven made-up sample listings, and the results from running them through the real models.
- 27 tests that run against a fake model.
- The README, with what's wrong with the first screen right now.
