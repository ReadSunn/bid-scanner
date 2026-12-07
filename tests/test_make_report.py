import os
import sys

from docx import Document

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import make_report


def result(name, priority):
    return {"relevant": True, "name": name, "priority": priority, "self_perform": "RENTAL CAPABLE (with experience)",
            "bid_date": "TBD", "recommendation": "Investigate Further", "summary": f"{name} summary",
            "relevant_work": "blast and recoat", "url": "https://planroom.example/Project/Detail/X"}


def data(results):
    return {"generated": "2027-01-10T18:40:00", "mode": "INCREMENTAL", "total_scanned": 7,
            "flagged": len(results), "relevant": len(results), "results": results}


def test_briefing_ranks_high_priority_first(tmp_path):
    path, results, _, mode = make_report.build_doc(
        data([result("Low one", "LOW"), result("High one", "HIGH"), result("Medium one", "MEDIUM")]),
        "Example Industrial LLC", str(tmp_path))
    doc = Document(path)
    rows = [[c.text for c in row.cells] for row in doc.tables[0].rows]
    assert [r[0] for r in rows[1:]] == ["High one", "Medium one", "Low one"]
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "EXAMPLE INDUSTRIAL LLC" in text
    assert "INCREMENTAL scan" in text and "7 scanned" in text and "3 relevant" in text
    assert text.index("HIGH PRIORITY") < text.index("MEDIUM PRIORITY") < text.index("LOW PRIORITY")
    assert os.path.basename(path) == "Briefing_20270110_1840.docx"


def test_a_scan_with_nothing_relevant_still_gets_a_briefing(tmp_path):
    path, results, _, _ = make_report.build_doc(data([]), "Example Industrial LLC", str(tmp_path))
    doc = Document(path)
    assert "No new relevant projects found in this scan." in "\n".join(p.text for p in doc.paragraphs)
    assert doc.tables == []


def test_email_is_skipped_unless_the_config_turns_it_on(tmp_path, capsys):
    path, results, gen_dt, mode = make_report.build_doc(data([]), "Example Industrial LLC", str(tmp_path))
    make_report.send_email({}, path, results, gen_dt, mode)
    assert "Skipping send" in capsys.readouterr().out


def test_email_is_skipped_when_no_mail_server_is_set(tmp_path, capsys):
    path, results, gen_dt, mode = make_report.build_doc(data([]), "Example Industrial LLC", str(tmp_path))
    cfg = {"email": {"enabled": True, "sender_address": "bids@example.com", "app_password": "x",
                     "recipients": ["partner.one@example.com"]}}
    make_report.send_email(cfg, path, results, gen_dt, mode)
    assert "No smtp_server" in capsys.readouterr().out
