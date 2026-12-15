# Process files

- **Agreed:** December 15, 2026
- **Status:** built December 15, 2026

## Why

I went through two public repos from a shop whose process I liked and took the parts I wasn't already doing. My plans were in a task list nobody else could see, the tests only ran when I remembered, and the one measured result I had for the screen was a paragraph in the README.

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

1. Done. Read back after the push. `plans/`, `PROJECT_NOTES.md`, `CHANGELOG.md` and the run records are all on main.
2. Done. The push to main ran green. Then a throwaway branch with the grader broken on purpose ran red at the test step. There were 43 tests at that point and that commit failed 6 of them.
3. Done, on the second try. The first version of the self-test planted 13 wrong answers and caught 13, and with the grader broken on purpose it caught 2 of the 13 and failed. Then a second reviewer that hadn't seen the build found a hole. A run with nothing in it came back as a pass, and the self-test never planted that. The grader fails that now, along with a misspelled stage name, a run where a model call errored and answers in the wrong shape. Those are planted cases now, and it's 22 planted and 22 caught. The reviewer's second pass found one more, a reply that comes back empty, and a live run fails on that now too.

Two things didn't go the way this plan said.

- The first-screen plan got written up here as not built. It had gone live the day before, and the task list it was written from was behind. The plan, the README and the changelog got corrected the same day.
- The rule above says no numbers from the company. The December 14 run record has two counts in it from the real scanner anyway, 178 listings and 3 kept. No names and no listings. I left the rule the way it was written.
- The table in field-ai-systems was supposed to have every number. It has the counts and the times. The second reviewer's last pass found only loose words missing, like "almost all" and "most", and five rows say I didn't check them.
