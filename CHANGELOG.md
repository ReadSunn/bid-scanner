# Changelog

What changed in this repo and when, newest first. The scanner I run has a longer history than this, and the parts worth reading are in the [write-up](https://github.com/ReadSunn/field-ai-systems/blob/main/systems/05-bid-scanner.md).

## Not in yet

- The new first screen. It went live in the scanner I run on December 14, 2026 and it hasn't been brought into this repo yet. The plan and how it went are in [plans/2026-12-09-first-screen-fix.md](plans/2026-12-09-first-screen-fix.md). Until it's here, the graded check keeps failing on the liner job.

## 2026-12-22

- The five December 15 commits were squashed into one and the throwaway red-check branch was deleted. No file changed.

## 2026-12-15

Nothing in this one changes what the scanner does. Plan: [plans/2026-12-15-process-files.md](plans/2026-12-15-process-files.md).

- Added `plans/`. From here on, every change gets a dated plan with a definition of done before it gets built.
- Added `checks/`. `expected.json` has the right answer for each sample listing, and `grade.py` grades a run against it. `grade.py --self-test` hands the grader wrong runs and makes sure it catches every one.
- A second reviewer found that the first version of the grader passed a run with nothing in it. Fixed the same day. The grader also fails a misspelled stage name, a run where a model call errored or came back empty and answers in the wrong shape now. The ones the grader sees on its own are planted cases in the self-test, and the live-run ones are tests.
- Added `runs/` with the records of the December 6 run and the December 14 re-screen. Graded, the December 6 run fails on the liner job.
- Added `PROJECT_NOTES.md`, the notes Claude gets pointed at before it touches anything here.
- The tests run on every push now, and the result shows at the top of the README.
- 26 new tests for the grader. 53 in all, up from 27.
- README: the first screen's status, a section on grading the screen, and "What's different from the one I run" now says this repo is the scanner as it ran until December 14, 2026.
- Two comments in `scanner.py` got a date put on them. Nothing about what it does changed.

## 2026-12-06

First version of this repo.

- The analysis pipeline, lifted out of the scanner I run. Two tiers, the seen list, the status file and the Word briefing. The login and the scraper stayed out, so listings come from a JSON file.
- Seven made-up sample listings, and the results from running them through the real models.
- 27 tests that run against a fake model.
- The README, with what's wrong with the first screen right now.
