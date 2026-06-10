# filepath: jpdp_agent/jpdp_agent/manager.py
from agents import triage, extract_form, classify_case
from form_schema import FORM_FIELDS


def handle_case(narrative):
    check = triage(narrative)
    if not check.get("is_data_complaint", False):
        return {
            "is_complaint":  False,
            "reason":        check.get("reason", ""),
            "explanation":   check.get("explanation", ""),
            "form":          None,
            "classification": None,
        }
    form           = extract_form(narrative)
    classification = classify_case(narrative)
    return {
        "is_complaint":   True,
        "reason":         "",
        "explanation":    "",
        "form":           form,
        "classification": classification,
    }


def print_form(form):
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
    result = handle_case(example)
    if not result["is_complaint"]:
        print("Not a PDPA complaint:", result["reason"])
        print("Explanation:", result["explanation"])
    else:
        print_form(result["form"])
        print("------ SUGGESTED PDPA CLASSIFICATION ------")
        print(result["classification"])