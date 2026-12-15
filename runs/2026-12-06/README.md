# December 6, 2026

The first measured run for this repo, and the one that found the problem with the first screen.

- **Tier 1 model:** Claude Haiku 4.5
- **Tier 2 model:** Claude Opus 4.8
- **Cost:** about $3 in API calls for everything below

## What I ran and what came back

| What | Result | Where the raw result is |
|---|---|---|
| The seven sample listings, one full pass | 2 flagged by tier 1, and both came back relevant from tier 2 | [sample/results.json](../../sample/results.json) |
| The liner listing through the screen, ten more times | 0 of 10 flagged | With the scanner I run |
| Same ten, with the screen question told to ignore bonds and experience | 0 of 10 flagged | With the scanner I run |
| The liner listing handed straight to tier 2 | Relevant, high priority, pursue | With the scanner I run |
| A saved snapshot of 229 real listings, current screen | 2 flagged | With the scanner I run |
| Same snapshot, a question that only asks if the work is one of our trades | 6 flagged | With the scanner I run |
| Same snapshot, flag if either question says yes | 7 flagged | With the scanner I run |

The real listings and the scripts that ran those checks aren't in this repo, because the listings are real. The numbers are here so the README has something to point at.

## What it showed

The two listings that came through the full pass were the tank recoat and the containment relining, both rated high. The landfill liner job got turned down by tier 1, and that's the plainest fit in the file.

When I asked the small model why, it said the spec wants a lead installer with 500,000 square feet of liner behind him and a performance bond, and that an early-stage company wouldn't have either one. Telling the question to ignore bonds and experience didn't change anything. The fit profile sits above the question and says to pass on bonding a small crew can't get, and the profile won.

Tier 2 got the same listing right. It listed the experience clause and the bond as things to verify before bidding.

I haven't read the five extra real listings the second question flags.

## Graded

```
python checks/grade.py runs/2026-12-06/answers.json
```

It fails. 2 wrong out of 11 graded, and both are the liner job, once at the screen and once at the end because a listing tier 1 drops never reaches tier 2. Everything else that's graded is right.

`answers.json` is worked out from `sample/results.json`. That run scanned all seven, flagged two, and both came back relevant, so the other five were turned down by the screen.

## What happens next

The fix went live in the scanner I run on December 14, 2026, and the plan and how it went are in [plans/2026-12-09-first-screen-fix.md](../../plans/2026-12-09-first-screen-fix.md). The code in this repo is still the old screen, so this run stays a fail. When the new screen comes into this repo, that run gets its own dated folder.
