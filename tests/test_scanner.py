"""These run the pipeline against a fake model, so they need no API key and cost nothing.

    pip install pytest reportlab
    pytest

reportlab is only there to make two small PDFs for the page cap test. Without it that
one test is skipped.
"""
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scanner


class FakeReply:
    def __init__(self, text):
        self.content = [type("Block", (), {"text": text})()]


class FakeMessages:
    """Stands in for client.messages. Tier 1 calls ask for 10 tokens, tier 2 for 1500,
    and that's how it tells them apart."""

    def __init__(self, yes=(), analysis=None, screen_fails=False, analysis_fails=False):
        self.yes = set(yes)
        self.analysis = analysis or {}
        self.screen_fails = screen_fails
        self.analysis_fails = analysis_fails
        self.screen_prompts = []
        self.analysis_prompts = []

    def create(self, model, max_tokens, messages):
        prompt = messages[0]["content"]
        name = re.search(r"PROJECT: (.*)", prompt).group(1)
        if max_tokens == 10:
            self.screen_prompts.append(prompt)
            if self.screen_fails:
                raise RuntimeError("401 invalid x-api-key")
            return FakeReply("YES" if name in self.yes else "NO")
        self.analysis_prompts.append(prompt)
        if self.analysis_fails:
            raise RuntimeError("401 invalid x-api-key")
        return FakeReply(self.analysis.get(name, json.dumps({"relevant": False, "name": name})))


class FakeClient:
    def __init__(self, **kw):
        self.messages = FakeMessages(**kw)


def listing(n, **kw):
    base = {
        "id": f"P-{n}", "name": f"Project {n}", "url": f"https://planroom.example/Project/Detail/P-{n}",
        "category": "ACTIVE BIDDING", "detail_text": f"Project {n} scope text",
        "spec_text": "spec text", "doc_count": 2, "docs_read": 1,
    }
    base.update(kw)
    return base


def relevant(name, priority="HIGH"):
    return json.dumps({"relevant": True, "name": name, "priority": priority,
                       "self_perform": "OWNED EQUIPMENT (liner work)"})


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    """Point every file the scanner writes at a temp folder."""
    monkeypatch.setattr(scanner, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(scanner, "SEEN_FILE", str(tmp_path / "seen_projects.json"))
    monkeypatch.setattr(scanner, "RESULTS_FILE", str(tmp_path / "latest_results.json"))
    monkeypatch.setattr(scanner, "STATUS_FILE", str(tmp_path / "scan_status.json"))
    return tmp_path


def status(data_dir):
    return json.loads((data_dir / "scan_status.json").read_text())


def seen(data_dir):
    return json.loads((data_dir / "seen_projects.json").read_text())


# ---- tier 1 ----

def test_screen_passes_only_the_yes_answers():
    client = FakeClient(yes={"Project 2"})
    flagged = scanner.screen(client, "small-model", [listing(1), listing(2), listing(3)])
    assert [p["name"] for p in flagged] == ["Project 2"]


def test_screen_flags_a_listing_when_the_call_errors():
    client = FakeClient(screen_fails=True)
    flagged = scanner.screen(client, "small-model", [listing(1), listing(2)])
    assert len(flagged) == 2


def test_screen_only_sees_a_slice_of_the_listing():
    long_detail = "D" * 1000 + "PAST-THE-DETAIL-CUT"
    long_spec = "S" * 3000 + "PAST-THE-SPEC-CUT"
    client = FakeClient()
    scanner.screen(client, "small-model", [listing(1, detail_text=long_detail, spec_text=long_spec)])
    prompt = client.messages.screen_prompts[0]
    assert "D" * 1000 in prompt and "S" * 3000 in prompt
    assert "PAST-THE-DETAIL-CUT" not in prompt
    assert "PAST-THE-SPEC-CUT" not in prompt


# ---- tier 2 ----

def test_analyze_reads_json_inside_a_code_fence_and_drops_not_relevant():
    fenced = "```json\n" + relevant("Project 1") + "\n```"
    client = FakeClient(analysis={"Project 1": fenced})
    results = scanner.analyze(client, "large-model", [listing(1), listing(2)])
    assert [r["name"] for r in results] == ["Project 1"]
    assert results[0]["url"].endswith("P-1")
    assert results[0]["doc_count"] == 2


def test_analyze_gets_the_whole_spec_text_not_the_slice():
    spec = "S" * 3000 + "PAST-THE-SPEC-CUT"
    client = FakeClient()
    scanner.analyze(client, "large-model", [listing(1, spec_text=spec)])
    assert "PAST-THE-SPEC-CUT" in client.messages.analysis_prompts[0]


def test_one_bad_analysis_does_not_stop_the_rest():
    client = FakeClient(analysis={"Project 1": "this is not json", "Project 2": relevant("Project 2")})
    results = scanner.analyze(client, "large-model", [listing(1), listing(2)])
    assert [r["name"] for r in results] == ["Project 2"]


# ---- a whole run ----

def test_first_run_screens_everything_and_remembers_it(data_dir):
    client = FakeClient(yes={"Project 1"}, analysis={"Project 1": relevant("Project 1")})
    code = scanner.run([listing(1), listing(2), listing(3)], client, {})
    assert code == 0
    assert status(data_dir)["status"] == "OK"
    assert {k: status(data_dir)[k] for k in ("listed", "new", "flagged", "relevant")} == {
        "listed": 3, "new": 3, "flagged": 1, "relevant": 1}
    assert seen(data_dir) == ["P-1", "P-2", "P-3"]
    saved = json.loads((data_dir / "latest_results.json").read_text())
    assert saved["mode"] == "INCREMENTAL" and saved["results"][0]["name"] == "Project 1"


def test_second_run_only_screens_what_is_new(data_dir):
    scanner.run([listing(1), listing(2)], FakeClient(), {})
    client = FakeClient()
    scanner.run([listing(1), listing(2), listing(3)], client, {})
    assert len(client.messages.screen_prompts) == 1
    assert "PROJECT: Project 3" in client.messages.screen_prompts[0]
    assert status(data_dir)["new"] == 1


def test_nothing_new_says_so_and_calls_no_model(data_dir):
    scanner.run([listing(1)], FakeClient(), {})
    client = FakeClient()
    code = scanner.run([listing(1)], client, {})
    assert code == 0
    s = status(data_dir)
    assert (s["status"], s["listed"], s["new"]) == ("OK_NO_NEW", 1, 0)
    assert client.messages.screen_prompts == []


def test_zero_listings_fails_loud_and_leaves_the_seen_list_alone(data_dir):
    scanner.run([listing(1)], FakeClient(), {})
    code = scanner.run([], FakeClient(), {})
    assert code == 3
    assert status(data_dir)["status"] == "ZERO_PROJECTS"
    assert seen(data_dir) == ["P-1"]


def test_full_scan_screens_everything_again(data_dir):
    scanner.run([listing(1), listing(2)], FakeClient(), {})
    client = FakeClient()
    scanner.run([listing(1), listing(2)], client, {}, full_scan=True)
    assert len(client.messages.screen_prompts) == 2
    assert json.loads((data_dir / "latest_results.json").read_text())["mode"] == "FULL"


def test_a_dead_api_key_shows_up_as_everything_flagged_and_nothing_relevant(data_dir):
    """The script itself still says OK here. This is the pattern the run procedure checks
    for before it reports anything, because it is what a broken key looks like."""
    client = FakeClient(screen_fails=True, analysis_fails=True)
    scanner.run([listing(n) for n in range(1, 7)], client, {})
    s = status(data_dir)
    assert s["status"] == "OK"
    assert s["flagged"] == s["new"] == 6 and s["relevant"] == 0


def test_models_come_from_the_config(data_dir):
    calls = []

    class Recording(FakeMessages):
        def create(self, model, max_tokens, messages):
            calls.append(model)
            return super().create(model, max_tokens, messages)

    client = FakeClient()
    client.messages = Recording(yes={"Project 1"})
    scanner.run([listing(1)], client, {"screen_model": "small-x", "analysis_model": "large-y"})
    assert calls == ["small-x", "large-y"]


# ---- listings and documents ----

def test_listing_id_falls_back_to_the_end_of_the_link():
    assert scanner.listing_id({"id": "A-1", "url": "x"}) == "A-1"
    assert scanner.listing_id({"url": "https://planroom.example/Project/Detail/2027-0A11?tab=Docs"}) == "2027-0A11"


@pytest.mark.parametrize("name,expected", [
    ("Project Manual and Specifications.pdf", False),
    ("Addendum 2.pdf", False),
    ("Civil Drawings.pdf", True),
    ("Sheet C-101.pdf", True),
    ("Bid Drawings.pdf", False),      # "bid" wins, so a mislabeled spec book still gets read
    ("Photos.pdf", False),            # unknown, so read it
])
def test_drawings_are_told_apart_from_specs(name, expected):
    assert scanner.is_blueprint(name, "docs/" + name) is expected


def test_load_listings_fills_in_what_a_listing_leaves_out(tmp_path):
    path = tmp_path / "listings.json"
    path.write_text(json.dumps([{"name": "Bare", "url": "https://planroom.example/Project/Detail/B-1",
                                 "detail_text": "x" * 5000}]))
    item = scanner.load_listings(str(path))[0]
    assert item["category"] == "UNKNOWN" and item["spec_text"] == "" and item["docs_read"] == 0
    assert len(item["detail_text"]) == 2000


def test_load_listings_cuts_spec_text_at_the_total_cap(tmp_path):
    path = tmp_path / "listings.json"
    path.write_text(json.dumps([{"name": "Long", "url": "https://planroom.example/Project/Detail/L-1",
                                 "spec_text": "s" * (scanner.TOTAL_TEXT_CAP + 500)}]))
    assert len(scanner.load_listings(str(path))[0]["spec_text"]) == scanner.TOTAL_TEXT_CAP


def test_pdf_text_is_capped_by_document_type(tmp_path, monkeypatch):
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")

    def make_pdf(path, label, pages):
        c = canvas.Canvas(str(path))
        for n in range(1, pages + 1):
            c.drawString(72, 720, f"{label} page {n}")
            c.showPage()
        c.save()

    make_pdf(tmp_path / "Specifications.pdf", "SPEC", 5)
    make_pdf(tmp_path / "Civil Drawings.pdf", "DRAWING", 5)
    monkeypatch.setattr(scanner, "SPEC_PAGE_CAP", 4)
    path = tmp_path / "listings.json"
    path.write_text(json.dumps([{
        "name": "With PDFs", "url": "https://planroom.example/Project/Detail/W-1",
        "documents": [{"name": "Specifications.pdf", "path": "Specifications.pdf"},
                      {"name": "Civil Drawings.pdf", "path": "Civil Drawings.pdf"}],
    }]))
    item = scanner.load_listings(str(path))[0]
    assert "SPEC page 4" in item["spec_text"] and "SPEC page 5" not in item["spec_text"]
    assert "DRAWING page 2" in item["spec_text"] and "DRAWING page 3" not in item["spec_text"]
    assert item["docs_read"] == 1 and item["doc_count"] == 2
