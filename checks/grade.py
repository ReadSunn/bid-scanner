"""Grade the scanner's answers on the sample listings against the answers I expect.

    python checks/grade.py runs/2026-12-06/answers.json    grade a saved run
    python checks/grade.py --live                          run the real screen on the samples, save it, grade it
    python checks/grade.py --live --repeat 10 --analysis   ten passes through both tiers, and every pass has to be right
    python checks/grade.py --self-test                     hand the grader wrong answers and make sure it catches each one

The expected answers are in checks/expected.json. A listing marked "either" isn't graded.

--live needs an API key, the same way scanner.py does. Everything else runs without one.
Without --analysis a live run only grades tier 1, and the output says tier 2 wasn't run.

Exit codes: 0 every graded answer was right, 1 something was wrong, 2 the input was bad.
"""
import copy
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
RUN_KEYS = {"date", "screen_model", "analysis_model", "call_errors", "note", "passes"}


def load_expected(path=EXPECTED_FILE):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["listings"]


def shape_error(run):
    """Say what's wrong with the shape of a run, or return None if it's fine."""
    if not isinstance(run, dict):
        return "the run has to be a JSON object with a list of passes in it"
    passes = run.get("passes")
    if not isinstance(passes, list):
        return "\"passes\" has to be a list"
    for n, one in enumerate(passes, 1):
        if not isinstance(one, dict):
            return f"pass {n} has to be an object"
        for stage in STAGES:
            if stage in one:
                ids = one[stage]
                if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
                    return f"pass {n}: \"{stage}\" has to be a list of listing ids"
    return None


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
    """Grade every pass in a saved run. Returns (passed, report lines, problems).

    A run fails if any graded answer is wrong. It also fails if there was nothing
    to grade, if a pass has a key the grader doesn't know, or if any model call
    errored, because none of those are the model getting it right.
    """
    bad = shape_error(run)
    if bad:
        return False, [f"RESULT: FAIL. {bad}."], [bad]
    lines, problems = [], []
    for key in sorted(set(run) - RUN_KEYS):
        problems.append(f"\"{key}\" isn't something the grader knows in a run, so it may be a typo")
    passes = run["passes"]
    if not passes:
        return False, ["RESULT: FAIL. There are no passes in this run."], ["the run has no passes in it"]
    graded = 0
    for n, one in enumerate(passes, 1):
        for key in sorted(set(one) - set(STAGES)):
            problems.append(f"pass {n}: \"{key}\" isn't a stage the grader knows. The stages are screen and final")
        if not any(stage in one for stage in STAGES):
            problems.append(f"pass {n}: there's no screen and no final in it, so nothing was graded")
        for stage in STAGES:
            if stage not in one:
                lines.append(f"Pass {n} of {len(passes)}, {stage}: not run")
                continue
            rows, found = grade_stage(one[stage], expected, stage)
            lines.append(f"Pass {n} of {len(passes)}, {stage}")
            for mark, lid, name, want, got in rows:
                detail = f"not graded, got {got}" if want == "either" else f"expected {want}, got {got}"
                lines.append(f"  {mark:<5} {lid}  {name}: {detail}")
            graded += sum(1 for row in rows if row[0] != "--")
            problems += [f"pass {n}, {stage}: {p}" for p in found]
    errors = run.get("call_errors") or 0
    if errors:
        problems.append(f"{errors} model calls errored or came back empty during this run. The screen "
                        "flags a listing when its call errors, so those answers aren't the model's")
    if graded == 0 and not problems:
        problems.append("nothing was graded")
    lines.append("")
    if problems:
        lines.append(f"RESULT: FAIL. {len(problems)} {'problem' if len(problems) == 1 else 'problems'}, {graded} answers graded.")
        lines += [f"  {p}" for p in problems]
    else:
        lines.append(f"RESULT: PASS. All {graded} graded answers were right.")
    return not problems, lines, problems


def right_answers(expected, stage):
    """The ids that should come through a stage. A listing marked either is left out."""
    return [lid for lid in sorted(expected) if expected[lid][stage] == "yes"]


def self_test(expected=None, grader=grade_run):
    """Check the grader itself. This hands it runs I know are wrong and counts how
    many it catches, then hands it runs I know are fine and makes sure it passes them.

    Returns (ok, report lines).
    """
    expected = expected or load_expected()
    misses = []
    planted = caught = 0

    def run_of(screen, final):
        return {"passes": [{"screen": list(screen), "final": list(final)}]}

    good_screen, good_final = right_answers(expected, "screen"), right_answers(expected, "final")
    good = run_of(good_screen, good_final)

    def must_fail(run, what, name=None):
        nonlocal planted, caught
        planted += 1
        ok, _, problems = grader(run, expected)
        if not ok and (name is None or any(name in p for p in problems)):
            caught += 1
        else:
            misses.append(f"{what} wasn't caught")

    # Runs that have to fail.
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
            must_fail(run_of(screen, final), f"flipping {lid} at the {stage} stage", name=lid)

    must_fail(run_of(good_screen + ["NOT-A-LISTING"], good_final), "an id that isn't in expected.json")
    must_fail({"passes": []}, "a run with no passes")
    must_fail({"passes": [{}]}, "a pass with no screen and no final in it")
    must_fail({"passes": [{"scren": good_screen, "final": good_final}]}, "a misspelled stage name")
    wrong_second = copy.deepcopy(good)
    wrong_second["passes"].append({"screen": [], "final": list(good_final)})
    if good_screen:
        must_fail(wrong_second, "a wrong answer in the second pass of two")
    errored = copy.deepcopy(good)
    errored["call_errors"] = 1
    must_fail(errored, "a run where a model call errored")
    typo = copy.deepcopy(good)
    typo["call_error"] = 1
    must_fail(typo, "a misspelled call_errors")
    must_fail({"passes": [{"screen": {lid: "no" for lid in expected}}]}, "answers in the wrong shape")

    # Runs that have to pass.
    controls = 0
    for run, what in (
        (good, "the right answers"),
        ({"passes": [{"screen": list(good_screen)}]}, "the right answers with tier 2 not run"),
    ):
        controls += 1
        ok, _, _ = grader(run, expected)
        if not ok:
            misses.append(f"{what} got failed")

    # A listing marked either must never fail a run, whichever way it goes.
    lid = sorted(expected)[0]
    loose = copy.deepcopy(expected)
    for stage in STAGES:
        loose[lid][stage] = "either"
    for present in (True, False):
        controls += 1
        screen = [i for i in right_answers(loose, "screen")] + ([lid] if present else [])
        final = [i for i in right_answers(loose, "final")] + ([lid] if present else [])
        ok, _, _ = grader(run_of(screen, final), loose)
        if not ok:
            misses.append(f"a listing marked either failed the run when it came back {'yes' if present else 'no'}")

    lines = [f"Self-test: {planted} planted wrong runs, {caught} caught.",
             f"           {controls} runs that are fine, and none of them is allowed to fail."]
    if misses:
        lines.append("RESULT: FAIL. The grader can't be trusted until these are fixed:")
        lines += [f"  {m}" for m in misses]
    else:
        lines.append("RESULT: PASS. The grader catches what it's supposed to.")
    return not misses, lines


class _CountingMessages:
    """Passes calls through to the real client and counts the ones that error
    or come back with no text in them."""

    def __init__(self, messages):
        self._messages = messages
        self.errors = 0

    def create(self, **kw):
        try:
            reply = self._messages.create(**kw)
        except Exception:
            self.errors += 1
            raise
        try:
            text = reply.content[0].text
        except Exception:
            text = None
        if not text or not text.strip():
            self.errors += 1   # an empty reply isn't an answer either
        return reply


class _CountingClient:
    def __init__(self, client):
        self.messages = _CountingMessages(client.messages)


def live_run(repeat=1, analysis=False, client=None, config=None, listings_path=SAMPLE_LISTINGS):
    """Run the real screen over the sample listings and return a run in the saved shape.

    The screen flags a listing when its call errors, which is right for a real run and
    wrong for a grader. So this counts the calls that errored or came back empty and
    saves the count, and grade_run fails any run where it isn't zero.
    """
    sys.path.insert(0, REPO)
    import scanner

    config = config if config is not None else scanner.load_config()
    if client is None:
        if not config.get("api_key"):
            raise SystemExit("No API key. Put one in ~/.bid-scanner/config.json or set ANTHROPIC_API_KEY.")
        client = scanner.make_client(config)
    client = _CountingClient(client)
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
        "call_errors": client.messages.errors,
        "note": "Written by checks/grade.py --live.",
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
                repeat = 0
            if repeat < 1:
                print("--repeat needs a number after it, 1 or more")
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
        bad = shape_error(run)
        if bad:
            print(f"Bad input in {paths[0]}: {bad}.")
            return 2

    ok, lines, _ = grade_run(run, expected)
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
