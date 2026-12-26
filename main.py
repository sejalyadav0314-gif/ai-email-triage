from dotenv import load_dotenv
import os
import json
import time
from datetime import datetime
import requests
from pathlib import Path

try:
    from plyer import notification
except ImportError:
    notification = None

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
CLASSIFY_PROMPT = """You classify emails into exactly one of these categories:

- Urgent: a deadline or time-sensitive request that needs action or a reply within 24 hours.
- Placement/Opportunity: a job, internship, or recruiting message.
- Reply Later: a real person needs an answer, but it isn't time-sensitive.
- Ignore: newsletters, promotions, spam, or automated notices that don't need any action.

Reply with only JSON, with no extra text and no markdown. Use exactly these fields:
- "category": one of the four category names above
- "reason": one short sentence explaining your choice
- "needs_reply": true or false

Email:
"""

DRAFT_PROMPT = """Write a short, polite reply to the email below.

Rules:
- Keep the reply under 80 words.
- Do not invent dates, names, times, or commitments that are not in the email.
- Where you need a detail you don't have, use a placeholder such as [your name] or [time].
- Reply with plain text only. No JSON, no markdown, no subject line.

Email:
"""

FALLBACK = {"category": "Unclassified", "reason": "could not parse reply", "needs_reply": False}
DRAFT_FAILED = "Draft could not be generated."
CATEGORY_ORDER = ["Urgent", "Placement/Opportunity", "Reply Later", "Ignore", "Unclassified"]


def read_emails():
    book = []
    for file in Path("emails").glob("*.txt"):
        with open(file, encoding="utf-8") as f:
            text = f.read()
            entry = {"filename": file.name, "content": text}
            book.append(entry)
    return book


def call_gemini(prompt):
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 2000},
    }

    for attempt in range(3):
        try:
            response = requests.post(URL, headers=headers, json=body, timeout=30)
        except requests.exceptions.RequestException as error:
            print("Attempt", attempt + 1, "network error:", error)
            time.sleep(10 * (attempt + 1))
            continue

        if response.status_code == 200:
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

        print("Attempt", attempt + 1, "failed with status", response.status_code)
        time.sleep(10 * (attempt + 1))

    print("All attempts failed.")
    return None


def parse_classification(raw_text):
    if raw_text is None:
        return FALLBACK

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        start = raw_text.find("{")
        end = raw_text.rfind("}")
        if start == -1 or end == -1:
            print("No JSON found in reply:", raw_text)
            return FALLBACK
        try:
            result = json.loads(raw_text[start:end + 1])
        except json.JSONDecodeError:
            print("Could not parse reply:", raw_text)
            return FALLBACK

    if not all(key_name in result for key_name in ("category", "reason", "needs_reply")):
        print("Missing fields in reply:", result)
        return FALLBACK

    return result


def classify_email(email_text):
    raw = call_gemini(CLASSIFY_PROMPT + email_text)
    return parse_classification(raw)


def draft_reply(email_text):
    draft = call_gemini(DRAFT_PROMPT + email_text)
    if draft is None:
        return DRAFT_FAILED
    return draft.strip()


def group_by_category(emails):
    groups = {}
    for email in emails:
        result = classify_email(email["content"])
        entry = {
            "filename": email["filename"],
            "reason": result["reason"],
            "needs_reply": result["needs_reply"],
            "draft": None,
        }

        if result["needs_reply"]:
            time.sleep(15)
            entry["draft"] = draft_reply(email["content"])

        groups.setdefault(result["category"], []).append(entry)
        time.sleep(15)
    return groups


def print_alerts(groups):
    urgent = groups.get("Urgent", [])
    if not urgent:
        return

    print()
    print("!!! URGENT:", len(urgent), "email(s) need your attention")
    for item in urgent:
        print("  *", item["filename"], "-", item["reason"])


def show_popup(groups):
    urgent = groups.get("Urgent", [])
    if not urgent or notification is None:
        return

    try:
        notification.notify(
            title="Urgent email(s)",
            message=f"{len(urgent)} urgent email(s). Check output\\report.md.",
            timeout=10,
        )
    except Exception as error:
        print("Could not show pop-up:", error)


def write_report(groups):
    Path("output").mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = ["# Email Triage Report", "", f"Generated: {timestamp}", ""]

    urgent_count = len(groups.get("Urgent", []))
    if urgent_count:
        lines.append(f"> **ALERT:** {urgent_count} urgent email(s). See the Urgent section below.")
        lines.append("")

    category_list = CATEGORY_ORDER + [c for c in groups if c not in CATEGORY_ORDER]
    for category in category_list:
        items = groups.get(category, [])
        if not items:
            continue

        lines.append(f"## {category}")
        lines.append("")
        for item in items:
            lines.append(f"- **{item['filename']}**")
            lines.append(f"  - Reason: {item['reason']}")
            lines.append(f"  - Needs reply: {item['needs_reply']}")
            if item["draft"]:
                lines.append("  - Draft:")
                for draft_line in item["draft"].splitlines():
                    lines.append(f"    > {draft_line}")
            lines.append("")

    report_path = Path("output") / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def print_summary(emails, groups):
    total = len(emails)
    unclassified = len(groups.get("Unclassified", []))
    needed = 0
    drafted = 0
    failed_drafts = 0

    for items in groups.values():
        for item in items:
            if item["needs_reply"]:
                needed += 1
                if item["draft"] == DRAFT_FAILED:
                    failed_drafts += 1
                elif item["draft"]:
                    drafted += 1

    print()
    print("Summary")
    print("  Emails read:        ", total)
    print("  Classified:         ", total - unclassified)
    print("  Replies needed:     ", needed)
    print("  Drafts written:     ", drafted)
    print("  Failed (classify):  ", unclassified)
    print("  Failed (drafts):    ", failed_drafts)


def main():
    emails = read_emails()
    if not emails:
        print("No .txt emails found in the emails/ folder.")
        return

    groups = group_by_category(emails)
    print_alerts(groups)
    show_popup(groups)
    report_path = write_report(groups)
    print_summary(emails, groups)
    print()
    print("Report saved to:", report_path)


if __name__ == "__main__":
    main()