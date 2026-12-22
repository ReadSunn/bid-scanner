# Bid scanner

[![tests](https://github.com/ReadSunn/bid-scanner/actions/workflows/tests.yml/badge.svg)](https://github.com/ReadSunn/bid-scanner/actions/workflows/tests.yml)

This is the analysis half of the bid scanner I built for a small industrial company I co-own. It takes new bid listings and the text of their spec books, runs them past a small model and then a large one, and writes a Word briefing ranked by priority.

The other half logs into a plan room and pulls the listings and their documents. That part isn't here because it runs on a paid login, so in this repo the listings come from a JSON file. The write-up of the whole system, and everything that's broken on it so far, is in [field-ai-systems](https://github.com/ReadSunn/field-ai-systems/blob/main/systems/05-bid-scanner.md).

Almost all of the code was written with Claude. My part is deciding what it should do, setting the fit rules, testing it and keeping it running.

![A sample briefing](assets/briefing-sample.png)

That briefing is built from made-up listings. There's more on the sample data below.

## How it works

```mermaid
flowchart LR
  A[listings.json] --> B[Seen list drops listings already read]
  B --> C[Tier 1: small model, YES or NO]
  C --> D[Tier 2: large model, analysis as JSON]
  D --> E[latest_results.json]
  E --> F[make_report.py builds the Word briefing]
  B --> S[scan_status.json]
  E --> S
```

- **Tier 1** is a small model that reads the first 1,000 characters of the listing and the first 3,000 of the specs and answers one word. It costs a fraction of a cent a listing. If the call errors the listing gets flagged anyway, since an extra tier 2 read costs a lot less than losing a bid to a timeout.
- **Tier 2** is a large model that only reads what tier 1 flagged. It gets up to 60,000 characters of spec text and writes back JSON with the priority, whether we'd use our own equipment or rent, the bid date, a recommendation and the catches.
- **The fit profile** is the `SCOPE` block at the top of `scanner.py`, and both tiers work from it. It's my company's as it stood until December 14, 2026, with the names, where we're based, the dollar limits and the crew size taken out.
- **Documents.** Spec books, addenda and proposals get read up to 60 pages each. Drawings only get their first two pages, because they cost a lot to read and say very little about scope.
- **The seen list** is how the weekly run only looks at listings it hasn't read yet. `--full` starts it over.
- **The status file.** Every run that gets as far as the listings writes `data/scan_status.json`, and the scheduled task reads that file to see how the run went. If the file's missing or older than the run, the run crashed.

| Status | Exit code | What it means |
|---|---|---|
| `OK` | 0 | New listings were screened. The counts are in the file. |
| `OK_NO_NEW` | 0 | Nothing new since the last run. |
| `ZERO_PROJECTS` | 3 | The run got no listings at all, so something upstream broke. The seen list is left alone. |

The full scanner has two more. `LOGIN_FAILED` with exit code 2 is in the half that isn't here, and `API_ERRORS` came in with the new screen on December 14, 2026.

## Running it

```
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key
python scanner.py sample/listings.json
python make_report.py
```

In Command Prompt that second line is `set ANTHROPIC_API_KEY=your-key`. The key can also go in `~/.bid-scanner/config.json`, along with the model names and the email settings, and `config.example.json` shows the shape. I keep it in the user profile on purpose because mine used to sit right next to the code in a synced folder.

Email is off unless the config turns it on. When it's on, `make_report.py` sends the briefing to everyone on the recipients list.

## The sample data

Everything in `sample/` is made up. The towns, owners, projects and dollar figures don't exist.

- `sample/listings.json` is seven listings in the shape the scraper hands over.
- `sample/results.json` is what the pipeline wrote when I ran those seven through the real models on December 6, 2026, with Claude Haiku 4.5 on tier 1 and Claude Opus 4.8 on tier 2. The briefing at the top of this page is built from it with `python make_report.py sample/results.json`.

## Where it's wrong right now

I ran the seven sample listings through it and tier 1 turned down the landfill liner job, which is the plainest fit in the file. Liner work is the company's main line, the job is small and it's on the road system. I ran that one listing through the screen ten more times and got ten more no's, so I asked the small model why. It said the spec wants a lead installer with 500,000 square feet of liner behind him and a performance bond, and that an early-stage company wouldn't have either one. The profile does tell it to pass on bonding a small crew can't get, but it never says how big a bond that is, and it says nothing about experience clauses. The model decided both on its own.

Whether we can meet an experience clause or get a bond is a call for my partners and me to make. Tier 1 was making it with one word, and once it says no the listing goes on the seen list and doesn't come back up. When I handed the same listing straight to tier 2 it rated it high priority and listed the experience clause and the bond as things to verify before bidding, which is the answer I want.

I checked how much this matters against a saved snapshot of 229 real listings. The screen flagged 2 of them. A second question that only asks whether the work is one of our trades, and leaves bonding and experience to tier 2, flagged 6. Between them that's 7 of 229, so the fix I've tested is to ask both and send a listing on if either one says yes. The second question also flags the big federal tank job in the samples, so tier 2 has to be the one that throws that out, and it did when I tried it. I haven't read the extra five real listings yet.

That two-question fix never went in. On December 14, 2026 the scanner I run got a bigger change. Tier 1 got narrower and only asks whether a job is our kind of work, and bonding, experience, size and schedule go to tier 2 as flags. Before the swap all 178 open listings went through the new screen and it kept 3. The old screen had kept none of them. The plan, and which parts of it are proved so far, are in [plans/2026-12-09-first-screen-fix.md](plans/2026-12-09-first-screen-fix.md).

This repo still has the old screen, so everything above is still true of the code here. `python checks/grade.py runs/2026-12-06/answers.json` fails on the liner job, and it's going to keep failing until the new screen is brought in. The numbers are in the [December 6](runs/2026-12-06/README.md) and [December 14](runs/2026-12-14/README.md) run records.

Three smaller ones:

- A tier 2 call that errors only prints a line, and the run still says `OK`. The listing still goes on the seen list too, so it won't come back up until a `--full`.
- The worst case of that is a dead API key, where everything gets flagged and nothing comes back relevant. That check is in the run procedure, this script doesn't do it on its own.
- The listings tier 1 turns down only show up in the console output. So a week with zero flags is hard to check afterward, and two of those in a row is what got me looking at the screen in the first place.

## Tests

```
pip install pytest reportlab
pytest
```

There are 53 tests, and they run on every push. They swap the model for a fake, so they run without a key.

27 of them are on the pipeline. They cover the screen's flag-on-error rule, the slice of text tier 1 sees, the text caps, the seen list, the three statuses, the document page caps and the order of the briefing. One of them shows what a dead API key looks like from the outside, with every listing flagged and none relevant. That's the pattern [the run procedure](https://github.com/ReadSunn/claude-skill-library/blob/main/skills/bid-scan-run/SKILL.md) checks for before it reports anything. That procedure is written for the full scanner, so it mentions a few things this half doesn't have.

The other 26 are on the grader, which is the thing that tells me whether the screen got the sample listings right.

## Grading the screen

`checks/expected.json` has the right answer for each of the seven sample listings, with a line on why. They're the right answers for the profile in this repo.

```
python checks/grade.py runs/2026-12-06/answers.json    grade a saved run
python checks/grade.py --live --repeat 10 --analysis   run both tiers ten times and grade every pass (needs a key)
python checks/grade.py --self-test                     check the grader itself
```

The self-test is there so I know the grader can fail. It hands the grader runs that are wrong on purpose, one at a time, and it only passes if every one gets caught. That's each right answer flipped, plus an empty run, a misspelled stage name, a run where a model call errored and a few more. It runs on every push with the tests. One of the tests swaps in a grader that passes everything and makes sure the self-test catches that too.

A second reviewer found a hole in the first version the day it was written. A run with nothing in it came back as a pass. That's a planted case now.

I haven't run `--live` against the real models yet, only against the fake. Its first real run comes when the new screen is brought into this repo. A live run fails if any model call errors or comes back empty, because the screen flags a listing when its call errors and that would look like a yes.

## How changes get made

- [plans/](plans/README.md) has the dated plans. From December 15, 2026 on, a change gets its plan and its definition of done in there before it gets built.
- [runs/](runs/README.md) has a dated folder for every measured run. A number on this page should trace back to one.
- [CHANGELOG.md](CHANGELOG.md) is what changed and when.
- [PROJECT_NOTES.md](PROJECT_NOTES.md) is what Claude gets pointed at before it touches anything here: where things are, the decisions already made and what's bitten me.

## What's different from the one I run

This repo is the scanner as I ran it until December 14, 2026.

- The screen question and the fit profile are the old ones. The scanner I run got a new screen and profile that day, with tier 2 scoring and labeling each job, a saved file of tier 1's answers for every run and the `API_ERRORS` status. None of that is here yet.
- The login and the scraper are gone, and the listings come from a file.
- The fit profile has the names, where we're based, the dollar limits and the crew size taken out.
- Listings are remembered by their own id when they have one. The one I run reads the id out of the plan room's link.
- One field in the tier 2 output lost the company's initials.
- Paths are relative to the repo and the config moved to `~/.bid-scanner`. The key can come from an environment variable, the mail server has no default, and the old fallback to a config file beside the script is gone.
- The run was one long function. I broke it into smaller ones so the tests could drive it, and the tests are new.

Past those, the screen question, the analysis prompt, the text limits and the run logic are the same as what ran until December 14, 2026.

## License

MIT. See [LICENSE](LICENSE).
