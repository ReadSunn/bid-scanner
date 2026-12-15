# Process files

- **Agreed:** December 15, 2026
- **Status:** built December 15, 2026

## Why

I went through two public repos from a shop whose process I liked and took the parts I wasn't already doing. My plans were sitting in a task list where nobody reading this repo could see them. The tests only ran when I remembered to run them. And the one measured result I had for the screen was a paragraph in the README.

## Done when

1. The repo has this plans folder, a project notes file (`PROJECT_NOTES.md`), a changelog and a dated record of the December 6 run. (read-back)
2. The tests run on every push, and a commit that breaks one turns the run red. (test, a broken commit on a throwaway branch)
3. There's a graded check for the first screen on the sample listings, and it fails when it's handed a wrong answer on purpose. (test, `python checks/grade.py --self-test`)

The same plan covered two things outside this repo. One is a table in [field-ai-systems](https://github.com/ReadSunn/field-ai-systems) of every number I claim and what each one rests on. The other is a change to two of my skills so future builds do all of this without me asking.

## Rules

- Nothing here changes what the scanner does. No edits to the screen, the analysis or the report.
- No real listings, names or numbers from the company go in.

## Not doing

- The first-screen fix. That's [its own plan](2026-12-09-first-screen-fix.md).

## How it went

1. Done. Read back after the push. `plans/`, `PROJECT_NOTES.md`, `CHANGELOG.md` and `runs/2026-12-06/` are all on main.
2. Done. The push to main ran green. Then a throwaway branch with the grader broken on purpose ran red at the test step. That same commit fails 6 of the 43 tests when I run it locally.
3. Done. The self-test plants 13 wrong answers and catches 13. With the grader broken on purpose it stopped catching them, which is the whole reason it's there.
