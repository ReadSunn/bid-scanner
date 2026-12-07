"""Word briefing and email delivery.

    python make_report.py                  builds from data/latest_results.json
    python make_report.py results.json     builds from another results file

Builds a .docx ranked by priority. If email is turned on in the config it then sends the
briefing to everyone on the recipients list over SMTP with STARTTLS (port 587).
"""
import json
import os
import smtplib
import sys
from datetime import datetime
from email.message import EmailMessage

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("BID_SCANNER_DATA", os.path.join(HERE, "data"))
RESULTS_FILE = os.path.join(DATA_DIR, "latest_results.json")
OUT_DIR = os.path.join(HERE, "out")
# Secrets live in the user profile, outside the repo and outside anything that syncs.
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".bid-scanner", "config.json")

NAVY = RGBColor(0x1F, 0x38, 0x64)
DARKRED = RGBColor(0xA0, 0x20, 0x20)
GRAY = RGBColor(0x55, 0x55, 0x55)
PRIORITY_COLORS = {"HIGH": DARKRED, "MEDIUM": NAVY, "LOW": GRAY}


def add_heading(doc, text, size, color, bold=True, sb=12, sa=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    r = p.add_run(text)
    r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = color; r.font.name = "Arial"
    return p


def add_field(doc, label, value):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    lr = p.add_run(f"{label}: "); lr.font.bold = True
    lr.font.size = Pt(10); lr.font.name = "Arial"
    vr = p.add_run(str(value) if value else "N/A")
    vr.font.size = Pt(10); vr.font.name = "Arial"


def add_block(doc, label, value):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(1)
    lr = p.add_run(label); lr.font.bold = True
    lr.font.size = Pt(10); lr.font.color.rgb = NAVY; lr.font.name = "Arial"
    b = doc.add_paragraph(); b.paragraph_format.space_after = Pt(6)
    br = b.add_run(str(value) if value else "N/A")
    br.font.size = Pt(10); br.font.name = "Arial"


def build_doc(data, company_name="Example Industrial LLC", out_dir=None):
    out_dir = out_dir or OUT_DIR
    results = data.get("results", [])
    gen_dt = datetime.fromisoformat(data["generated"])
    mode = data.get("mode", "SCAN")

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Arial"; style.font.size = Pt(10)

    t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run(company_name.upper())
    tr.font.size = Pt(22); tr.font.bold = True; tr.font.color.rgb = NAVY; tr.font.name = "Arial"

    s = doc.add_paragraph(); s.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = s.add_run("Bid Opportunity Briefing")
    sr.font.size = Pt(13); sr.font.bold = True; sr.font.color.rgb = GRAY; sr.font.name = "Arial"

    m = doc.add_paragraph(); m.alignment = WD_ALIGN_PARAGRAPH.CENTER
    mr = m.add_run(f"{mode} scan  |  {gen_dt.strftime('%B %d, %Y at %I:%M %p')}  |  "
                   f"{data.get('total_scanned', 0)} scanned  |  {len(results)} relevant")
    mr.font.size = Pt(9); mr.font.italic = True; mr.font.color.rgb = GRAY; mr.font.name = "Arial"

    doc.add_paragraph("_" * 70).alignment = WD_ALIGN_PARAGRAPH.CENTER

    if not results:
        doc.add_paragraph().add_run("No new relevant projects found in this scan.").font.size = Pt(11)
    else:
        add_heading(doc, "AT A GLANCE", 13, NAVY)
        tbl = doc.add_table(rows=1, cols=5)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.style = "Table Grid"
        for c, txt in zip(tbl.rows[0].cells, ["Project", "Priority", "Self-Perform", "Bid Date", "Rec."]):
            r = c.paragraphs[0].add_run(txt)
            r.font.bold = True; r.font.size = Pt(9); r.font.color.rgb = NAVY; r.font.name = "Arial"

        order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        rs = sorted(results, key=lambda r: order.get(r.get("priority", "LOW"), 3))
        for r in rs:
            row = tbl.add_row().cells
            for c, v in zip(row, [r.get("name"), r.get("priority"), r.get("self_perform"),
                                  r.get("bid_date"), r.get("recommendation")]):
                rr = c.paragraphs[0].add_run(str(v) if v else "N/A")
                rr.font.size = Pt(8); rr.font.name = "Arial"
        doc.add_paragraph()

        for plabel in ["HIGH", "MEDIUM", "LOW"]:
            group = [r for r in rs if r.get("priority") == plabel]
            if not group:
                continue
            add_heading(doc, f"{plabel} PRIORITY  ({len(group)})", 14,
                        PRIORITY_COLORS.get(plabel, NAVY), sb=16)
            for r in group:
                add_heading(doc, r.get("name", "N/A"), 12, NAVY, sb=10, sa=2)
                add_field(doc, "Category", r.get("category"))
                add_field(doc, "Self-Perform Path", r.get("self_perform"))
                add_field(doc, "Equipment Needed", r.get("equipment_needed"))
                add_field(doc, "Bid Date", r.get("bid_date"))
                add_field(doc, "Location", r.get("location"))
                add_field(doc, "Scope Size", r.get("scope_size"))
                add_field(doc, "Recommendation", r.get("recommendation"))
                add_field(doc, "Documents", f"{r.get('doc_count', 0)} found, {r.get('docs_read', 0)} specs read")
                add_field(doc, "Link", r.get("url"))
                add_block(doc, "Summary", r.get("summary"))
                add_block(doc, "Relevant Work", r.get("relevant_work"))
                add_block(doc, "Why / Recommendation Reasoning", r.get("recommendation_reason"))
                add_block(doc, "Key Notes", r.get("key_notes"))
                doc.add_paragraph("_" * 70)

    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"Briefing_{gen_dt.strftime('%Y%m%d_%H%M')}.docx")
    doc.save(out_path)
    return out_path, results, gen_dt, mode


def send_email(cfg, doc_path, results, gen_dt, mode):
    email_cfg = cfg.get("email", {})
    if not email_cfg.get("enabled"):
        print("Email disabled in config (email.enabled = false). Skipping send.")
        return

    sender = email_cfg["sender_address"]
    app_pw = email_cfg["app_password"]
    recipients = email_cfg["recipients"]
    smtp_server = email_cfg.get("smtp_server")
    if not smtp_server:
        print("No smtp_server in the email config. Skipping send.")
        return
    smtp_port = email_cfg.get("smtp_port", 587)

    n = len(results)
    high = sum(1 for r in results if r.get("priority") == "HIGH")
    subject = (f"Bid Briefing: {n} new opportunity(s), "
               f"{high} high priority, {gen_dt.strftime('%b %d')}")

    lines = [f"{cfg.get('company_name', 'Bid scanner')}: {mode} scan",
             gen_dt.strftime("%B %d, %Y at %I:%M %p"), ""]
    if n == 0:
        lines.append("No new relevant projects this scan.")
    else:
        lines.append(f"{n} relevant project(s) found. Full briefing attached.")
        lines.append("")
        order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        for r in sorted(results, key=lambda x: order.get(x.get("priority", "LOW"), 3)):
            lines.append(f"[{r.get('priority')}] {r.get('name')}: {r.get('recommendation')}")
            lines.append(f"    {r.get('self_perform', '')} | Bid: {r.get('bid_date', '')}")
    body = "\n".join(lines)

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(body)

    with open(doc_path, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=os.path.basename(doc_path),
        )

    print(f"Sending email to {len(recipients)} recipient(s)...")
    # STARTTLS on port 587, NOT SSL
    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender, app_pw)
        server.send_message(msg)
    print("Email sent successfully.")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    results_file = argv[0] if argv else RESULTS_FILE
    if not os.path.exists(results_file):
        print(f"No results file at {results_file}. Run scanner.py first.")
        return 1
    with open(results_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    cfg = {}
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)

    doc_path, results, gen_dt, mode = build_doc(data, cfg.get("company_name", "Example Industrial LLC"))
    print(f"Word briefing saved to: {doc_path}")

    try:
        send_email(cfg, doc_path, results, gen_dt, mode)
    except Exception as e:
        print(f"Email send failed: {type(e).__name__}")
        print("The Word briefing was still saved locally. Check the config and try again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
