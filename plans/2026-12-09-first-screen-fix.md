# First-screen fix

- **Agreed:** December 9, 2026
- **Status:** live in the scanner I run since December 14, 2026. This repo still has the old screen, so line 9 is open.

## Why

Tier 1 turns down jobs for reasons that aren't its call to make. It said no to a small landfill liner job ten times out of ten, because it guessed we couldn't meet the installer experience clause or get the bond. The whole story is in the [README](../README.md#where-its-wrong-right-now) and the numbers are in the [December 6 run record](../runs/2026-12-06/README.md).

## Done when

1. Tier 1 passes every liner job in our line of work and only drops work that's outside it. (test)
2. Every flagged job carries the labels I asked for, which are crew fit, location, how we'd contract it, pricing type and the obstacles to check before bidding. A bond or an experience clause is a label on the job now. It's never a reason for tier 1 to drop one. (test, then my eye on the briefing)
3. It's tested on the saved snapshot of real listings plus made-up liner jobs in three sizes (a repair, a small containment and a large one), and every liner job comes out flagged and labeled right. (test)
4. I check one preview briefing before it goes live. (my eye)

These carry over from the first version of this plan, written December 6:

5. The made-up liner job gets flagged 10 times out of 10. (test)
6. Every title tier 1 turns down lands in a dated log that the next run doesn't write over. (read-back)
7. The old script is kept beside the new one so it can go right back, and the synced copy matches the main one. (read-back and a hash check)
8. Every active listing gets screened again with the new screen. (read-back)
9. This repo and the write-up get changed to match the new screen. (read-back)

## How

The first fix I tested, on December 6, gave tier 1 a second question that only asked whether the work was one of our trades, and sent a listing on if either question said yes. That never went in. The profile decisions I made on December 9 took it further. Tier 1 now asks one thing, which is whether this is our kind of liner work. Everything else moved to tier 2, which labels and scores each job. Bonding, experience, size and schedule are flags on a job now and not reasons to drop it.

## Rules

- The change gets made on a copy of the script and checked there. Then it goes live in one swap.
- Whether we can meet an experience clause or get a bond is a call for my partners and me. No tier gets to make it for us.

## Steps

1. Rewrite the profile and the screen on a copy. [auto]
2. Run the checks on the made-up liner jobs, the decoys and the saved snapshot. [auto, stops if one fails]
3. Build one preview briefing. [my eye]
4. Swap it in, keep the old script, screen the active listings again. [auto]
5. Change this repo and the write-up to match. [auto]

## How it went

Built on a copy on December 9 and swapped in on December 14, 2026. This is from my notes the day it went live. The numbers are in the [December 14 run record](../runs/2026-12-14/README.md).

- **Lines 1 and 8.** Before the swap, all 178 open listings went through both screens. The old one kept 0 and the new one kept 3.
- **Line 6.** Done. Every run now saves tier 1's answers to a file of its own.
- **Line 7.** Done. The old pair of scripts is kept beside the new one with the date on it, and the two copies of the scanner matched by hash after the swap.
- **Lines 2, 3 and 5.** The new screen and the labels are in. The counts from the made-up jobs and the decoys aren't in this repo yet, so I'm not calling these proved here.
- **Line 4.** I gave the go after seeing the results of the re-screen.
- **Line 9.** Not done. `scanner.py` in this repo is still the old screen, and `python checks/grade.py runs/2026-12-06/answers.json` still fails on the liner job because of it.

One more thing came out of the build. The scanner has a new status, `API_ERRORS`, for a run where the model calls failed. That's aimed at the dead-key problem the README lists under the smaller ones. It's only in the scanner I run so far.

## What's left

Bring the new screen and profile into this repo with the company's details taken out, change `checks/expected.json` to match the new profile, and run `python checks/grade.py --live --repeat 10` against the real models. That run gets its own dated folder in `runs/`.
