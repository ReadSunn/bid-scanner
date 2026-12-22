# Bid scanner: project notes

These are the notes Claude gets pointed at before it touches anything in this repo. They cover what the thing is, where everything lives, the decisions that are already made and the things that have bitten me. When a decision gets made or something new goes wrong, it gets a line here in the same session.

## What this is

The analysis half of a bid scanner. It reads bid listings from a JSON file, screens each one with a small model (tier 1), has a large model analyze what gets flagged (tier 2), and writes a Word briefing ranked by priority. The half that logs into a plan room and pulls the listings isn't in this repo and doesn't go in.

## Stack

- Python, no framework
- The Anthropic SDK for both tiers. The model names come from the config
- pdfplumber for spec text, python-docx for the briefing
- pytest, with a fake model, so the tests need no API key
- GitHub Actions runs the tests and the grader's self-test on every push

## Where things are

| Path | What's in it |
|---|---|
| `scanner.py` | The pipeline. The fit profile (`SCOPE`) and the screen question (`SCREEN_QUESTION`) are at the top |
| `make_report.py` | Builds the Word briefing from the results file, and emails it if the config turns that on |
| `sample/` | Seven made-up listings and what the real models said about them on December 6, 2026 |
| `checks/expected.json` | The right answer for each sample listing |
| `checks/grade.py` | Grades a run against the expected answers. `--self-test` checks the grader itself |
| `runs/` | A dated folder for every measured run |
| `plans/` | A dated plan with a definition of done for every change |
| `tests/` | `test_scanner.py`, `test_make_report.py`, `test_grade.py` |
| `CHANGELOG.md` | What changed and when |

## Rules for changing anything

1. Write the plan first. A dated file in `plans/` with the goal, the done-when lines and how each one gets proved. Nothing gets built until I've said yes to it.
2. If a change moves the right answer for a sample listing, change `checks/expected.json` in the same commit and say why in the listing's `why` line.
3. Before every commit, run `pytest` and `python checks/grade.py --self-test`. Both have to pass.
4. Anything that checks the scanner needs a planted failure it has to catch. When the grader learns to reject something new, that goes into `--self-test` as a planted case.
5. A measured result gets a dated folder in `runs/`. Don't put a number in the README that isn't in one.
6. Add a line to `CHANGELOG.md`, and add anything learned the hard way to the list at the bottom of this file.
7. Never put these in the repo: real listings, the company's name, the partners' names, where we're based, dollar limits, crew size, the login half, or any key or password.

## Decisions already made

- **The screen flags a listing when its call errors.** An extra tier 2 read costs a lot less than a bid lost to a timeout.
- **Zero listings is a failure.** The run exits 3, writes `ZERO_PROJECTS` and leaves the seen list alone, so a broken source can't pass for a quiet week.
- **Every run that gets as far as the listings writes a status file.** Whatever schedules the scanner reads `scan_status.json` and treats a missing or stale one as a crash.
- **Tier 1 only sees a slice.** The first 1,000 characters of the listing and the first 3,000 of the specs.
- **Drawings get two pages, specs get 60.** Total spec text per listing is capped at 60,000 characters.
- **Secrets live in the user profile.** `~/.bid-scanner/config.json`, or the `ANTHROPIC_API_KEY` environment variable. Never next to the code.
- **The seen list goes by the listing's own id.** It falls back to the end of the link when there isn't one.
- **Bonds and experience clauses are for my partners and me to judge.** No tier gets to turn a job down over them. The screen in this repo still does. The scanner I run got a new screen on December 14, 2026, and bringing it into this repo is the open work.

## Things that have bitten me

- **The first screen in this repo makes calls it shouldn't.** It turned down the plainest liner job in the samples on a guess about bonding and experience. The record is in `runs/2026-12-06/`, and the plan and how the fix went are in `plans/2026-12-09-first-screen-fix.md`.
- **This repo can fall behind the scanner I run.** The new screen went live there on December 14, 2026 and this repo still said it wasn't built the next day. Check the plan's status against the real scanner before writing anything about what's live.
- **A dead API key looks like a quiet week.** Every screen call errors, so everything gets flagged, nothing comes back relevant and the status still says `OK`. There's a test that shows the pattern. The check for it lives in the run procedure and not in this script.
- **A tier 2 error only prints a line.** The run still says `OK` and the listing still goes on the seen list, so it won't come back until a `--full`.
- **Turned-down listings only show in the console.** A week with zero flags is hard to check afterward.
- **The screen counts any reply with YES in it as a yes.** It asks for one word and the reply is capped at 10 tokens, so that's held so far.
- **The fake model in the tests tells the tiers apart by token cap.** Tier 1 asks for 10 and tier 2 for 1500. Change either number in `scanner.py` and the fakes in `tests/` have to change with it.
- **The samples and the expected answers have to match.** There's a test that fails if a listing is in one and not the other. The expected answers are for the profile in this repo, so they change in the same commit the profile does.
- **The first grader passed an empty run.** A run with nothing in it came back as a pass. A second reviewer caught it the day it was written, and it's a planted case in the self-test now.
- **A live grading run can pass on an error.** The screen flags a listing when its call errors, which looks like a yes. `grade.py --live` counts the calls that errored or came back empty and fails the run if there were any.
- **A commit is public the moment it lands, and so is every draft of it.** Cleaning up wording at the tip doesn't take it out of the history; that took a squash and a force-push (December 22, 2026). Files get written to rule 7 in their first commit, not in a review pass.

## What hasn't been done

- The new screen and profile haven't been brought into this repo.
- `python checks/grade.py --live` has only been run against a fake model. Its first real run comes when the new screen is here.
