"""Grade the scanner's answers on the sample listings against the answers I expect.

    python checks/grade.py runs/2026-12-06/answers.json   grade a saved run
    python checks/grade.py --live                         run the real screen on the samples, save it, grade it
    python checks/grade.py --live --repeat 10             same, ten passes, and every pass has to be right
    python checks/grade.py --live --analysis              also run tier 2 on what the screen flags
    python checks/grade.py --self-test                    hand the grader wrong answers and make sure it catches each one

The expected answers are in checks/expected.json. A listing marked "either" isn't graded.

--live needs an API key, the same way scanner.py does. Everything else runs without one.

Exit codes: 0 every graded answer was right, 1 something was wrong, 2 the input was bad.
"""
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
EXPECTED_FILE = os.path.join(HERE, "expected.json")
SAMPLE_LISTINGS = os.path.join(REPO, "sample", "listings.json")
RUNS_DIR = os.path.join(REPO, "runs")
STAGES = ("screen", "final")


def load_expected(path=EXPECTED_FILE):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["listings"]


def grade_stage(came_through, expected, stage):
    """Grade one stage of one pass.

    came_through is the list of listing ids that got a yes at this stage. Anything
    not on it counts as a no. Returns one row per listing and the list of problems.
    """
    came_through = set(came_through)
    rows, problems = [], []
    for unknown in sorted(came_through - set(expected)):
        problems.append(f"{unknown} isn't in expected.json, so it can't be graded")
    for lid in sorted(expected):
        want = expected[lid][stage]
        got = "yes" if lid in came_through else "no"
        if want == "either":
            mark = "--"
        elif want == got:
            mark = "ok"
        else:
            mark = "WRONG"
            problems.append(f"{lid} {expected[lid]['name']}: expected {want}, got {got}")
        rows.append((mark, lid, expected[lid]["name"], want, got))
    return rows, problems


def grade_run(run, expected):
    """Grade every pass in a saved run. Returns (passed, report lines, problems)."""
    lines, problems = [], []
    passes = run.get("passes") or []
    if not passes:
        return False, ["RESULT: FAIL. There are no passes in this run."], ["the run has no passes in it"]
    graded = 0
    for n, one in enumerate(passes, 1):
        for stage in STAGES:
            if stage not in one:
                continue
            rows, found = grade_stage(one[stage], expected, stage)
            lines.append(f"Pass {n} of {len(passes)}, {stage}")
            for mark, lid, name, want, got in rows:
                detail = f"not graded, got {got}" if want == "either" else f"expected {want}, got {got}"
                lines.append(f"  {mark:<5} {lid}  {name}: {detail}")
            graded += sum(1 for row in rows if row[0] != "--")
            problems += [f"pass {n}, {stage}: {p}" for p in found]
    lines.append("")
    if problems:
        lines.append(f"RESULT: FAIL. {len(problems)} wrong out of {graded} graded.")
        lines += [f"  {p}" for p in problems]
    else:
        lines.append(f"RESULT: PASS. All {graded} graded answers were right.")
    return not problems, lines, problems


def right_answers(expected, stage):
    """The ids that should come through a stage. A listing marked either is left out."""
    return [lid for lid in sorted(expected) if expected[lid][stage] == "yes"]


def self_test(expected=None, grader=grade_run):
    """Check the grader itself. A check that can't fail isn't checking anything, so this
    hands it answers I know are wrong and counts how many it catches.

    Returns (ok, report lines).
    """
    expected = expected or load_expected()
    lines, misses = [], []

    def run_of(screen, final):
        return {"passes": [{"screen": screen, "final": final}]}

    good_screen, good_final = right_answers(expected, "screen"), right_answers(expected, "final")

    # 1. The right answers have to pass.
    ok, _, _ = grader(run_of(good_screen, good_final), expected)
    if not ok:
        misses.append("the right answers got failed")

    # 2. Flip each graded answer, one at a time. Every one has to fail and name the listing.
    planted = caught = 0
    for stage in STAGES:
        for lid in sorted(expected):
            if expected[lid][stage] == "either":
                continue
            screen, final = list(good_screen), list(good_final)
            target = screen if stage == "screen" else final
            if lid in target:
                target.remove(lid)
            else:
                target.append(lid)
            planted += 1
            ok, _, problems = grader(run_of(screen, final), expected)
            if not ok and any(lid in p for p in problems):
                caught += 1
            else:
                misses.append(f"flipping {lid} at the {stage} stage wasn't caught")

    # 3. Flipping a listing that isn't graded must not fail the run.
    ungraded = 0
    for stage in STAGES:
        for lid in sorted(expected):
            if expected[lid][stage] != "either":
                continue
            screen, final = list(good_screen), list(good_final)
            (screen if stage == "screen" else final).append(lid)
            ungraded += 1
            ok, _, _ = grader(run_of(screen, final), expected)
            if not ok:
                misses.append(f"{lid} isn't graded at the {stage} stage and it failed the run anyway")

    # 4. An id that isn't in the expected file has to fail, so a typo can't pass quietly.
    planted += 1
    ok, _, _ = grader(run_of(good_screen + ["NOT-A-LISTING"], good_final), expected)
    if ok:
        misses.append("an id that isn't in expected.json wasn't caught")
    else:
        caught += 1

    # 5. A run with nothing in it has to fail.
    planted += 1
    ok, _, _ = grader({"passes": []}, expected)
    if ok:
        misses.append("an empty run wasn't caught")
    else:
        caught += 1

    lines.append(f"Self-test: {planted} planted wrong answers, {caught} caught.")
    lines.append(f"           {ungraded} ungraded flips, and none of them is allowed to fail a run.")
    if misses:
        lines.append("RESULT: FAIL. The grader can't be trusted until these are fixed:")
        lines += [f"  {m}" for m in misses]
    else:
        lines.append("RESULT: PASS. The grader catches what it's supposed to.")
    return not misses, lines


def live_run(repeat=1, analysis=False, client=None, config=None, listings_path=SAMPLE_LISTINGS):
    """Run the real screen over the sample listings and return a run in the saved shape."""
    sys.path.insert(0, REPO)
    import scanner

    config = config if config is not None else scanner.load_config()
    if client is None:
        if not config.get("api_key"):
            raise SystemExit("No API key. Put one in ~/.bid-scanner/config.json or set ANTHROPIC_API_KEY.")
        client = scanner.make_client(config)
    screen_model = config.get("screen_model", "claude-haiku-4-5")
    analysis_model = config.get("analysis_model", "claude-opus-4-8")
    listings = scanner.load_listings(listings_path)
    by_url = {l["url"]: scanner.listing_id(l) for l in listings}

    passes = []
    for _ in range(repeat):
        flagged = scanner.screen(client, screen_model, listings)
        one = {"screen": sorted(scanner.listing_id(l) for l in flagged)}
        if analysis:
            results = scanner.analyze(client, analysis_model, flagged)
            one["final"] = sorted(by_url[r["url"]] for r in results)
        passes.append(one)
    return {
        "date": date.today().isoformat(),
        "screen_model": screen_model,
        "analysis_model": analysis_model if analysis else None,
        "note": "Written by checks/grade.py --live. A listing whose screen call errored counts as flagged, same as in a real run.",
        "passes": passes,
    }


def save_run(run, runs_dir=RUNS_DIR):
    """Save a live run under runs/<date>/ without writing over an earlier one from the same day."""
    folder = os.path.join(runs_dir, run["date"])
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "answers.json")
    n = 2
    while os.path.exists(path):
        path = os.path.join(folder, f"answers-{n}.json")
        n += 1
    with open(path, "w", encoding="utf-8") as f:
        json.dump(run, f, indent=2)
        f.write("\n")
    return path


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        ok, lines = self_test()
        print("\n".join(lines))
        return 0 if ok else 1

    expected = load_expected()
    if "--live" in argv:
        repeat = 1
        if "--repeat" in argv:
            try:
                repeat = int(argv[argv.index("--repeat") + 1])
            except (IndexError, ValueError):
                print("--repeat needs a number after it")
                return 2
        run = live_run(repeat=repeat, analysis="--analysis" in argv)
        print(f"\nSaved to {save_run(run)}\n")
    else:
        paths = [a for a in argv if not a.startswith("--")]
        if not paths:
            print(__doc__)
            return 2
        try:
            with open(paths[0], "r", encoding="utf-8") as f:
                run = json.load(f)
        except (OSError, ValueError) as e:
            print(f"Couldn't read {paths[0]}: {e}")
            return 2

    ok, lines, _ = grade_run(run, expected)
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
