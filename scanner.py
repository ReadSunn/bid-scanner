"""Bid scanner: the analysis pipeline.

Reads a file of bid listings and works out which ones a small crew could actually do.

    python scanner.py listings.json           incremental run, only listings not seen before
    python scanner.py listings.json --full    every listing, and the seen list starts over

Tier 1: a small, cheap model reads a short slice of every listing and answers YES or NO.
Tier 2: a large model reads only the flagged ones in depth and writes its analysis as JSON.

Every run that gets as far as the listings writes scan_status.json. Whatever schedules this
reads that file to see how the run went, and treats a missing or stale one as a crash.

This is the analysis half of the scanner as I ran it until December 14, 2026. The half that
logs into a plan room and pulls the listings and documents isn't in this repo, so here the
listings come from a file. The screen and the profile I run now are newer than these.

Document strategy:
  specs, addenda, memos, proposals: read deep, that's where the scope language lives
  drawings: sample the first couple of pages, they cost a lot to read and say very little
"""
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("BID_SCANNER_DATA", os.path.join(HERE, "data"))
SEEN_FILE = os.path.join(DATA_DIR, "seen_projects.json")
RESULTS_FILE = os.path.join(DATA_DIR, "latest_results.json")
STATUS_FILE = os.path.join(DATA_DIR, "scan_status.json")   # written by every run that reads listings

# Secrets live in the user profile, outside the repo and outside anything that syncs.
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".bid-scanner", "config.json")

# Per-document page caps by type
BLUEPRINT_PAGE_CAP = 2        # drawings: just sample for context
SPEC_PAGE_CAP = 60            # specs/addenda/proposals: read deeply
TOTAL_TEXT_CAP = 60000        # overall per-project text sent to analysis

# How much of each listing the tier 1 screen gets to see
SCREEN_DETAIL_CHARS = 1000
SCREEN_SPEC_CHARS = 3000

# The fit profile. Both tiers work from it. This is my company's as it stood until
# December 14, 2026, with the names, where we're based, the dollar limits and the crew
# size taken out.
SCOPE = """
The company is an Alaska-based industrial services company founded by a crew with
extensive hands-on experience doing corrosion protection and industrial work on North Slope
oilfield infrastructure.

OWNED EQUIPMENT / ALWAYS-CAPABLE WORK (highest priority, flag these as strong matches):
- Geosynthetic liner installation (PRIMARY focus, this is the equipment the company owns)
- Basic hand tools and standard install equipment

CAPABLE WITH EQUIPMENT RENTAL (the crew has the EXPERIENCE to self-perform these if the
job justifies renting the equipment, so flag these as viable opportunities):
- Industrial coatings application (protective coatings, urethane, epoxy systems)
- Sandblasting and abrasive surface preparation
- Slabjacking / concrete leveling
- Tank maintenance, inspection, and recoating
- Heavy machinery operation (excavators, loaders, lifts, etc., all rentable)
- Secondary containment systems
- Spill containment and pond liners
- Landfill cell liners and closure membranes
- Moisture barriers and membrane systems
- Oilfield infrastructure corrosion protection and maintenance

CURRENT-STAGE GATE (the company is a SMALL, EARLY-STAGE crew, and this is the PRIMARY filter):
Treat a project as relevant only if the company could realistically self-perform the work at
small-crew scale using owned or rented equipment.
PRIME IS PREFERRED. The strongest matches are jobs the company could BID AS PRIME and
self-perform whole, or a clearly defined standalone portion it would hold as its own contract.
SUB IS SECONDARY. Do NOT reject a job solely because the company would subcontract, BUT only
flag the sub angle when the solicitation EXPLICITLY advertises a subcontract scope/package
matching the company's specialty (liner, coatings, blasting, containment) that is itself
small-crew self-performable. A prime opportunity always ranks above a comparable sub opportunity.
We will widen this net as the company grows.

JOB SIZE, BIAS SMALL: The company's first jobs will be small. Rank small self-performable
work HIGHEST. No hard dollar ceiling (a rare strong-fit larger job may still surface), but
favor the smallest cleanly biddable scope.

GEOGRAPHY, WEIGHT IT, DON'T FILTER ON IT: Favor road-system-accessible work. Do NOT drop
remote / bush-community jobs, but weigh travel and equipment transport (barge / air
mobilization) as a real cost in the recommendation and call it out in key_notes.

RELEVANT (flag these):
- Any liner/geosynthetic work (STRONG match, owned equipment).
- Coatings, sandblasting/surface prep, slabjacking, tank cleaning/recoating, secondary
  containment, pond/landfill-cell liners, moisture/membrane work, WHEN the job (or a
  cleanly biddable standalone scope) is sized for a small crew with owned/rented gear.
- A job with an EXPLICITLY advertised subcontract package matching the specialty work above,
  where that sub scope is itself small-crew self-performable (flag as SUB, lower priority
  than a comparable prime opportunity).

NOT RELEVANT, treat as PASS (do NOT flag), even if some in-scope work is buried inside:
- Large or federal prime programs, multi-million GC / IDIQ packages, or anything where the
  company would only be a minor / token sub on someone else's prime WITHOUT an explicitly
  advertised specialty subcontract package it could self-perform. "Industry Day" /
  sources-sought notices for big programs = PASS.
- Jobs requiring a licensed PE / engineer-of-record, or that are DESIGN / engineering services.
- Jobs requiring specialized certifications or trades the company does not hold (API-650/653,
  CWI, NDT, certified welders) or performance bonding beyond a small crew's reach.
- Anything needing crew size, equipment, certs, or bonding clearly beyond an early-stage
  small business.
When torn between "a small standalone scope we could bid" and "a sliver of a giant job,"
treat it as PASS.
"""

SCREEN_QUESTION = """Could the company, a SMALL, EARLY-STAGE crew, realistically self-perform THIS job at
small-crew scale, using owned or rented equipment, WITHOUT needing a licensed PE, specialized
certifications (API-650/653, CWI, NDT), certified welders, or bonding beyond a small business?
Count it YES if the company could bid it as PRIME (whole job or a clean standalone portion),
OR if the solicitation EXPLICITLY advertises a specialty subcontract package (liner, coatings,
blasting, containment) the company could self-perform. Large federal/prime programs where the
company would only be a minor sub WITH NO such advertised package, mega-program
"Industry Days," and design/engineering-services jobs = NO.
Reply one word only: YES or NO"""


def load_config():
    """Config file first, then the environment for the API key."""
    config = {}
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
    if not config.get("api_key"):
        config["api_key"] = os.environ.get("ANTHROPIC_API_KEY", "")
    return config


def make_client(config):
    import anthropic  # imported here so the tests run without the SDK installed
    return anthropic.Anthropic(api_key=config["api_key"])


def write_status(status, **extra):
    """Leave a machine-readable verdict for the scheduled task to read, so a run that got
    no listings can't pass as a quiet week. A dead API key still says OK here. The run
    procedure catches that one from the counts."""
    os.makedirs(DATA_DIR, exist_ok=True)
    data = {"generated": datetime.now().isoformat(), "status": status}
    data.update(extra)
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"STATUS: {status} {extra if extra else ''}")


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen_set):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen_set), f, indent=2)


def listing_id(listing):
    """What the seen list remembers a listing by: its own id if it has one,
    otherwise the last piece of its link."""
    if listing.get("id"):
        return str(listing["id"])
    return listing["url"].rstrip("/").split("/")[-1].split("?")[0]


def is_blueprint(doc_name, doc_ref):
    """Drawings get sampled lightly. Specs, addenda and proposals get read in full."""
    blob = (doc_name + " " + doc_ref).lower()
    spec_words = ["spec", "addend", "memo", "proposal", "rfp", "scope", "bid", "contract"]
    blueprint_words = ["blueprint", "drawing", "plan sheet", "dwg", "sheet"]
    if any(w in blob for w in spec_words):
        return False
    if any(w in blob for w in blueprint_words):
        return True
    return False  # unknown, so read it


def read_spec_text(documents):
    """Pull the text out of a listing's PDFs, with the page caps applied.
    Returns the text and how many spec documents (not drawings) were read."""
    import pdfplumber
    spec_text = ""
    docs_read = 0
    for doc in documents:
        if len(spec_text) > TOTAL_TEXT_CAP:
            break
        try:
            drawing = is_blueprint(doc.get("name", ""), doc["path"])
            page_cap = BLUEPRINT_PAGE_CAP if drawing else SPEC_PAGE_CAP
            with pdfplumber.open(doc["path"]) as pdf:
                for pg in pdf.pages[:page_cap]:
                    t = pg.extract_text()
                    if t:
                        spec_text += t + "\n"
            if not drawing:
                docs_read += 1
        except Exception as e:
            print(f"  could not read {doc.get('name', doc.get('path'))}: {type(e).__name__}")
    return spec_text, docs_read


def load_listings(path):
    """Load listings in the shape the scraper hands over: name, url, category,
    detail_text and spec_text. A listing can give local PDFs under "documents" instead
    of spec_text, and the text gets pulled from those."""
    with open(path, "r", encoding="utf-8") as f:
        listings = json.load(f)
    base = os.path.dirname(os.path.abspath(path))
    for item in listings:
        item.setdefault("category", "UNKNOWN")
        item.setdefault("detail_text", "")
        docs = item.get("documents") or []
        if docs and not item.get("spec_text"):
            for d in docs:
                if not os.path.isabs(d["path"]):
                    d["path"] = os.path.join(base, d["path"])
            item["spec_text"], item["docs_read"] = read_spec_text(docs)
            item.setdefault("doc_count", len(docs))
        item.setdefault("spec_text", "")
        item.setdefault("doc_count", 0)
        item.setdefault("docs_read", 0)
        item["detail_text"] = item["detail_text"][:2000]
        item["spec_text"] = item["spec_text"][:TOTAL_TEXT_CAP]
    return listings


def screen(client, model, projects):
    """Tier 1. One cheap call per listing and one word back."""
    print(f"\nTIER 1: screening {len(projects)} projects...")
    flagged = []
    for i, proj in enumerate(projects):
        si = (f"PROJECT: {proj['name']}\nCATEGORY: {proj['category']}\n\n"
              f"DETAIL:\n{proj['detail_text'][:SCREEN_DETAIL_CHARS]}\n")
        if proj["spec_text"]:
            si += f"\nSPECS:\n{proj['spec_text'][:SCREEN_SPEC_CHARS]}"
        try:
            s = client.messages.create(
                model=model, max_tokens=10,
                messages=[{"role": "user", "content": f"""{SCOPE}

Project info:
{si}

{SCREEN_QUESTION}"""}]
            )
            if "YES" in s.content[0].text.strip().upper():
                print(f"[{i+1}] {proj['name']} -> FLAGGED")
                flagged.append(proj)
            else:
                print(f"[{i+1}] {proj['name']} -> skip")
        except Exception:
            # If the screen can't answer, the listing goes through anyway. An extra tier 2
            # read costs a lot less than a bid that got dropped on a timeout.
            print(f"[{i+1}] screen error -> flagging to be safe")
            flagged.append(proj)
    print(f"Tier 1: {len(flagged)}/{len(projects)} flagged.")
    return flagged


def analysis_prompt(proj):
    ai = (f"PROJECT: {proj['name']}\nURL: {proj['url']}\nCATEGORY: {proj['category']}\n\n"
          f"DETAIL PAGE:\n{proj['detail_text']}\n\n")
    if proj["spec_text"]:
        ai += f"SPEC DOCUMENTS ({proj['docs_read']} read):\n{proj['spec_text']}"
    else:
        ai += "NOTE: No specs retrieved."
    return f"""You are a bid analyst for the company described below.

{SCOPE}

Analyze this project and decide final relevance. Apply the doctrine above, and weight it:
- PRIME PREFERRED over SUB. If this is only viable as a sub, it must have an EXPLICITLY
  advertised specialty subcontract package. Set self_perform to reflect PRIME vs SUB and rank
  a sub-only opportunity below a comparable prime in priority.
- BIAS SMALL. Favor small self-performable scope and reflect this in priority and
  scope_size. No hard ceiling, but the smallest cleanly biddable scope scores highest.
- GEOGRAPHY. For remote / bush locations, factor barge / air mobilization and equipment
  transport into recommendation_reason and key_notes. Favor road-system-accessible work.

{ai}

If NOT relevant: {{"relevant": false, "name": "{proj['name']}"}}

If relevant:
{{
  "relevant": true,
  "name": "{proj['name']}",
  "category": "{proj['category']}",
  "priority": "HIGH or MEDIUM or LOW",
  "self_perform": "OWNED EQUIPMENT (liner work), RENTAL CAPABLE (with experience), or SUBCONTRACT ONLY",
  "equipment_needed": "what equipment the company would need to rent, or 'owned equipment sufficient'",
  "bid_date": "exact date/time or TBD",
  "location": "city, AK",
  "summary": "2-3 sentence summary",
  "relevant_work": "specific scope items matching the company, quote spec language where possible",
  "scope_size": "Small/Medium/Large with dollar estimate",
  "recommendation": "Pursue / Investigate Further / Pass",
  "recommendation_reason": "clear reasoning incl. equipment feasibility",
  "key_notes": "bonding, prevailing wage, contacts, logistics, certifications, timeline",
  "docs_read": {proj['docs_read']}
}}

Return ONLY valid JSON."""


def analyze(client, model, flagged):
    """Tier 2. The large model reads everything we have on each flagged listing."""
    print(f"\nTIER 2: deep analysis of {len(flagged)} projects...")
    results = []
    for i, proj in enumerate(flagged):
        try:
            a = client.messages.create(
                model=model, max_tokens=1500,
                messages=[{"role": "user", "content": analysis_prompt(proj)}]
            )
            raw = a.content[0].text.strip().replace("```json", "").replace("```", "").strip()
            r = json.loads(raw)
            if r.get("relevant"):
                r["url"] = proj["url"]
                r["doc_count"] = proj["doc_count"]
                r["category"] = proj["category"]
                results.append(r)
                print(f"[{i+1}] {proj['name']} -> RELEVANT [{r.get('priority')}] {r.get('self_perform', '')}")
            else:
                print(f"[{i+1}] {proj['name']} -> not relevant")
        except Exception as e:
            print(f"[{i+1}] analysis error: {type(e).__name__}")
    return results


def run(listings, client, config, full_scan=False):
    """One scan. Returns the exit code."""
    screen_model = config.get("screen_model", "claude-haiku-4-5")
    analysis_model = config.get("analysis_model", "claude-opus-4-8")
    seen = set() if full_scan else load_seen()

    print(f"\n{'#'*50}")
    print(f"  MODE: {'FULL SCAN (resetting memory)' if full_scan else 'INCREMENTAL (new projects only)'}")
    print(f"  Previously seen projects: {len(seen)}")
    print(f"{'#'*50}")

    if not listings:
        write_status("ZERO_PROJECTS", note="Got 0 listings. The source likely changed. Seen memory NOT updated.")
        return 3
    all_ids = {listing_id(l) for l in listings}

    # INCREMENTAL FILTER
    todo = listings
    if not full_scan:
        todo = [l for l in listings if listing_id(l) not in seen]
        print(f"\nIncremental filter: {len(listings)} total, {len(todo)} are NEW since last scan.")

    if not todo:
        print("\nNo new projects to analyze. Exiting.")
        write_status("OK_NO_NEW", listed=len(all_ids), new=0)
        save_seen(seen | all_ids)
        return 0

    flagged = screen(client, screen_model, todo)
    results = analyze(client, analysis_model, flagged)

    # SAVE RESULTS
    run_meta = {
        "generated": datetime.now().isoformat(),
        "mode": "FULL" if full_scan else "INCREMENTAL",
        "total_scanned": len(todo),
        "flagged": len(flagged),
        "relevant": len(results),
        "results": results,
    }
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(run_meta, f, indent=2)
    print(f"\nResults saved to {RESULTS_FILE}")

    # UPDATE SEEN MEMORY
    seen |= all_ids
    save_seen(seen)
    print(f"Memory updated: {len(seen)} projects now tracked as seen.")
    write_status("OK", listed=len(all_ids), new=len(todo), flagged=len(flagged), relevant=len(results))

    print(f"\n{'='*50}\nDONE. {len(results)} relevant projects this run.")
    print("Run make_report.py to generate the Word briefing.")
    print(f"{'='*50}")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    full_scan = "--full" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print("usage: python scanner.py listings.json [--full]")
        return 1
    config = load_config()
    if not config.get("api_key"):
        print("No API key. Put one in ~/.bid-scanner/config.json or set ANTHROPIC_API_KEY.")
        return 1
    return run(load_listings(paths[0]), make_client(config), config, full_scan=full_scan)


if __name__ == "__main__":
    sys.exit(main())
