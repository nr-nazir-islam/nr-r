import csv
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

try:
    import requests
except ImportError:
    requests = None

ROOT = Path(__file__).resolve().parent
CASES_FILE = ROOT / "cases.json"
PROXY_CONFIG = ROOT / "proxy_config.json"


# -------------------- DATA & STORAGE --------------------

def load_cases():
    if not CASES_FILE.exists():
        return []
    try:
        data = json.loads(CASES_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_cases(cases):
    CASES_FILE.write_text(json.dumps(cases, indent=2, ensure_ascii=False), encoding="utf-8")


# -------------------- PROXY ROUTING --------------------

def load_proxy_config():
    if not PROXY_CONFIG.exists():
        return {"enabled": False, "proxy_url": ""}
    try:
        value = json.loads(PROXY_CONFIG.read_text(encoding="utf-8"))
        if isinstance(value, dict):
            return {
                "enabled": bool(value.get("enabled")),
                "proxy_url": str(value.get("proxy_url", "")),
            }
    except (OSError, json.JSONDecodeError):
        print("Warning: proxy configuration could not be read.")
    return {"enabled": False, "proxy_url": ""}


def get_active_proxies():
    """Returns a requests-compatible proxy dictionary if enabled."""
    config = load_proxy_config()
    if config["enabled"] and config["proxy_url"]:
        return {
            "http": config["proxy_url"],
            "https": config["proxy_url"],
        }
    return None


def test_proxy_connection():
    """Tests if the configured proxy works and shows the routed public IP."""
    if requests is None:
        print("\n[!] 'requests' library is missing. Install it using: pip install requests")
        return

    proxies = get_active_proxies()
    if not proxies:
        print("\n[!] Proxy is currently DISABLED. Please configure and enable a proxy first.")
        return

    print("\nTesting proxy connection... Please wait.")
    try:
        response = requests.get("https://ipify.org", proxies=proxies, timeout=10)
        response.raise_for_status()
        ip_data = response.json()
        print(f"[SUCCESS] Proxy is working! Routed Public IP: {ip_data.get('ip')}")
    except Exception as e:
        print(f"[FAILED] Could not connect through proxy: {e}")


def proxy_routing_menu():
    """Store and test a manual HTTP(S) proxy profile."""
    while True:
        config = load_proxy_config()
        print("\n" + "-" * 48)
        print("NR PROXY ROUTING — NETWORK CONFIGURATION")
        print("-" * 48)
        print("Supported here: HTTP / HTTPS proxy endpoint (no embedded credentials).")
        status = "CONFIGURED & ENABLED" if config["enabled"] and config["proxy_url"] else "DISABLED"
        print("Current status:", status)
        if config["proxy_url"]:
            parsed = urlparse(config["proxy_url"])
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            print("Proxy endpoint:", f"{parsed.scheme}://{parsed.hostname}:{port}")

        print("\n[1] Configure / replace proxy")
        print("[2] Disable proxy profile")
        print("[3] Test proxy connection (Check IP)")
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
                print("Invalid endpoint. Use http://host:port or https://host:port without credentials.")
                continue

            config = {"enabled": True, "proxy_url": value}
            PROXY_CONFIG.write_text(json.dumps(config, indent=2), encoding="utf-8")
            print("Proxy profile saved and enabled.")

        elif choice == "2":
            PROXY_CONFIG.write_text(json.dumps({"enabled": False, "proxy_url": ""}, indent=2), encoding="utf-8")
            print("Proxy profile disabled.")

        elif choice == "3":
            test_proxy_connection()

        elif choice == "0":
            break
        else:
            print("Invalid choice.")


# -------------------- COMPLAINT LISTS & DRAFTS --------------------

COMPLAINT_LISTS = {
    "1. Fake / Impersonation": [
        "Pretending to be me or someone I know",
        "Fake account using stolen photos",
        "Fake celebrity or public figure profile",
    ],
    "2. Harassment / Bullying": [
        "Targeted harassment or threats",
        "Hate speech or abusive language",
        "Sharing private information without consent",
    ],
    "3. Scam / Fraud": [
        "Financial scam or phishing link",
        "Fake giveaway or investment fraud",
        "Compromised / hacked account activity",
    ],
    "4. Intellectual Property / Spam": [
        "Unauthorized use of copyrighted content",
        "Repeated spam or misleading links",
        "Fake engagement or bot activity",
    ],
}


def show_four_lists():
    print("\n" + "=" * 48)
    print("             FOUR COMPLAINT LISTS")
    print("=" * 48)
    for category, items in COMPLAINT_LISTS.items():
        print(f"\n{category}")
        for idx, item in enumerate(items, 1):
            print(f"  {idx}. {item}")


def create_single_draft(category_name):
    target_id = input("Enter Target Facebook ID / URL: ").strip()
    if not target_id:
        print("Target ID cannot be empty.")
        return
    reason = input("Enter specific incident details: ").strip()
    cases = load_cases()
    case = {
        "case_id": len(cases) + 1,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "target_id": target_id,
        "category": category_name,
        "details": reason or "Standard policy violation draft",
    }
    cases.append(case)
    save_cases(cases)
    print(f"Draft #{case['case_id']} saved locally.")


def prepare_bulk_drafts():
    target_id = input("Enter ONE Target Facebook ID / URL: ").strip()
    if not target_id:
        print("Target ID cannot be empty.")
        return
    try:
        count = int(input("How many distinct drafts to prepare (1–20)? ").strip())
        if not (1 <= count <= 20):
            raise ValueError
    except ValueError:
        print("Please enter a valid number between 1 and 20.")
        return

    cases = load_cases()
    categories = list(COMPLAINT_LISTS.keys())
    for i in range(1, count + 1):
        cat = categories[(i - 1) % len(categories)]
        sub_reasons = COMPLAINT_LISTS[cat]
        reason = sub_reasons[(i - 1) % len(sub_reasons)]
        cases.append({
            "case_id": len(cases) + 1,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "target_id": target_id,
            "category": cat,
            "details": f"[Draft {i}/{count}] {reason}",
        })
    save_cases(cases)
    print(f"{count} distinct incident drafts prepared and saved for '{target_id}'.")


def export_cases():
    cases = load_cases()
    if not cases:
        print("No cases found to export.")
        return
    output = ROOT / f"cases_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["case_id", "timestamp", "target_id", "category", "details"])
        writer.writeheader()
        writer.writerows(cases)
    print("CSV export saved:", output)


# -------------------- MAIN MENU --------------------

def main():
    while True:
        print("\n" + "=" * 48)
        print("                 NR FB REPORTER")
        print("=" * 48)
        print("[1] Draft: Fake / Impersonation report")
        print("[2] Draft: Harassment / Bullying report")
        print("[3] Draft: Scam / Fraud report")
        print("[4] Draft: Intellectual Property / Spam report")
        print("[5] Prepare 1–20 distinct incident drafts for ONE Facebook ID")
        print("[6] Export case history to CSV")
        print("[7] View four complaint lists")
        print("[8] NR Proxy Routing settings")
        print("[0] Exit")
        choice = input("\nSelect: ").strip()

        if choice == "1":
            create_single_draft("1. Fake / Impersonation")
        elif choice == "2":
            create_single_draft("2. Harassment / Bullying")
        elif choice == "3":
            create_single_draft("3. Scam / Fraud")
        elif choice == "4":
            create_single_draft("4. Intellectual Property / Spam")
        elif choice == "5":
            prepare_bulk_drafts()
        elif choice == "6":
            export_cases()
        elif choice == "7":
            show_four_lists()
        elif choice == "8":
            proxy_routing_menu()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Choose 1, 2, 3, 4, 5, 6, 7, 8, or 0.")


if __name__ == "__main__":
    main()
