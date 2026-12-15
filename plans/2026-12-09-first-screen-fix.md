# First-screen fix

- **Agreed:** December 9, 2026
- **Status:** live in the scanner I run since December 14, 2026. Not all of the done-when lines are proved, and this repo still has the old screen.

This is the public version of the plan. The full one has my company's details in it and stays in my task list. It was agreed on December 9 and copied here on December 15, after the fix was already live, so this file isn't proof the plan came first.

## Why

Tier 1 turns down jobs for reasons that aren't its call to make. It said no to a small landfill liner job ten times out of ten, because it guessed we couldn't meet the installer experience clause or get the bond. The whole story is in the [README](../README.md#where-its-wrong-right-now) and the numbers are in the [December 6 run record](../runs/2026-12-06/README.md).

## Done when

1. Tier 1 passes every job in our line of work and only drops work that's outside it. (test)
2. Every flagged job carries the labels I asked for. A bond or an experience clause is one of those labels now, and it's never a reason for tier 1 to drop a job. (test, then my eye on the briefing)
3. It's tested on the saved snapshot of real listings plus made-up jobs in a few sizes, and every one of ours comes out flagged and labeled right. (test)
4. I check one preview briefing before it goes live. (my eye)

Five of the six lines from the first version of this plan, written December 6, carry over. The sixth was the two-question fix, which got replaced.

5. The made-up liner job gets flagged 10 times out of 10. (test)
6. Every title tier 1 turns down lands in a dated log that the next run doesn't write over. (read-back)
7. The old script is kept beside the new one so it can go right back, and the synced copy matches the main one. (read-back and a hash check)
8. One full scan runs afterward so every active listing gets screened again. (read-back of the status file)
9. This repo and the write-up get changed to match the new screen. (read-back)

## How

The first fix I tested, on December 6, gave tier 1 a second question that only asked whether the work was one of our trades, and sent a listing on if either question said yes. That never went in. The profile decisions I made on December 9 replaced it. Tier 1 got narrower and only asks whether a job is our kind of work. The judgment calls moved to tier 2, which labels and scores each job. Bonding, experience, size and schedule are flags on a job now and not reasons to drop it.

## Rules

- The change gets made on a copy of the script and checked there. Then it goes live in one swap.
- Whether we can meet an experience clause or get a bond is a call for my partners and me.

## Steps

These are the steps from the December 9 version.

1. Rewrite the profile and the screen on a copy. [auto]
2. Run the checks on the saved snapshot, the made-up jobs and the decoys. Each made-up job goes through tier 1 ten times. [auto, stops if one of ours fails]
3. Build one preview briefing. [my eye]
4. Swap it in, keep the old script, run one full scan. [auto]
5. Change this repo and the write-up to match. [auto]

## How it went

Built on a copy on December 9 and swapped in on December 14, 2026. This is from my notes the day it went live, and where the notes don't say, this says so.

- **Line 1.** Not proved. Before the swap all 178 open listings went through the new screen and it kept 3. The old screen had kept none of them. That shows the new screen finds jobs the old one didn't. It doesn't show it catches every one. I don't have it written down that anybody read the 175 it dropped.
- **Lines 2, 3 and 5.** Not proved. The new screen and the labels are in. I don't have the counts for the made-up jobs and the decoys written down.
- **Line 4.** Not on record. I gave the go after the re-screen. I don't have it written down that I looked at a preview briefing first.
- **Line 6.** Done. Every run now saves tier 1's answers to a file of its own.
- **Line 7.** Done. The old pair of scripts is kept beside the new one with the date on it, and the two copies of the scanner matched by hash after the swap.
- **Line 8.** Done a different way. The 178 open listings were re-screened before the swap. I don't have a full scan after the swap on record.
- **Line 9.** Not done. `scanner.py` in this repo is still the old screen, and `python checks/grade.py runs/2026-12-06/answers.json` still fails on the liner job because of it.

One more thing came out of the build. The scanner has a new status, `API_ERRORS`, for a run where the model calls failed. That's aimed at the dead-key problem the README lists under the smaller ones. It's only in the scanner I run so far.

## What's left

- Write down the counts for the made-up jobs and the decoys, or run them again.
- Read a sample of what the new screen dropped.
- Bring the new screen and profile into this repo with the company's details taken out, change `checks/expected.json` to match, and run `python checks/grade.py --live --repeat 10 --analysis` against the real models. That run gets its own dated folder in `runs/`.
