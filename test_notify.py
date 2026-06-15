# test_notify.py
# Quick diagnostic: tests ONLY the dispatch (PDF + email to JPDP + WhatsApp
# to victim). Skips the LLM/RAG pipeline entirely so you can isolate where
# a "stuck" happens. Run:  python test_notify.py

import json
from dotenv import load_dotenv
load_dotenv()

from notifier2 import dispatch_notifications_v2

# A pre-filled form — no Groq / no knowledge base needed.
form = {
    "organization":          "XYZ Retail Sdn Bhd",
    "reporting_party":        "Lee Chong Wei, IC 900101-14-5678, leecw90@gmail.com, +91 9028317110",
    "data_types_affected":    "name, IC number, phone number, email address, home address",
    "number_of_data_subjects":"At least 1 (the reporter); to be confirmed",
    "incident_status":        "In progress",
    "harm_risks":             "identity theft/fraud",
}

classification = (
    "Section 9 (Security Principle) — data appears to have leaked from the "
    "controller's database.\nSection 7 (Notice & Choice) — possible misuse "
    "beyond the original purpose.\n(Test classification — not a real decision.)"
)

print(">>> Building PDF + dispatching notifications...")
print(">>> Watch this terminal: if it pauses here for ~20s then prints an")
print(">>> SMTP error, the hang was the email step. If it prints a Groq")
print(">>> message, that's rate-limiting (but this script makes no Groq calls).\n")

results, pdf_bytes = dispatch_notifications_v2(form, classification)

print("\n===== RESULTS =====")
print(json.dumps(results, indent=2, default=str))
print(f"\nPDF size: {len(pdf_bytes)} bytes")