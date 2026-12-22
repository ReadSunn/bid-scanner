# December 14, 2026

The re-screen I ran before the new first screen went live in the scanner I run. It's what I have written down for the first-screen fix.

This wasn't run with the code in this repo. `scanner.py` here still has the old screen. The new one comes into this repo as its own change.

## What I ran and what came back

| What | Result | Where the raw result is |
|---|---|---|
| All 178 open listings through the new screen | 3 kept | With the scanner I run |

The old screen had kept none of those 178. That's from my notes. I don't have it written down that the old screen was run on them again that day.

The listings are real, so they aren't here and neither are the three that came through.

## What this doesn't show

- I don't have it written down that anybody read the 175 the new screen dropped, so this doesn't show it catches every job it should.
- I don't have the counts for the made-up jobs and the decoys written down.
- There's nothing here to grade. The sample listings in this repo haven't been through the new screen.

## What it showed

The old screen had flagged nothing for two weekly runs in a row. The new one is narrower. It only asks whether a job is our kind of work and leaves bonding, experience, size and schedule to tier 2 as flags. Three real jobs came through it that the old screen hadn't kept.

## What happens next

The plan is in [plans/2026-12-09-first-screen-fix.md](../../plans/2026-12-09-first-screen-fix.md), with which lines are proved and which aren't. When the new screen comes into this repo, the seven sample listings go through it with `python checks/grade.py --live --repeat 10 --analysis` and that run gets a folder here.
