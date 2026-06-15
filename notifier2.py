# notifier2.py
# Official Dispatch Agent — called after a valid case is processed.
#
# Flow (completely separate from notifier.py — do NOT modify notifier.py):
#   1. Build a formatted PDF of the filled form + PDPA classification.
#   2. Email the PDF to the official JPDP office AND optionally the police.
#      (NOT to the victim — victim gets WhatsApp only)
#   3. Send a WhatsApp confirmation receipt to the VICTIM's phone, telling
#      them their report has been filed, with a compact summary of their
#      own details so they can verify.
#
# Required environment variables (.env) — add these alongside existing ones:
#
#   ── Official recipients (where the report goes) ──────────────────────────
#   JPDP_OFFICIAL_EMAIL        e.g. dbnpdp@pdp.gov.my
#   POLICE_OFFICIAL_EMAIL      e.g. ccid@rmp.gov.my   (optional — omit to skip)
#
#   ── SMTP (same as notifier.py — reuses SMTP_HOST/PORT/USER/PASSWORD) ─────
#   SMTP_HOST                  e.g. smtp.gmail.com
#   SMTP_PORT                  e.g. 465
#   SMTP_USER                  sender Gmail address
#   SMTP_PASSWORD              Gmail App Password
#
#   ── Twilio WhatsApp (same as notifier.py) ────────────────────────────────
#   TWILIO_ACCOUNT_SID
#   TWILIO_AUTH_TOKEN
#   TWILIO_WHATSAPP_FROM       e.g. whatsapp:+14155238886
#
# NOTE: The victim's phone is extracted automatically from the form
#       (same logic as notifier.py).  No extra env variable needed.

import os
import io
import re
import smtplib
import ssl
import logging
from email.message import EmailMessage
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER

from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger(__name__)

# ── Section / label maps (identical to notifier.py — kept local so this
#    file is fully self-contained and notifier.py is never touched) ──────────
SECTIONS = {
    "Data Controller Details": [
        "organization", "controller_address", "contact_person",
        "reporting_party", "report_date",
    ],
    "Section A — Basic Information": [
        "notification_type", "within_72_hours",
    ],
    "Section B — Details of the Personal Data Breach": [
        "when_aware", "how_detected", "how_compromised", "root_cause",
        "root_cause_identified", "affected_systems", "data_location",
        "incident_status", "other_parties_affected",
    ],
    "Section C — Details of Compromised Data": [
        "data_types_affected", "number_of_data_subjects", "only_malaysian",
    ],
    "Section D — Containment and Recovery Actions": [
        "harm_risks", "containment_actions", "data_subject_actions",
    ],
    "Section E — Communication and Notice": [
        "contacted_threat_actor", "authorities_notified",
        "data_subjects_notified", "notification_method",
    ],
    "Section F — Other": ["additional_info"],
}

FIELD_LABELS = {
    "organization":            "Organization (company being reported)",
    "controller_address":      "Address of the organization",
    "contact_person":          "Contact person at the organization",
    "reporting_party":         "Person making this report",
    "report_date":             "Date of this report",
    "notification_type":       "New notification or update",
    "within_72_hours":         "Submitted within 72 hours of becoming aware",
    "when_aware":              "When the organization became aware of the breach",
    "how_detected":            "How the breach was detected",
    "how_compromised":         "How the data was compromised",
    "root_cause":              "Root cause",
    "root_cause_identified":   "How the root cause was identified",
    "affected_systems":        "Systems or applications affected",
    "data_location":           "Where the affected data is stored",
    "incident_status":         "Status of the incident",
    "other_parties_affected":  "Other parties affected",
    "data_types_affected":     "Types of personal data affected",
    "number_of_data_subjects": "Number of data subjects affected",
    "only_malaysian":          "Affects only Malaysian citizens",
    "harm_risks":              "Likely harm or risk",
    "containment_actions":     "Containment actions taken",
    "data_subject_actions":    "Actions taken for affected data subjects",
    "contacted_threat_actor":  "Contacted the threat actor directly",
    "authorities_notified":    "Authorities notified",
    "data_subjects_notified":  "Did the company notify affected data subjects",
    "notification_method":     "How affected data subjects were notified",
    "additional_info":         "Any additional information",
}


# ── PDF generation ───────────────────────────────────────────────────────────

def build_pdf(form: dict, classification: str) -> bytes:
    """
    Generate the official JPDP Data Breach Notification PDF.
    Identical layout to notifier.py — this copy is kept here so this
    agent is self-contained and changes to one never break the other.
    Returns raw PDF bytes (no file written to disk).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="JPDP Data Breach Notification — Official Copy",
        author="JPDP Data Breach Assistant",
    )

    styles   = getSampleStyleSheet()
    JPDP_BLUE  = colors.HexColor("#003087")
    JPDP_LIGHT = colors.HexColor("#e8f0fe")
    GREY_TEXT  = colors.HexColor("#333333")

    title_style = ParagraphStyle(
        "JpdpTitle2",
        parent=styles["Title"],
        fontSize=16,
        textColor=JPDP_BLUE,
        spaceAfter=4,
        alignment=TA_CENTER,
    )
    subtitle_style = ParagraphStyle(
        "JpdpSubtitle2",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.grey,
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    official_banner_style = ParagraphStyle(
        "OfficialBanner",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#7b0000"),
        alignment=TA_CENTER,
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "JpdpSection2",
        parent=styles["Heading2"],
        fontSize=10,
        textColor=colors.white,
        backColor=JPDP_BLUE,
        spaceBefore=10,
        spaceAfter=2,
        leftIndent=4,
    )
    label_style = ParagraphStyle(
        "JpdpLabel2",
        parent=styles["Normal"],
        fontSize=9,
        textColor=GREY_TEXT,
        leading=13,
    )
    value_style = ParagraphStyle(
        "JpdpValue2",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.black,
        leading=13,
    )
    classify_body_style = ParagraphStyle(
        "ClassifyBody2",
        parent=styles["Normal"],
        fontSize=9,
        textColor=GREY_TEXT,
        leading=14,
        spaceAfter=6,
    )

    story = []

    # ── Header ──
    story.append(Paragraph("🛡️ JPDP Data Breach Notification", title_style))
    story.append(Paragraph(
        f"Generated by JPDP Data Breach Assistant  •  "
        f"{datetime.now().strftime('%d %B %Y, %H:%M')}",
        subtitle_style,
    ))
    story.append(Paragraph(
        "⚠️  OFFICIAL COPY — Submitted to Jabatan Perlindungan Data Peribadi",
        official_banner_style,
    ))
    story.append(HRFlowable(
        width="100%", thickness=1.5, color=JPDP_BLUE, spaceAfter=10,
    ))

    # ── Form sections ──
    for section_title, keys in SECTIONS.items():
        story.append(Paragraph(f"  {section_title}", section_style))

        table_data = []
        for key in keys:
            raw = form.get(key, "Not provided")
            if isinstance(raw, dict):
                display = "\n".join(f"{k}: {v}" for k, v in raw.items())
            elif isinstance(raw, list):
                display = ", ".join(str(v) for v in raw)
            else:
                display = str(raw) if raw else "Not provided"

            table_data.append([
                Paragraph(FIELD_LABELS.get(key, key), label_style),
                Paragraph(display, value_style),
            ])

        t = Table(table_data, colWidths=[70 * mm, 100 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), colors.white),
            ("ROWBACKGROUNDS",(0, 0), (-1, -1), [colors.white, JPDP_LIGHT]),
            ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("INNERGRID",     (0, 0), (-1, -1), 0.3, colors.HexColor("#dddddd")),
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",   (0, 0), (-1, -1), 6),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ]))
        story.append(t)
        story.append(Spacer(1, 4))

    # ── PDPA Classification ──
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1, color=JPDP_BLUE, spaceAfter=6))
    story.append(Paragraph("  ⚖️ Suggested PDPA Classification", section_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "Preliminary suggestion for officer review — not a final legal decision.",
        ParagraphStyle(
            "Disclaimer2", parent=styles["Italic"],
            fontSize=8, textColor=colors.HexColor("#666666"),
            spaceAfter=8, leftIndent=4,
        ),
    ))

    clean = (classification or "Not available")
    clean = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", clean)
    clean = re.sub(r"\*(.*?)\*",     r"<i>\1</i>",  clean)
    for line in clean.split("\n"):
        line = line.strip()
        if not line:
            story.append(Spacer(1, 4))
        else:
            story.append(Paragraph(line, classify_body_style))

    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph(
        "📌 This document was auto-generated by the JPDP Data Breach Assistant "
        "and submitted to JPDP for official review. "
        "Contact: dbnpdp@pdp.gov.my  |  03-8911 5000",
        ParagraphStyle(
            "Footer2", parent=styles["Normal"],
            fontSize=7.5, textColor=colors.grey,
            alignment=TA_CENTER, spaceBefore=6,
        ),
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


# ── Contact extraction (victim's phone from the form) ────────────────────────

def _match_phone(text: str) -> str | None:
    """
    Run the phone-number patterns on a single string and return the first
    match normalised to E.164.  IC/MyKad numbers are stripped first so they
    can't be mistaken for a phone number.
    """
    text = re.sub(r"\b\d{6}-\d{2}-\d{4}\b", "", text)    # strip IC numbers
    cleaned = re.sub(r"[\s\-\(\).]", "", text)

    # 1. Malaysian with CC: +601X or 601X
    m = re.search(r"\+?60(1[0-9]{8,9})", cleaned)
    if m:
        return f"+60{m.group(1)}"

    # 2. Malaysian bare: 01X
    m = re.search(r"(?<!\d)0(1[0-9]{8,9})(?!\d)", cleaned)
    if m:
        return f"+60{m.group(1)}"

    # 3. Indian with CC: +91XXXXXXXXXX
    m = re.search(r"\+?91([6-9]\d{9})", cleaned)
    if m:
        return f"+91{m.group(1)}"

    # 4. Indian bare 10-digit (6-9 start)
    m = re.search(r"(?<!\d)([6-9]\d{9})(?!\d)", cleaned)
    if m:
        return f"+91{m.group(1)}"

    # 5. Generic E.164 fallback
    m = re.search(r"\+(\d{1,3})(\d{7,12})", cleaned)
    if m:
        return f"+{m.group(1)}{m.group(2)}"

    return None


def _extract_victim_phone(form: dict) -> str | None:
    """
    Pull the victim/reporter's phone number from the form and normalise to
    E.164.  Handles Malaysian, Indian, and generic E.164 numbers.

    The number comes from what the victim actually wrote:
      1. First look in 'reporting_party' (where the contact line normally is).
      2. If not there, scan every other field as a safety net, in case the
         LLM placed the phone somewhere else while filling the form.
    """
    phone = _match_phone(str(form.get("reporting_party", "")))
    if phone:
        return phone

    all_text = " ".join(str(v) for v in form.values())
    return _match_phone(all_text)


def _extract_victim_email(form: dict) -> str | None:
    """Pull email from the form (used only for the receipt reference line)."""
    pattern = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    m = re.search(pattern, str(form.get("reporting_party", "")))
    if m:
        return m.group(0)
    m = re.search(pattern, " ".join(str(v) for v in form.values()))
    return m.group(0) if m else None


# ── SMTP helper (shared by both official email sends) ────────────────────────

def _smtp_send(msg: EmailMessage) -> dict:
    """
    Send an EmailMessage using SMTP credentials from .env.
    Returns {"success": True} or {"success": False, "error": "..."}.
    """
    smtp_host     = os.getenv("SMTP_HOST",     "smtp.gmail.com")
    smtp_port     = int(os.getenv("SMTP_PORT", "465"))
    smtp_user     = os.getenv("SMTP_USER",     "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")

    if not smtp_user or not smtp_password:
        return {"success": False, "error": "SMTP credentials not configured."}

    msg["From"] = f"JPDP Data Breach Assistant <{smtp_user}>"

    # Try the configured port first. If it's a connection/timeout problem
    # (network blocking that port), automatically try the other common
    # Gmail port — 465 (SSL) <-> 587 (STARTTLS).
    ports_to_try = [smtp_port]
    if smtp_port == 587:
        ports_to_try.append(465)
    elif smtp_port == 465:
        ports_to_try.append(587)

    last_error = None
    for port in ports_to_try:
        try:
            context = ssl.create_default_context()
            if port == 465:
                with smtplib.SMTP_SSL(smtp_host, port, context=context, timeout=20) as srv:
                    srv.login(smtp_user, smtp_password)
                    srv.send_message(msg)
            else:
                with smtplib.SMTP(smtp_host, port, timeout=20) as srv:
                    srv.ehlo()
                    srv.starttls(context=context)
                    srv.ehlo()
                    srv.login(smtp_user, smtp_password)
                    srv.send_message(msg)
            return {"success": True, "port_used": port}
        except smtplib.SMTPAuthenticationError as e:
            # Wrong credentials — trying another port won't help. Stop now.
            return {
                "success": False,
                "error": f"Authentication failed — use a Gmail App Password, "
                         f"not your normal password ({e})",
            }
        except Exception as e:
            last_error = e
            continue

    return {
        "success": False,
        "error": f"Could not connect on port(s) {ports_to_try}. Your network "
                 f"may be blocking outbound email — try a phone hotspot. "
                 f"Last error: {last_error}",
    }


# ── Email to JPDP official office ────────────────────────────────────────────

def send_email_to_jpdp(
    pdf_bytes: bytes,
    form: dict,
    classification: str,
    ref_id: str,
) -> dict:
    """
    Email the full PDF report + PDPA classification to the JPDP official
    address configured in JPDP_OFFICIAL_EMAIL.
    """
    jpdp_email = os.getenv("JPDP_OFFICIAL_EMAIL", "").strip()
    if not jpdp_email:
        return {
            "success": False,
            "error":   "JPDP_OFFICIAL_EMAIL not set in .env",
        }

    org      = form.get("organization",   "Unknown organization")
    reporter = form.get("reporting_party","Unknown reporter")

    msg = EmailMessage()
    msg["Subject"] = f"[{ref_id}] New Data Breach Notification — {org}"
    msg["To"]      = jpdp_email

    msg.set_content(
        f"Dear JPDP Officer,\n\n"
        f"A new personal data breach complaint has been submitted via the "
        f"JPDP Data Breach Assistant and requires your review.\n\n"
        f"Reference ID  : {ref_id}\n"
        f"Organisation  : {org}\n"
        f"Reported by   : {reporter}\n"
        f"Submitted at  : {datetime.now().strftime('%d %B %Y, %H:%M')}\n\n"
        f"The complete Data Breach Notification Form and suggested PDPA "
        f"classification are attached as a PDF.\n\n"
        f"━━━ PDPA Classification Summary ━━━\n"
        f"{(classification or 'Not available')[:800]}"
        f"{'...' if len(classification or '') > 800 else ''}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Please log this complaint in the JPDP case management system and "
        f"follow up with the reporter if additional information is required.\n\n"
        f"Regards,\n"
        f"JPDP Data Breach Assistant (Automated)\n"
        f"Jabatan Perlindungan Data Peribadi Malaysia\n"
        f"📧 dbnpdp@pdp.gov.my  |  📞 03-8911 5000"
    )

    filename = f"JPDP_Official_{ref_id}.pdf"
    msg.add_attachment(
        pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename=filename,
    )

    result = _smtp_send(msg)
    result["to"]     = jpdp_email
    result["ref_id"] = ref_id
    logger.info(
        f"JPDP official email {'sent' if result['success'] else 'FAILED'} "
        f"→ {jpdp_email} (ref: {ref_id})"
    )
    return result


# ── Email to Police (optional) ───────────────────────────────────────────────

def send_email_to_police(
    pdf_bytes: bytes,
    form: dict,
    classification: str,
    ref_id: str,
) -> dict:
    """
    Optionally email the PDF to the police (CCID / PDRM).
    Only sent if POLICE_OFFICIAL_EMAIL is set in .env.
    Reuses the same ref_id as the JPDP email for cross-referencing.
    """
    police_email = os.getenv("POLICE_OFFICIAL_EMAIL", "").strip()
    if not police_email:
        return {
            "success":   False,
            "attempted": False,
            "reason":    "POLICE_OFFICIAL_EMAIL not set — skipped.",
        }

    org      = form.get("organization",    "Unknown organization")
    reporter = form.get("reporting_party", "Unknown reporter")
    harm     = form.get("harm_risks",      "Not specified")
    data_t   = form.get("data_types_affected", "Not specified")

    msg = EmailMessage()
    msg["Subject"] = (
        f"[{ref_id}] Data Breach Alert for Police Action — {org}"
    )
    msg["To"] = police_email

    msg.set_content(
        f"Dear Officer,\n\n"
        f"This is an automated notification from the JPDP Data Breach "
        f"Assistant regarding a data breach that may involve criminal activity "
        f"and warrant police investigation.\n\n"
        f"Reference ID     : {ref_id}\n"
        f"Organisation     : {org}\n"
        f"Reported by      : {reporter}\n"
        f"Data compromised : {data_t}\n"
        f"Harm / risk      : {harm}\n"
        f"Submitted at     : {datetime.now().strftime('%d %B %Y, %H:%M')}\n\n"
        f"The complete Data Breach Notification Form and PDPA classification "
        f"are attached. This report has also been filed with JPDP "
        f"(dbnpdp@pdp.gov.my) under the same reference ID.\n\n"
        f"Please coordinate with the JPDP officer handling this case if a "
        f"joint investigation is required.\n\n"
        f"Regards,\n"
        f"JPDP Data Breach Assistant (Automated)\n"
        f"Jabatan Perlindungan Data Peribadi Malaysia\n"
        f"📧 dbnpdp@pdp.gov.my  |  📞 03-8911 5000"
    )

    filename = f"JPDP_Police_{ref_id}.pdf"
    msg.add_attachment(
        pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename=filename,
    )

    result = _smtp_send(msg)
    result["to"]       = police_email
    result["ref_id"]   = ref_id
    result["attempted"] = True
    logger.info(
        f"Police email {'sent' if result['success'] else 'FAILED'} "
        f"→ {police_email} (ref: {ref_id})"
    )
    return result


# ── WhatsApp confirmation receipt to VICTIM ──────────────────────────────────

def send_whatsapp_receipt_to_victim(
    victim_phone: str,
    form: dict,
    ref_id: str,
) -> dict:
    """
    Send a WhatsApp confirmation receipt to the VICTIM's phone.
    Contains ONLY:
      - Confirmation the report was filed with JPDP (+ police if configured)
      - The victim's own complaint details for them to verify
      - The Reference ID for follow-up with JPDP
      - JPDP contact details
    No PDF, no PDPA classification, no internal notes.
    """
    try:
        from twilio.rest import Client as TwilioClient
    except ImportError:
        return {
            "success": False,
            "error":   "twilio package not installed. Run: pip install twilio",
        }

    account_sid   = os.getenv("TWILIO_ACCOUNT_SID",    "")
    auth_token    = os.getenv("TWILIO_AUTH_TOKEN",      "")
    from_whatsapp = os.getenv("TWILIO_WHATSAPP_FROM",   "whatsapp:+14155238886")

    if not account_sid or not auth_token:
        return {"success": False, "error": "Twilio credentials not configured."}

    # Pull victim details from the form for the receipt
    org      = form.get("organization",        "Unknown organization")
    reporter = form.get("reporting_party",     "Unknown")
    data_t   = form.get("data_types_affected", "Not specified")
    incident = form.get("incident_status",     "Unknown")
    harm     = form.get("harm_risks",          "Unknown")
    email    = _extract_victim_email(form) or "Not provided"
    jpdp_email = os.getenv("JPDP_OFFICIAL_EMAIL", "dbnpdp@pdp.gov.my").strip()

    police_email = os.getenv("POLICE_OFFICIAL_EMAIL", "").strip()
    police_line  = (
        f"🚔 A copy has also been forwarded to the police.\n"
        if police_email else ""
    )

    body = (
        "✅ *Your Data Breach Report Has Been Filed*\n\n"
        f"📋 *Reference ID:* `{ref_id}`\n"
        f"🕐 *Filed at:* {datetime.now().strftime('%d %b %Y, %H:%M')}\n\n"
        "─────────────────────\n"
        "📝 *Your Complaint Details (please verify)*\n\n"
        f"*Name / Contact:* {reporter}\n"
        f"*Email on record:* {email}\n"
        f"*Organisation reported:* {org}\n"
        f"*Data types compromised:* {data_t}\n"
        f"*Incident status:* {incident}\n"
        f"*Likely harm / risk:* {harm}\n\n"
        "─────────────────────\n"
        f"📧 Your full PDF report has been emailed to the JPDP official office ({jpdp_email}).\n"
        f"{police_line}"
        "A JPDP officer will review your complaint and may contact you for further information.\n\n"
        "📞 *JPDP Helpline:* 03-8911 5000\n"
        "📧 *JPDP Email:* dbnpdp@pdp.gov.my\n\n"
        "─────────────────────\n"
        "⚠️ _This is an automated receipt. Please save your Reference ID "
        f"(`{ref_id}`) for any follow-up with JPDP._"
    )

    try:
        client  = TwilioClient(account_sid, auth_token)
        message = client.messages.create(
            body=body,
            from_=from_whatsapp,
            to=f"whatsapp:{victim_phone}",
        )
        logger.info(
            f"Victim WhatsApp receipt sent → {victim_phone} "
            f"(SID: {message.sid}, ref: {ref_id})"
        )
        return {
            "success": True,
            "to":      victim_phone,
            "sid":     message.sid,
            "ref_id":  ref_id,
        }
    except Exception as e:
        logger.error(f"Victim WhatsApp failed: {e}")
        return {"success": False, "error": str(e)}


# ── Main dispatch function (called by manager.py or app.py) ─────────────────

def dispatch_notifications_v2(form: dict, classification: str) -> tuple[dict, bytes]:
    """
    Official dispatch pipeline:
      1. Build PDF.
      2. Email PDF → JPDP official office.
      3. Email PDF → Police (only if POLICE_OFFICIAL_EMAIL is set).
      4. WhatsApp confirmation receipt → Victim's phone.

    Returns (results_dict, pdf_bytes).

    results_dict keys:
      pdf_generated      : bool
      ref_id             : str  — shared reference ID across all notifications
      email_jpdp         : dict — {attempted, success, to, error}
      email_police       : dict — {attempted, success, to, error}
      whatsapp_victim    : dict — {attempted, success, to, sid, error}
    """
    results: dict = {
        "pdf_generated":   False,
        "ref_id":          None,
        "email_jpdp":      {"attempted": False, "success": False, "to": None, "error": None},
        "email_police":    {"attempted": False, "success": False, "to": None, "error": None},
        "whatsapp_victim": {"attempted": False, "success": False, "to": None, "error": None},
    }

    # ── 1. Build PDF ──────────────────────────────────────────────────────────
    try:
        pdf_bytes = build_pdf(form, classification)
        results["pdf_generated"] = True
    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        results["pdf_error"] = str(e)
        return results, b""   # nothing else to do without the PDF

    # Single reference ID shared across all three notifications.
    ref_id = datetime.now().strftime("JPDP-%Y%m%d-%H%M%S")
    results["ref_id"] = ref_id

    # ── 2. Email → JPDP ───────────────────────────────────────────────────────
    results["email_jpdp"]["attempted"] = True
    jpdp_result = send_email_to_jpdp(pdf_bytes, form, classification, ref_id)
    results["email_jpdp"].update(jpdp_result)

    # ── 3. Email → Police (optional) ─────────────────────────────────────────
    police_result = send_email_to_police(pdf_bytes, form, classification, ref_id)
    results["email_police"].update(police_result)

    # ── 4. WhatsApp → Victim ─────────────────────────────────────────────────
    victim_phone = _extract_victim_phone(form)
    if not victim_phone:
        # Fallback to env var (useful for testing with a fixed number)
        fallback = os.getenv("TWILIO_WHATSAPP_TO", "")
        victim_phone = fallback.replace("whatsapp:", "").strip() or None

    if victim_phone:
        results["whatsapp_victim"]["attempted"] = True
        wa_result = send_whatsapp_receipt_to_victim(
            victim_phone, form, ref_id,
        )
        results["whatsapp_victim"].update(wa_result)
        results["whatsapp_victim"]["to"] = victim_phone
    else:
        logger.warning("No victim phone found — WhatsApp receipt not sent.")

    return results, pdf_bytes