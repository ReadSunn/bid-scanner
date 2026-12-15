# December 14, 2026

The re-screen I ran before the new first screen went live in the scanner I run. It's the proof for the first-screen fix, as far as I have it written down.

This wasn't run with the code in this repo. `scanner.py` here still has the old screen. The new one comes into this repo as its own change.

## What I ran and what came back

| What | Result | Where the raw result is |
|---|---|---|
| All 178 open listings, old screen | 0 kept | With the scanner I run |
| The same 178 listings, new screen | 3 kept | With the scanner I run |

The listings are real, so they aren't here and neither are the three that came through.

These numbers are from my notes the day it ran. I haven't copied the counts for the made-up liner jobs and the decoys into this repo yet, and there's nothing here to grade because the sample listings haven't been through the new screen.

## What it showed

The old screen had flagged nothing for two weekly runs in a row and kept nothing out of 178. The new one only asks whether a job is our kind of liner work and leaves bonding, experience, size and schedule to tier 2 as flags. Three real jobs came through that the old screen would've dropped.

## What happens next

The plan is in [plans/2026-12-09-first-screen-fix.md](../../plans/2026-12-09-first-screen-fix.md). When the new screen comes into this repo, the seven sample listings go through it with `python checks/grade.py --live --repeat 10` and that run gets a folder here.
