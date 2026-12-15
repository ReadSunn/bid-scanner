# First-screen fix

- **Agreed:** December 9, 2026
- **Status:** agreed, not built yet. It gets built on the machine that runs the scanner.

## Why

Tier 1 turns down jobs for reasons that aren't its call to make. It said no to a small landfill liner job ten times out of ten, because it guessed we couldn't meet the installer experience clause or get the bond. The whole story is in the [README](../README.md#where-its-wrong-right-now) and the numbers are in the [December 6 run record](../runs/2026-12-06/README.md).

## Done when

1. Tier 1 passes every liner job in our line of work and only drops work that's outside it. (test)
2. Every flagged job carries the labels my partners and I asked for, which are crew fit, location, how we'd contract it, pricing type and the obstacles to check before bidding. A bond or an experience clause is a label on the job now. It's never a reason for tier 1 to drop one. (test, then my eye on the briefing)
3. It's tested on the saved snapshot of real listings plus made-up liner jobs in three sizes (a repair, a small containment and a large one), and every liner job comes out flagged and labeled right. (test)
4. I check one preview briefing before it goes live. (my eye)

These carry over from the first version of this plan, written December 6:

5. The made-up liner job gets flagged 10 times out of 10. (test, `python checks/grade.py --live --repeat 10`)
6. Every title tier 1 turns down lands in a dated log that the next run doesn't write over. (read-back)
7. The old script is kept beside the new one so it can go right back, and the synced copy matches the main one. (read-back and a hash check)
8. One full scan runs afterward so every active listing gets screened again. (read-back of the status file)
9. This repo and the write-up get changed to match the new screen. (read-back)

## How

The fix I tested on December 6 gives tier 1 a second question that only asks whether the work is one of our trades, and a listing goes on to tier 2 if either question says yes. The profile decisions my partners and I made on December 9 mean that second question has to be rewritten around liner work before it goes in.

## Rules

- The change gets made on a copy of the script and checked there. Then it goes live in one swap.
- Whether we can meet an experience clause or get a bond is a call for my partners and me. No tier gets to make it for us.

## Steps

1. Rewrite the profile and the second question on a copy. [auto]
2. Run the checks on the sample listings, the made-up liner jobs and the saved snapshot. [auto, stops if one fails]
3. Build one preview briefing. [my eye]
4. Swap it in, keep the old script, run one full scan. [auto]
5. Change this repo and the write-up to match. [auto]

## What this repo already has for it

`checks/expected.json` holds the right answers for the seven sample listings, and `python checks/grade.py --live --repeat 10` is how lines 1 and 5 get proved on them. The December 6 run fails that check on the liner job. It should keep failing until this is built.
