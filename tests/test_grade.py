"""Tests for the grader in checks/grade.py. They use a fake model, so they need no API key.

The grader is what tells me whether the screen got the sample listings right, so it gets
checked the same way everything else does. The most important one is the test where a
grader that passes everything gets caught by its own self-test.
"""
import copy
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "checks"))
import grade

EXPECTED = grade.load_expected()
LINER_JOB = "2027-0A11"
RECOAT_JOB = "2027-0A12"
FEDERAL_JOB = "2027-0A13"
RELINING_JOB = "2027-0A16"


def run_of(screen, final=None):
    one = {"screen": screen}
    if final is not None:
        one["final"] = final
    return {"passes": [one]}


RIGHT_SCREEN = grade.right_answers(EXPECTED, "screen")
RIGHT_FINAL = grade.right_answers(EXPECTED, "final")


def loose(*ids, stages=grade.STAGES):
    """The expected answers with some listings marked either."""
    expected = copy.deepcopy(EXPECTED)
    for lid in ids:
        for stage in stages:
            expected[lid][stage] = "either"
    return expected


# ---- grading ----

def test_the_right_answers_pass():
    ok, lines, problems = grade.grade_run(run_of(RIGHT_SCREEN, RIGHT_FINAL), EXPECTED)
    assert ok and not problems
    assert lines[-1].startswith("RESULT: PASS")


def test_one_wrong_answer_fails_the_run_and_names_the_listing():
    without_liner = [i for i in RIGHT_SCREEN if i != LINER_JOB]
    ok, lines, problems = grade.grade_run(run_of(without_liner), EXPECTED)
    assert not ok
    assert len(problems) == 1 and LINER_JOB in problems[0]
    assert any(line.startswith("RESULT: FAIL") for line in lines)


def test_a_listing_marked_either_never_fails_a_run():
    expected = loose(RECOAT_JOB)
    screen = grade.right_answers(expected, "screen")
    final = grade.right_answers(expected, "final")
    assert grade.grade_run(run_of(screen + [RECOAT_JOB], final + [RECOAT_JOB]), expected)[0]
    assert grade.grade_run(run_of(screen, final), expected)[0]


def test_a_listing_can_be_left_open_at_the_screen_and_still_graded_at_the_end():
    expected = loose(FEDERAL_JOB, stages=("screen",))
    assert grade.grade_run(run_of(RIGHT_SCREEN + [FEDERAL_JOB], RIGHT_FINAL), expected)[0]
    ok, _, problems = grade.grade_run(run_of(RIGHT_SCREEN + [FEDERAL_JOB], RIGHT_FINAL + [FEDERAL_JOB]), expected)
    assert not ok and FEDERAL_JOB in problems[0]


def test_an_id_that_is_not_in_the_expected_file_fails():
    ok, _, problems = grade.grade_run(run_of(RIGHT_SCREEN + ["2027-TYPO"]), EXPECTED)
    assert not ok and "2027-TYPO" in problems[0]


def test_a_run_with_no_passes_fails():
    ok, _, _ = grade.grade_run({"passes": []}, EXPECTED)
    assert not ok


def test_a_pass_with_nothing_in_it_fails():
    ok, lines, problems = grade.grade_run({"passes": [{}]}, EXPECTED)
    assert not ok and "nothing was graded" in problems[0]
    assert not any("PASS" in line for line in lines)


def test_a_misspelled_stage_name_fails():
    ok, _, problems = grade.grade_run({"passes": [{"scren": RIGHT_SCREEN}]}, EXPECTED)
    assert not ok and any("scren" in p for p in problems)
    ok, _, problems = grade.grade_run({"passes": [{"scren": RIGHT_SCREEN, "final": RIGHT_FINAL}]}, EXPECTED)
    assert not ok and any("scren" in p for p in problems)


def test_a_run_where_everything_is_marked_either_fails():
    nothing_graded = loose(*EXPECTED)
    ok, _, problems = grade.grade_run(run_of([], []), nothing_graded)
    assert not ok and problems == ["nothing was graded"]


def test_answers_in_the_wrong_shape_fail():
    for bad in ([], {"passes": {}}, {"passes": ["x"]}, {"passes": [{"screen": None}]},
                {"passes": [{"screen": {LINER_JOB: "no"}}]}):
        assert grade.shape_error(bad)
        assert not grade.grade_run(bad, EXPECTED)[0]


def test_every_pass_has_to_be_right():
    run = {"passes": [{"screen": RIGHT_SCREEN}, {"screen": []}, {"screen": RIGHT_SCREEN}]}
    ok, _, problems = grade.grade_run(run, EXPECTED)
    assert not ok
    assert all(p.startswith("pass 2") for p in problems)


def test_a_stage_that_was_not_run_is_said_out_loud():
    ok, lines, _ = grade.grade_run(run_of(RIGHT_SCREEN), EXPECTED)
    assert ok
    assert "Pass 1 of 1, final: not run" in lines


def test_every_sample_listing_has_an_expected_answer():
    """If a listing gets added to the samples or taken out, this fails until expected.json matches."""
    with open(grade.SAMPLE_LISTINGS, "r", encoding="utf-8") as f:
        sample_ids = {l["id"] for l in json.load(f)}
    assert sample_ids == set(EXPECTED)
    for entry in EXPECTED.values():
        assert entry["screen"] in ("yes", "no", "either")
        assert entry["final"] in ("yes", "no", "either")
        assert entry["why"]


def test_most_of_the_sample_listings_are_graded():
    """A file that's mostly either would let anything pass."""
    for stage in grade.STAGES:
        graded = [lid for lid in EXPECTED if EXPECTED[lid][stage] != "either"]
        assert len(graded) >= 5


# ---- the check on the check ----

def test_the_self_test_catches_every_planted_wrong_run():
    ok, lines = grade.self_test(EXPECTED)
    assert ok
    planted, caught = map(int, re.search(r"(\d+) planted wrong runs, (\d+) caught", lines[0]).groups())
    assert planted == caught and planted > 0


def test_the_self_test_fails_a_grader_that_passes_everything():
    def passes_everything(run, expected):
        return True, ["RESULT: PASS"], []

    ok, lines = grade.self_test(EXPECTED, grader=passes_everything)
    assert not ok
    assert any("can't be trusted" in line for line in lines)


def test_the_self_test_fails_a_grader_that_fails_everything():
    def fails_everything(run, expected):
        return False, ["RESULT: FAIL"], ["everything is wrong"]

    ok, _ = grade.self_test(EXPECTED, grader=fails_everything)
    assert not ok


def test_the_self_test_fails_a_grader_that_passes_an_empty_pass():
    """The hole the second reviewer found on December 15, 2026."""
    def skips_empty_passes(run, expected):
        if isinstance(run, dict) and run.get("passes") == [{}]:
            return True, ["RESULT: PASS. All 0 graded answers were right."], []
        return grade.grade_run(run, expected)

    ok, lines = grade.self_test(EXPECTED, grader=skips_empty_passes)
    assert not ok
    assert any("no screen and no final" in line for line in lines)


# ---- the saved run ----

def test_the_dec_6_run_fails_on_the_liner_job_and_nothing_else():
    """The record of the bug this repo's README is about. It stays a fail on purpose."""
    with open(os.path.join(REPO, "runs", "2026-12-06", "answers.json"), "r", encoding="utf-8") as f:
        run = json.load(f)
    ok, _, problems = grade.grade_run(run, EXPECTED)
    assert not ok
    assert problems and all(LINER_JOB in p for p in problems)


# ---- a live run, with a fake model ----

class FakeReply:
    def __init__(self, text):
        self.content = [type("Block", (), {"text": text})()]


class FakeMessages:
    """Tier 1 asks for 10 tokens and tier 2 for 1500, which is how this tells them apart."""

    def __init__(self, screen_yes, relevant, fails_on=(), empty_on=(), empty_content=()):
        self.screen_yes, self.relevant, self.fails_on = set(screen_yes), set(relevant), set(fails_on)
        self.empty_on, self.empty_content = set(empty_on), list(empty_content)

    def create(self, model, max_tokens, messages):
        name = re.search(r"PROJECT: (.*)", messages[0]["content"]).group(1)
        if name in self.fails_on:
            raise RuntimeError("529 overloaded")
        if name in self.empty_on:
            reply = FakeReply("")
            reply.content = self.empty_content
            return reply
        if max_tokens == 10:
            return FakeReply("YES" if name in self.screen_yes else "NO")
        return FakeReply(json.dumps({"relevant": name in self.relevant, "name": name}))


class FakeClient:
    def __init__(self, screen_yes=(), relevant=(), fails_on=(), **kw):
        self.messages = FakeMessages(screen_yes, relevant, fails_on, **kw)


def names(*ids):
    return [EXPECTED[i]["name"] for i in ids]


RIGHT_SCREEN_NAMES = names(*RIGHT_SCREEN)
RIGHT_FINAL_NAMES = names(*RIGHT_FINAL)


def test_a_live_run_records_what_the_screen_flagged():
    client = FakeClient(screen_yes=RIGHT_SCREEN_NAMES)
    run = grade.live_run(repeat=3, client=client, config={})
    assert len(run["passes"]) == 3
    assert all(p == {"screen": sorted(RIGHT_SCREEN)} for p in run["passes"])
    assert run["call_errors"] == 0
    assert grade.grade_run(run, EXPECTED)[0]


def test_a_live_run_with_analysis_records_what_came_back_relevant():
    client = FakeClient(screen_yes=RIGHT_SCREEN_NAMES + names(FEDERAL_JOB), relevant=RIGHT_FINAL_NAMES)
    run = grade.live_run(analysis=True, client=client, config={})
    assert run["passes"][0]["screen"] == sorted(RIGHT_SCREEN + [FEDERAL_JOB])
    assert run["passes"][0]["final"] == sorted(RIGHT_FINAL)
    ok, _, problems = grade.grade_run(run, EXPECTED)
    assert not ok and all("screen" in p and FEDERAL_JOB in p for p in problems)


def test_a_live_run_fails_when_a_model_call_errors():
    """The screen flags a listing when its call errors. For the liner job that looks
    like the right answer, and it isn't the model's answer at all."""
    client = FakeClient(screen_yes=[n for n in RIGHT_SCREEN_NAMES if n != EXPECTED[LINER_JOB]["name"]],
                        fails_on=names(LINER_JOB))
    run = grade.live_run(repeat=10, client=client, config={})
    assert all(LINER_JOB in p["screen"] for p in run["passes"])
    assert run["call_errors"] == 10
    ok, _, problems = grade.grade_run(run, EXPECTED)
    assert not ok and any("10 model calls errored" in p for p in problems)


def test_a_live_run_fails_when_a_reply_comes_back_empty():
    """Found on the second review pass. A reply with nothing in it makes the screen
    flag the listing, and a reply that's only blank text reads as a no. Neither one
    is the model answering."""
    others = [n for n in RIGHT_SCREEN_NAMES if n != EXPECTED[LINER_JOB]["name"]]
    no_blocks = FakeClient(screen_yes=others, empty_on=names(LINER_JOB))
    run = grade.live_run(repeat=2, client=no_blocks, config={})
    assert run["call_errors"] == 2
    assert not grade.grade_run(run, EXPECTED)[0]

    blank_text = FakeClient(screen_yes=RIGHT_SCREEN_NAMES, empty_on=names(FEDERAL_JOB),
                            empty_content=[type("Block", (), {"text": "  "})()])
    run = grade.live_run(client=blank_text, config={})
    assert run["passes"][0]["screen"] == sorted(RIGHT_SCREEN)
    assert run["call_errors"] == 1
    assert not grade.grade_run(run, EXPECTED)[0]


def test_a_misspelled_call_errors_fails():
    run = run_of(RIGHT_SCREEN, RIGHT_FINAL)
    run["call_error"] = 3
    ok, _, problems = grade.grade_run(run, EXPECTED)
    assert not ok and "call_error" in problems[0]


def test_saving_twice_on_one_day_keeps_both_runs(tmp_path):
    run = {"date": "2027-01-02", "passes": [{"screen": RIGHT_SCREEN}]}
    first = grade.save_run(run, runs_dir=str(tmp_path))
    second = grade.save_run(run, runs_dir=str(tmp_path))
    assert first != second
    assert os.path.exists(first) and os.path.exists(second)


# ---- the command line ----

def test_exit_codes(tmp_path, capsys):
    good = tmp_path / "good.json"
    good.write_text(json.dumps(run_of(RIGHT_SCREEN, RIGHT_FINAL)))
    bad_shape = tmp_path / "bad.json"
    bad_shape.write_text(json.dumps({"passes": [{"screen": {LINER_JOB: "no"}}]}))
    assert grade.main([str(good)]) == 0
    assert grade.main([os.path.join(REPO, "runs", "2026-12-06", "answers.json")]) == 1
    assert grade.main([str(tmp_path / "not-there.json")]) == 2
    assert grade.main([str(bad_shape)]) == 2
    assert grade.main([]) == 2
    assert grade.main(["--live", "--repeat", "0"]) == 2
    assert grade.main(["--self-test"]) == 0
    capsys.readouterr()
