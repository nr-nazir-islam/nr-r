#!/usr/bin/env python3
"""
NR FB Reporter — responsible report-preparation assistant.

Prepares truthful report drafts and opens Facebook's official reporting pages in the user's
normal browser. The browser may use its own existing signed-in session/cookies; this app
never reads, imports, exports, stores, or transmits cookies and never submits reports.
"""

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import csv
import json
import re
import urllib.error
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "report_cases.json"
DRAFT_DIR = ROOT / "report_drafts"
PROXY_CONFIG = ROOT / "proxy_config.json"

HELP_URL = "https://www.facebook.com/help/181495968648557"
IMPERSONATION_URL = "https://www.facebook.com/help/contact/295309487309948"

CATEGORIES = {
    "1": ("Fake account", "A profile appears to use a fabricated identity."),
    "2": ("Impersonation", "A profile appears to pretend to be a real person or organization."),
    "3": ("Scam or fraud", "Content appears to involve deception, fraud, or an attempt to obtain money or information."),
    "4": ("Harassment or bullying", "Content appears to target someone with harassment or bullying."),
    "5": ("Spam", "Content appears repetitive, deceptive, or unwanted."),
    "6": ("Threatening content", "Content appears to contain a credible threat or encouragement of violence."),
    "7": ("Other policy concern", "Describe the specific content and the policy concern in factual terms."),
}

FOUR_LISTS = {
    "1": "Fake account",
    "2": "Impersonation",
    "3": "Scam or fraud",
    "4": "Harassment or bullying",
}


def valid_facebook_url(value: str) -> bool:
    try:
        parsed = urlparse(value.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        return parsed.scheme == "https" and (
            host == "facebook.com"
            or host.endswith(".facebook.com")
            or host == "fb.com"
            or host.endswith(".fb.com")
        )
    except ValueError:
        return False


def load_cases():
    if not DATA_FILE.exists():
        return []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        print("Warning: history file could not be read.")
        return []


def save_cases(cases):
    DATA_FILE.write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")


def make_case_id():
    return datetime.now(timezone.utc).strftime("NR-%Y%m%d-%H%M%S")


def load_proxy_config():
    if not PROXY_CONFIG.exists():
        return {"enabled": False, "proxy_url": ""}
    try:
        value = json.loads(PROXY_CONFIG.read_text(encoding="utf-8"))
        if isinstance(value, dict):
            return {
                "enabled": bool(value.get("enabled")),
                "proxy_url": str(value.get("proxy_url", "")).strip(),
            }
    except (OSError, json.JSONDecodeError):
        print("Warning: proxy configuration could not be read.")
    return {"enabled": False, "proxy_url": ""}


def get_proxy_opener():
    """Build a urllib opener using the saved HTTP(S) proxy if enabled."""
    config = load_proxy_config()
    if not config["enabled"] or not config["proxy_url"]:
        return urllib.request.build_opener()
    proxy_url = config["proxy_url"]
    handler = urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url})
    return urllib.request.build_opener(handler)


def open_url(url):
    config = load_proxy_config()
    if config["enabled"] and config["proxy_url"]:
        print(f"Note: Saved proxy profile is {config['proxy_url']}.")
        print("Make sure your system/browser proxy matches if you want browser traffic routed through it.")
    print("Opening:", url)
    webbrowser.open(url)


def prepare_report():
    print("\nREPORT CATEGORIES")
    for key, (label, _) in CATEGORIES.items():
        print(f" {key}. {label}")
    choice = input("\nCategory number: ").strip()
    if choice not in CATEGORIES:
        print("Invalid category.")
        return

    category, guidance = CATEGORIES[choice]
    url = input("Facebook content/profile URL (https://...): ").strip()
    if not valid_facebook_url(url):
        print("Invalid URL. Use an HTTPS facebook.com or fb.com address.")
        return

    facts = input("What specifically happened? (factual, optional): ").strip()
    date_seen = input("When did you see it? (optional): ").strip()
    evidence = input("Evidence filename/reference (optional; do not paste passwords/private data): ").strip()

    print("\nBefore saving: only report content you reasonably believe violates the rules.")
    truthful = input("Are these details accurate to the best of your knowledge? (y/N): ").strip().lower()
    if truthful != "y":
        print("Not saved. Please verify the information first.")
        return

    case = {
        "case_id": make_case_id(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "category": category,
        "url": url,
        "facts": facts,
        "date_seen": date_seen,
        "evidence_reference": evidence,
        "status": "Draft prepared — not submitted",
    }
    cases = load_cases()
    cases.append(case)
    save_cases(cases)

    DRAFT_DIR.mkdir(exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", case["case_id"])
    draft_path = DRAFT_DIR / f"{safe_id}.txt"
    draft = (
        "NR FB REPORT — DRAFT ONLY\n"
        "=========================\n"
        f"Case ID: {case['case_id']}\n"
        f"Category: {category}\n"
        f"Content URL: {url}\n"
        f"Date observed: {date_seen or 'Not provided'}\n\n"
        "FACTUAL DESCRIPTION\n"
        f"{facts or 'Not provided — add a factual description before submitting.'}\n\n"
        "EVIDENCE REFERENCE\n"
        f"{evidence or 'None provided'}\n\n"
        f"Category guidance: {guidance}\n\n"
        "STATUS: NOT SUBMITTED. Review the details and submit manually through Facebook.\n"
    )
    draft_path.write_text(draft, encoding="utf-8")

    print("\nSaved successfully.")
    print("Case ID:", case["case_id"])
    print("Draft:", draft_path)
    print("History:", DATA_FILE)
    print("No report has been sent to Facebook.")

    if input("\nOpen Facebook reporting Help Center? (y/N): ").strip().lower() == "y":
        if choice == "2":
            open_url(IMPERSONATION_URL)
        else:
            open_url(HELP_URL)


def show_four_lists():
    """Show saved local drafts grouped into four review lists."""
    cases = load_cases()
    print("\nFOUR REVIEW LISTS — LOCAL DRAFTS ONLY")
    for number, category in FOUR_LISTS.items():
        matching = [c for c in cases if c.get("category") == category]
        print(f"\n[{number}] {category} — {len(matching)} case(s)")
        if not matching:
            print("  (empty)")
            continue
        for case in matching:
            print(f"  {case.get('case_id', 'N/A')} | {case.get('url', '')}")
            print(f"    Status: {case.get('status', 'Draft')}")
    print("\nThese lists organize drafts only; nothing is sent to Facebook.")


def show_history():
    cases = load_cases()
    if not cases:
        print("\nNo saved report drafts yet.")
        return
    print(f"\nSAVED CASES: {len(cases)}")
    for i, case in enumerate(cases, 1):
        print(f"\n{i}. {case.get('case_id', 'N/A')} | {case.get('category', 'N/A')}")
        print("   URL:", case.get("url", ""))
        print("   Status:", case.get("status", ""))


def open_reporting_page():
    print("\n1. Facebook Help Center")
    print("2. Impersonation / fake account form")
    choice = input("Choose: ").strip()
    if choice == "1":
        open_url(HELP_URL)
    elif choice == "2":
        open_url(IMPERSONATION_URL)
    else:
        print("Invalid choice.")



def open_case_reporting_workflow():
    """Open the official reporting route for one saved case; user submits manually."""
    cases = load_cases()
    if not cases:
        print("\nNo saved cases. Prepare a truthful draft first.")
        return

    print("\nSELECT A CASE TO REVIEW")
    for index, case in enumerate(cases, 1):
        print(f"[{index}] {case.get('case_id', 'N/A')} | {case.get('category', 'N/A')} | {case.get('status', 'Draft')}")
        print(f"    {case.get('url', '')}")

    try:
        selected = int(input("Case number (0 to cancel): ").strip())
    except ValueError:
        print("Enter a valid case number.")
        return
    if selected == 0:
        return
    if not 1 <= selected <= len(cases):
        print("Case number is out of range.")
        return

    case = cases[selected - 1]
    print("\nCASE REVIEW")
    print("Case ID:", case.get("case_id", "N/A"))
    print("Category:", case.get("category", "N/A"))
    print("Content URL:", case.get("url", ""))
    print("Factual description:", case.get("facts", "Not provided"))
    print("Evidence reference:", case.get("evidence_reference", "None"))
    print("\nOpen the relevant official Facebook reporting page in your browser.")
    print("Review the content and submit only if the information is accurate and genuinely violates a rule.")
    print("Your normal browser may already have a signed-in Facebook session.")
    print("The browser manages its own cookies; this program never accesses or stores them.")
    print("Review the page and click Facebook's Submit button yourself. This program cannot submit on your behalf.")

    if case.get("category") == "Impersonation" or case.get("category") == "Fake account":
        open_url(IMPERSONATION_URL)
    else:
        open_url(HELP_URL)

    print("\n[1] I submitted this case manually on Facebook")
    print("[2] I opened the page but have NOT submitted")
    print("[0] Leave status unchanged")
    action = input("Update case status: ").strip()
    if action == "1":
        case["status"] = "Submitted manually — user-confirmed"
        case["submitted_at"] = datetime.now(timezone.utc).isoformat()
        print("Status saved as manually submitted (based on your confirmation).")
    elif action == "2":
        case["status"] = "Official reporting page opened — not submitted"
        print("Status saved. No submission is recorded.")
    elif action == "0":
        print("Status unchanged.")
        return
    else:
        print("Invalid choice; status unchanged.")
        return
    save_cases(cases)


def extract_urls(file_path):
    """Read Facebook URLs from a local TXT or CSV file; never fetch remote pages."""
    path = Path(file_path.strip().strip('"'))
    if not path.is_file() or path.suffix.lower() not in {".txt", ".csv"}:
        raise ValueError("Choose an existing .txt or .csv file.")
    raw_urls = []
    if path.suffix.lower() == ".txt":
        raw_urls = path.read_text(encoding="utf-8-sig").splitlines()
    else:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            sample = handle.read(2048)
            handle.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample)
            except csv.Error:
                dialect = csv.excel
            for row in csv.reader(handle, dialect):
                raw_urls.extend(row)
    found = []
    seen = set()
    for item in raw_urls:
        for candidate in re.findall(r"https?://[^\s,;]+", item.strip()):
            candidate = candidate.rstrip(").]}>'\"")
            if valid_facebook_url(candidate):
                normalized = candidate.rstrip("/").lower()
                if normalized not in seen:
                    seen.add(normalized)
                    found.append(candidate)
    return found


def bulk_import():
    print("\nBULK CASE IMPORT — INDIVIDUAL DRAFTS ONLY")
    print("Import URLs you are authorized and have a genuine reason to review.")
    file_path = input("Path to .txt or .csv file: ").strip()
    try:
        urls = extract_urls(file_path)
    except (OSError, UnicodeError, ValueError) as exc:
        print("Import error:", exc)
        return
    if not urls:
        print("No valid, unique Facebook URLs found.")
        return

    print(f"Found {len(urls)} unique URL(s).")
    try:
        batch_size = int(input("How many cases to prepare in this batch? (1-20): ").strip())
    except ValueError:
        print("Enter a whole number from 1 to 20.")
        return
    if not 1 <= batch_size <= 20:
        print("Batch size must be between 1 and 20.")
        return
    urls = urls[:batch_size]

    print("\nREPORT CATEGORIES")
    for key, (label, _) in CATEGORIES.items():
        print(f" {key}. {label}")
    choice = input("Category for this review batch: ").strip()
    if choice not in CATEGORIES:
        print("Invalid category.")
        return
    category, guidance = CATEGORIES[choice]
    print(f"Preparing up to {len(urls)} separate draft(s).")
    print("You must enter a distinct factual description for each URL.")
    if input("Confirm these are genuine, individually reviewable concerns? (y/N): ").strip().lower() != "y":
        print("Import cancelled.")
        return

    cases = load_cases()
    existing = {str(x.get("url", "")).rstrip("/").lower() for x in cases}
    DRAFT_DIR.mkdir(exist_ok=True)
    created = 0
    skipped = 0
    for url in urls:
        if url.rstrip("/").lower() in existing:
            skipped += 1
            continue

        print(f"\nCASE {created + 1} — {url}")
        facts = input("Specific facts for THIS URL (required): ").strip()
        if not facts:
            print("Skipped: a case-specific factual description is required.")
            skipped += 1
            continue
        date_seen = input("Date observed (optional): ").strip()
        evidence = input("Evidence filename/reference (optional): ").strip()

        case_id = make_case_id() + "-" + str(created + 1).zfill(2)
        case = {
            "case_id": case_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "category": category,
            "url": url,
            "facts": facts,
            "date_seen": date_seen,
            "evidence_reference": evidence,
            "status": "Needs individual review — not submitted",
            "source": "bulk local import",
        }
        cases.append(case)
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", case_id)
        draft = (
            "NR FB REPORT — INDIVIDUAL REVIEW DRAFT ONLY\n"
            "=========================================\n"
            f"Case ID: {case_id}\nCategory: {category}\nContent URL: {url}\n"
            f"Date observed: {date_seen or 'Not provided'}\n\n"
            "FACTUAL DESCRIPTION FOR THIS CASE\n"
            f"{facts}\n\n"
            "EVIDENCE REFERENCE\n"
            f"{evidence or 'None provided'}\n\n"
            f"Category guidance: {guidance}\n\n"
            "STATUS: NOT SUBMITTED. Verify this case individually and use Facebook's "
            "official reporting process only if the facts support a genuine policy concern.\n"
        )
        (DRAFT_DIR / f"{safe_id}.txt").write_text(draft, encoding="utf-8")
        existing.add(url.rstrip("/").lower())
        created += 1

    save_cases(cases)
    print(f"Created {created} individual draft(s); skipped {skipped} case(s).")
    print("Each draft contains its own factual text. No report was sent to Facebook.")


def prepare_multiple_cases_for_one_id():
    """Prepare 1–20 separate drafts for distinct incidents involving one profile."""
    print("\nONE FACEBOOK ID — MULTIPLE DISTINCT INCIDENT DRAFTS")
    url = input("Facebook profile/content URL (https://...): ").strip()
    if not valid_facebook_url(url):
        print("Invalid URL. Use an HTTPS facebook.com or fb.com address.")
        return

    try:
        count = int(input("How many DISTINCT incidents to document? (1-20): ").strip())
    except ValueError:
        print("Enter a whole number from 1 to 20.")
        return
    if not 1 <= count <= 20:
        print("Choose a number from 1 to 20.")
        return

    print("\nREPORT CATEGORIES")
    for key, (label, _) in CATEGORIES.items():
        print(f" {key}. {label}")
    choice = input("Category: ").strip()
    if choice not in CATEGORIES:
        print("Invalid category.")
        return
    category, guidance = CATEGORIES[choice]

    print("\nEach entry must describe a DIFFERENT, genuine incident involving this same ID.")
    print("Do not split one incident into repeated entries or invent details.")
    if input("Confirm these are distinct incidents supported by facts? (y/N): ").strip().lower() != "y":
        print("Cancelled.")
        return

    cases = load_cases()
    seen_facts = {
        re.sub(r"\s+", " ", str(c.get("facts", "")).strip()).casefold()
        for c in cases
        if str(c.get("url", "")).rstrip("/").lower() == url.rstrip("/").lower()
    }
    DRAFT_DIR.mkdir(exist_ok=True)
    created = 0
    for index in range(1, count + 1):
        print(f"\nINCIDENT {index} OF {count}")
        facts = input("Describe this distinct incident (required): ").strip()
        normalized = re.sub(r"\s+", " ", facts).casefold()
        if not facts or normalized in seen_facts:
            print("Skipped: description is empty or duplicates an existing description.")
            continue
        date_seen = input("Date observed (optional): ").strip()
        evidence = input("Evidence filename/reference (optional): ").strip()

        case_id = make_case_id() + "-" + str(index).zfill(2)
        case = {
            "case_id": case_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "category": category,
            "url": url,
            "facts": facts,
            "date_seen": date_seen,
            "evidence_reference": evidence,
            "status": "Distinct incident draft — not submitted",
            "source": "same-ID incident documentation",
        }
        cases.append(case)
        seen_facts.add(normalized)
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", case_id)
        draft = (
            "NR FB REPORT — DISTINCT INCIDENT DRAFT ONLY\n"
            "==========================================\n"
            f"Case ID: {case_id}\nCategory: {category}\nProfile/content URL: {url}\n"
            f"Incident: {index} of {count}\n"
            f"Date observed: {date_seen or 'Not provided'}\n\n"
            "FACTUAL DESCRIPTION\n"
            f"{facts}\n\n"
            "EVIDENCE REFERENCE\n"
            f"{evidence or 'None provided'}\n\n"
            f"Category guidance: {guidance}\n\n"
            "STATUS: DRAFT ONLY — NOT SUBMITTED. This entry must represent a distinct "
            "incident and should be reviewed individually through Facebook's official process.\n"
        )
        (DRAFT_DIR / f"{safe_id}.txt").write_text(draft, encoding="utf-8")
        created += 1

    save_cases(cases)
    print(f"\nPrepared {created} distinct incident draft(s) for this one ID.")
    print("No reports were sent to Facebook.")


def export_cases():
    cases = load_cases()
    if not cases:
        print("No cases to export.")
        return
    output = ROOT / "report_cases_export.csv"
    fields = [
        "case_id",
        "created_at",
        "category",
        "url",
        "facts",
        "date_seen",
        "evidence_reference",
        "status",
        "source",
    ]
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cases)
    print("CSV export saved:", output)


def test_proxy_connection():
    """Verify if the configured HTTP(S) proxy responds cleanly."""
    config = load_proxy_config()
    if not config["enabled"] or not config["proxy_url"]:
        print("Proxy is currently disabled. Configure one first.")
        return
    print(f"Testing proxy endpoint: {config['proxy_url']} ...")
    opener = get_proxy_opener()
    req = urllib.request.Request(
        "https://example.com",
        headers={"User-Agent": "NR-FB-Reporter-Diagnostic/1.0"},
        method="HEAD",
    )
    try:
        with opener.open(req, timeout=8) as resp:
            print(f"Success: Proxy reachable (HTTP status {resp.status}).")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"Connection failed: {exc}")


def proxy_routing_menu():
    """Store and test a manual HTTP(S) proxy profile for authorized diagnostics.
    This draft-only application does not send Facebook requests or route reports.
    """
    config = load_proxy_config()
    print("\nNR PROXY ROUTING — MANUAL NETWORK CONFIGURATION")
    print("This setting does not automate Facebook reporting or bypass platform limits.")
    print("Supported here: HTTP / HTTPS proxy endpoint (no embedded credentials).")
    print("Current status:", "CONFIGURED" if config["enabled"] and config["proxy_url"] else "DISABLED")
    if config["proxy_url"]:
        parsed = urlparse(config["proxy_url"])
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        print("Proxy endpoint:", f"{parsed.scheme}://{parsed.hostname}:{port}")

    print("\n[1] Configure / replace proxy")
    print("[2] Disable proxy profile")
    print("[3] Test proxy connection")
    print("[0] Back")
    choice = input("Select: ").strip()

    if choice == "1":
        value = input("Proxy URL (example: http://127.0.0.1:8080): ").strip()
        try:
            parsed = urlparse(value)
            valid = (
                parsed.scheme in {"http", "https"}
                and bool(parsed.hostname)
                and parsed.port is not None
                and parsed.username is None
                and parsed.password is None
                and parsed.path in {"", "/"}
                and not parsed.query
                and not parsed.fragment
            )
        except ValueError:
            valid = False

        if not valid:
            print("Invalid endpoint. Use http://host:port or https://host:port; do not include credentials.")
            return

        config = {"enabled": True, "proxy_url": value}
        PROXY_CONFIG.write_text(json.dumps(config, indent=2), encoding="utf-8")
        print("Proxy profile saved locally.")

    elif choice == "2":
        PROXY_CONFIG.write_text(json.dumps({"enabled": False, "proxy_url": ""}, indent=2), encoding="utf-8")
        print("Proxy profile disabled.")

    elif choice == "3":
        test_proxy_connection()

    elif choice != "0":
        print("Invalid choice.")


def main():
    print("=" * 48)
    print("                 NR FB REPORTER")
    print("        Responsible report preparation tool")
    print("=" * 48)
    print("This tool prepares drafts and opens official pages in your normal browser.")
    print("Your browser may use its existing Facebook session; cookies are never accessed by this app.")
    print("You must review and submit each report yourself.")
    while True:
        print("\n[1] Prepare a report draft")
        print("[2] View saved case history")
        print("[3] Open official Facebook reporting pages")
        print("[4] Import TXT/CSV and create individual review drafts (max 20)")
        print("[5] Prepare 1–20 distinct incident drafts for ONE Facebook ID")
        print("[6] Export case history to CSV")
        print("[7] View four complaint lists")
        print("[8] NR Proxy Routing settings")
        print("[9] Open official reporting workflow for a saved case")
        print("[0] Exit")
        choice = input("\nSelect: ").strip()
        if choice == "1":
            prepare_report()
        elif choice == "2":
            show_history()
        elif choice == "3":
            open_reporting_page()
        elif choice == "4":
            bulk_import()
        elif choice == "5":
            prepare_multiple_cases_for_one_id()
        elif choice == "6":
            export_cases()
        elif choice == "7":
            show_four_lists()
        elif choice == "8":
            proxy_routing_menu()
        elif choice == "9":
            open_case_reporting_workflow()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Choose 1, 2, 3, 4, 5, 6, 7, 8, 9, or 0.")


if __name__ == "__main__":
    main()
