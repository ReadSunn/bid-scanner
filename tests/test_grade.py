"""Tests for the grader in checks/grade.py. They use a fake model, so they need no API key.

The grader is what tells me whether the screen got the sample listings right, so it gets
checked the same way everything else does. The one that matters most is the test that a
grader which passes everything gets caught by its own self-test.
"""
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
RECOAT_JOB = "2027-0A12"      # marked either at both stages
FEDERAL_JOB = "2027-0A13"     # either at the screen, no at the end
RELINING_JOB = "2027-0A16"


def run_of(screen, final=None):
    one = {"screen": screen}
    if final is not None:
        one["final"] = final
    return {"passes": [one]}


RIGHT_SCREEN = grade.right_answers(EXPECTED, "screen")
RIGHT_FINAL = grade.right_answers(EXPECTED, "final")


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
    with_recoat = grade.grade_run(run_of(RIGHT_SCREEN + [RECOAT_JOB], RIGHT_FINAL + [RECOAT_JOB]), EXPECTED)
    without_recoat = grade.grade_run(run_of(RIGHT_SCREEN, RIGHT_FINAL), EXPECTED)
    assert with_recoat[0] and without_recoat[0]


def test_the_federal_job_can_pass_the_screen_but_not_tier_2():
    ok, _, _ = grade.grade_run(run_of(RIGHT_SCREEN + [FEDERAL_JOB], RIGHT_FINAL), EXPECTED)
    assert ok
    ok, _, problems = grade.grade_run(run_of(RIGHT_SCREEN + [FEDERAL_JOB], RIGHT_FINAL + [FEDERAL_JOB]), EXPECTED)
    assert not ok and FEDERAL_JOB in problems[0]


def test_an_id_that_is_not_in_the_expected_file_fails():
    ok, _, problems = grade.grade_run(run_of(RIGHT_SCREEN + ["2027-TYPO"]), EXPECTED)
    assert not ok and "2027-TYPO" in problems[0]


def test_a_run_with_no_passes_fails():
    ok, _, _ = grade.grade_run({"passes": []}, EXPECTED)
    assert not ok


def test_every_pass_has_to_be_right():
    run = {"passes": [{"screen": RIGHT_SCREEN}, {"screen": []}, {"screen": RIGHT_SCREEN}]}
    ok, _, problems = grade.grade_run(run, EXPECTED)
    assert not ok
    assert all(p.startswith("pass 2") for p in problems)


def test_every_sample_listing_has_an_expected_answer():
    """If a listing gets added to the samples or taken out, this fails until expected.json matches."""
    with open(grade.SAMPLE_LISTINGS, "r", encoding="utf-8") as f:
        sample_ids = {l["id"] for l in json.load(f)}
    assert sample_ids == set(EXPECTED)
    for entry in EXPECTED.values():
        assert entry["screen"] in ("yes", "no", "either")
        assert entry["final"] in ("yes", "no", "either")
        assert entry["why"]


# ---- the check on the check ----

def test_the_self_test_catches_every_planted_wrong_answer():
    ok, lines = grade.self_test(EXPECTED)
    assert ok
    planted, caught = map(int, re.search(r"(\d+) planted wrong answers, (\d+) caught", lines[0]).groups())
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

    def __init__(self, screen_yes, relevant):
        self.screen_yes, self.relevant = set(screen_yes), set(relevant)

    def create(self, model, max_tokens, messages):
        name = re.search(r"PROJECT: (.*)", messages[0]["content"]).group(1)
        if max_tokens == 10:
            return FakeReply("YES" if name in self.screen_yes else "NO")
        return FakeReply(json.dumps({"relevant": name in self.relevant, "name": name}))


class FakeClient:
    def __init__(self, screen_yes=(), relevant=()):
        self.messages = FakeMessages(screen_yes, relevant)


def names(*ids):
    return [EXPECTED[i]["name"] for i in ids]


def test_a_live_run_records_what_the_screen_flagged():
    client = FakeClient(screen_yes=names(LINER_JOB, RELINING_JOB))
    run = grade.live_run(repeat=3, client=client, config={})
    assert len(run["passes"]) == 3
    assert all(p == {"screen": [LINER_JOB, RELINING_JOB]} for p in run["passes"])
    assert grade.grade_run(run, EXPECTED)[0]


def test_a_live_run_with_analysis_records_what_came_back_relevant():
    client = FakeClient(screen_yes=names(LINER_JOB, FEDERAL_JOB, RELINING_JOB),
                        relevant=names(LINER_JOB, RELINING_JOB))
    run = grade.live_run(analysis=True, client=client, config={})
    assert run["passes"][0]["screen"] == [LINER_JOB, FEDERAL_JOB, RELINING_JOB]
    assert run["passes"][0]["final"] == [LINER_JOB, RELINING_JOB]
    assert grade.grade_run(run, EXPECTED)[0]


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
    assert grade.main([str(good)]) == 0
    assert grade.main([os.path.join(REPO, "runs", "2026-12-06", "answers.json")]) == 1
    assert grade.main([str(tmp_path / "not-there.json")]) == 2
    assert grade.main([]) == 2
    assert grade.main(["--self-test"]) == 0
    capsys.readouterr()
