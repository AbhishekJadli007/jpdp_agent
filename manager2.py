# manager2.py
# Official dispatch pipeline — companion to manager.py.
# Calls notifier2.dispatch_notifications_v2 instead of notifier.dispatch_notifications.
#
# manager.py is NOT modified.
# Use handle_case_v2() wherever you want the official routing.
# Use handle_case()    (from manager.py) wherever you want victim-direct routing.
#
# You can call both in sequence if you want both behaviours at once — see bottom.

import logging
from agents import triage, extract_form, classify_case
from form_schema import FORM_FIELDS
from notifier2 import dispatch_notifications_v2

logger = logging.getLogger(__name__)


def handle_case_v2(narrative: str, notify: bool = True) -> dict:
    """
    Full pipeline using official dispatch:
      1. Triage  — is this a valid PDPA complaint?
      2. Extract — fill the form from the narrative.
      3. Classify — which PDPA sections may have been breached?
      4. Notify  — PDF → JPDP office (+ optional police),
                   WhatsApp receipt → victim.

    Returns the same result-dict shape as handle_case() so app.py
    can render it with a parallel UI function.
    """
    check = triage(narrative)
    if not check.get("is_data_complaint", False):
        return {
            "is_complaint":   False,
            "reason":         check.get("reason", ""),
            "explanation":    check.get("explanation", ""),
            "form":           None,
            "classification": None,
            "notifications":  None,
        }

    form           = extract_form(narrative)
    classification = classify_case(narrative)

    result = {
        "is_complaint":   True,
        "reason":         "",
        "explanation":    "",
        "form":           form,
        "classification": classification,
        "notifications":  None,
    }

    if notify:
        try:
            notif_results, pdf_bytes = dispatch_notifications_v2(
                form, classification,
            )
            result["notifications"] = notif_results
            result["pdf_bytes"]     = pdf_bytes
        except Exception as e:
            logger.error(f"Official dispatch error: {e}")
            result["notifications"] = {
                "pdf_generated":   False,
                "error":           str(e),
                "email_jpdp":      {"attempted": False, "success": False},
                "email_police":    {"attempted": False, "success": False},
                "whatsapp_victim": {"attempted": False, "success": False},
            }

    return result


def print_form(form: dict):
    print("------ FILLED DATA BREACH FORM ------")
    for field in FORM_FIELDS:
        value = form.get(field["key"], "Not provided")
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        print(field["label"] + ":")
        print("   " + str(value))
        print()


if __name__ == "__main__":
    example = (
        "My name is Lee Chong Wei. My IC number is 900101-14-5678, I live at "
        "12, Jalan SS2/24, 47300 Petaling Jaya, Selangor. My email is "
        "leecw90@gmail.com and my phone is 012-345 6789. I want to complain "
        "about an online retailer, XYZ Retail Sdn Bhd. Around 3 May 2026 I "
        "started getting marketing calls from companies I never dealt with. "
        "A friend showed me a contact list being sold on Telegram with my data."
    )
    result = handle_case_v2(example, notify=False)   # set notify=True once .env is ready
    if not result["is_complaint"]:
        print("Not a PDPA complaint:", result["reason"])
        print("Explanation:", result["explanation"])
    else:
        print_form(result["form"])
        print("------ SUGGESTED PDPA CLASSIFICATION ------")
        print(result["classification"])
        if result.get("notifications"):
            print("------ OFFICIAL NOTIFICATION STATUS ------")
            n = result["notifications"]
            print(f"PDF generated   : {n.get('pdf_generated')}")
            print(f"Reference ID    : {n.get('ref_id')}")
            print(f"JPDP email      : {n['email_jpdp'].get('success')} → {n['email_jpdp'].get('to')}")
            print(f"Police email    : {n['email_police'].get('success')} → {n['email_police'].get('to')}")
            print(f"Victim WhatsApp : {n['whatsapp_victim'].get('success')} → {n['whatsapp_victim'].get('to')}")