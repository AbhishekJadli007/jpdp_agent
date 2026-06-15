# agents.py
from gemini_client import generate_text, generate_json, read_file
from rag import retrieve_context
from form_schema import FORM_FIELDS, empty_form

# ── Exempt entity keyword lists ──────────────────────────────────────────────
EXEMPT_GOVT_KEYWORDS = [
    "lhdn", "inland revenue", "lembaga hasil dalam negeri",
    "jpj", "road transport department", "jabatan pengangkutan jalan",
    "immigration", "jabatan imigresen",
    "police", "polis", "pdrm", "royal malaysia police",
    "army", "tentera", "armed forces",
    "court", "mahkamah", "kehakiman",
    "national registration", "jabatan pendaftaran negara", "jpn",
    "kwsp", "epf", "employees provident fund",
    "socso", "perkeso",
    "klinik kesihatan", "hospital kerajaan", "ministry of health",
    "jabatan kesihatan", "kkm", "kementerian kesihatan",
    "mysejahtera",
    "spr", "suruhanjaya pilihan raya", "election commission",
    "macc", "sprm", "anti-corruption",
    "securities commission", "suruhanjaya sekuriti",
    "jabatan perdana menteri", "prime minister department",
    "kementerian", "ministry of", "majlis", "badan berkanun",
    "perbadanan", "suruhanjaya",
    "petronas", "pos malaysia",
    "dbkl", "mpaj", "mpsj", "mbpj",
]

DOMESTIC_KEYWORDS = [
    "my neighbour", "my neighbor", "my friend shared",
    "family member", "my relative",
    "family group chat", "classmate",
    "personal photo of me", "photo of me without",
]

# Only reject immediately on these — very specific, unambiguous non-PDPA
NON_PDPA_KEYWORDS = [
    "shouting at me", "screaming at me", "yelling at me",
    "humiliated me in front", "verbal abuse at work",
    "workplace bully", "hostile work environment",
    "wrongful dismissal", "wrongful termination", "unfair dismissal",
    "forced to resign", "constructive dismissal",
    "salary not paid", "unpaid salary",
    "my cat", "my dog", "my pet went missing",
    "physical assault", "hit me", "pushed me",
]


def triage(narrative):
    """
    3-layer triage — called only after enough info is collected.
    """
    text = narrative.lower()

    for kw in EXEMPT_GOVT_KEYWORDS:
        if kw in text:
            return {
                "is_data_complaint": False,
                "reason": (
                    f"Matches government/statutory body keyword '{kw}'. "
                    f"Under PDPA 2010 Section 3(1), the Act does not apply to "
                    f"Federal/State Government or statutory authorities."
                ),
                "explanation": (
                    "We understand your concern, but this complaint may **not be "
                    "covered by the PDPA**. Government agencies and statutory bodies "
                    "(like LHDN, JPJ, PDRM, EPF, etc.) are **exempt from the PDPA** "
                    "when processing data as part of their official duties.\n\n"
                    "**However, you still have options:**\n"
                    "- If a **private company** received or misused your government "
                    "data — that company **can** still be reported under the PDPA.\n"
                    "- For govt officer misconduct: complain to **MACC** or the Ministry.\n"
                    "- If fraud involved: **PDRM (999)** or **CCID: 03-2610 1559**.\n"
                    "- Financial data misuse: **Bank Negara BNMLINK: 1-300-88-5465**."
                ),
            }

    for kw in DOMESTIC_KEYWORDS:
        if kw in text:
            return {
                "is_data_complaint": False,
                "reason": (
                    "Involves personal/domestic data sharing. "
                    "PDPA Section 45 exempts personal, family, or household affairs."
                ),
                "explanation": (
                    "We understand this feels like a privacy violation, but the PDPA "
                    "only covers **commercial data processing by organisations** — "
                    "not individuals sharing data in a personal context.\n\n"
                    "**You still have options:**\n"
                    "- Harassment/stalking: **PDRM (999)**.\n"
                    "- Cyberbullying: **MCMC aduan.mcmc.gov.my** or **1-800-188-030**.\n"
                    "- Defamation: consult a civil lawyer."
                ),
            }

    for kw in NON_PDPA_KEYWORDS:
        if kw in text:
            return {
                "is_data_complaint": False,
                "reason": (
                    f"Keyword '{kw}' indicates a non-data grievance. "
                    f"PDPA only covers collection/processing/misuse of personal data."
                ),
                "explanation": (
                    "We're sorry to hear about what you're going through, but this "
                    "complaint is **not covered by the PDPA**. The PDPA only deals "
                    "with how organisations collect, use, and protect your "
                    "**personal data** — not workplace conduct or personal disputes.\n\n"
                    "**You still have options:**\n"
                    "- Workplace harassment: **Jabatan Tenaga Kerja** or "
                    "**Industrial Court**.\n"
                    "- Serious threats or assault: **PDRM (999)**.\n"
                    "- Employment disputes: consult a **labour lawyer**."
                ),
            }

    # LLM layer — only for ambiguous cases
    context = retrieve_context(
        "PDPA exemptions scope government personal data commercial", how_many=6
    )
    prompt = (
        "You are a triage officer for Malaysia's JPDP data protection office.\n\n"
        "The PDPA 2010 ONLY covers commercial data controllers in the PRIVATE "
        "SECTOR. It does NOT cover government bodies, personal/domestic use, "
        "workplace harassment, or employment disputes.\n\n"
        "IMPORTANT: If the complaint describes a genuine personal data breach "
        "(leaked, stolen, sold, shared without consent) by a private company — "
        "it IS a valid PDPA complaint even if some details are missing.\n\n"
        "PDPA LAW CONTEXT:\n" + context + "\n\n"
        "Return ONLY valid JSON with exactly these keys:\n"
        '  "is_data_complaint": true or false\n'
        '  "reason": one technical sentence for internal records\n'
        '  "explanation": 2-3 plain English sentences TO THE VICTIM\n\n'
        "COMPLAINT:\n" + narrative
    )
    return generate_json(prompt)


def extract_form(narrative):
    field_lines = ""
    for field in FORM_FIELDS:
        field_lines += f'- "{field["key"]}": {field["label"]}  (Hint: {field["guidance"]})\n'
    prompt = (
        "You fill a data breach notification form for Malaysia's data "
        "protection office, using ONLY what the person says. Never invent "
        "details. If something is not in the message, use 'Not provided' "
        "(or 'Obtain from controller' when the hint says so).\n\n"
        "Return a JSON object with EXACTLY these keys, each with a short value:\n"
        + field_lines + "\nMESSAGE:\n" + narrative
    )
    filled = generate_json(prompt)
    form = empty_form()
    for key in form:
        if key in filled:
            form[key] = filled[key]
    return form


def extract_text_from_file(file_bytes, mime_type):
    if mime_type.startswith("image/"):
        instruction = (
            "This is an uploaded image related to a data breach complaint. "
            "Extract and transcribe ALL visible text exactly as it appears, "
            "including personal data, company names, dates, and incident details."
        )
    elif mime_type == "application/pdf":
        instruction = (
            "This is a PDF related to a data breach complaint. Extract and "
            "summarise ALL relevant information: personal data mentioned, "
            "company names, dates, what happened, any evidence of the breach."
        )
    else:
        instruction = "Extract all relevant text related to a personal data breach."
    return read_file(file_bytes, mime_type, instruction)


def _count_assistant_questions(conversation):
    return sum(1 for i, m in enumerate(conversation)
               if m["role"] == "assistant" and i > 0)


def _required_fields_present(conversation):
    text = " ".join(m["content"].lower() for m in conversation)
    has_name     = any(w in text for w in ["my name is", "i am ", "name:"])
    has_contact  = any(w in text for w in [
        "ic ", "ic:", "mykad", "email", "@", "phone",
        "011", "012", "013", "014", "015", "016", "017", "018", "019",
    ])
    has_company  = any(w in text for w in [
        "sdn bhd", "berhad", "bhd", "company", "bank", "shop",
        "retailer", "platform", "app", "website", "store",
    ])
    has_data     = any(w in text for w in [
        "ic number", "phone number", "email address", "home address",
        "account number", "password", "personal data", "purchase history",
        "medical record",
    ])
    has_incident = any(w in text for w in [
        "breach", "leak", "hack", "stolen", "sold", "shared",
        "disclosed", "unauthorized", "without permission",
        "misuse", "exposed", "telegram", "dark web",
    ])
    return has_name and has_contact and has_company and has_data and has_incident


def _is_clearly_non_pdpa(text):
    """
    Fast keyword check — returns True ONLY if text contains very specific
    non-PDPA signals AND no data breach signals at all.
    Never fires on vague messages like 'I want to file a complaint'.
    """
    non_pdpa_hits = [kw for kw in NON_PDPA_KEYWORDS if kw in text]
    if not non_pdpa_hits:
        return False
    # Double-check: if there's any data breach language too, let it through
    data_signals = [
        "data", "personal information", "leaked", "hacked", "stolen",
        "sold my", "shared my", "without consent", "without permission",
        "ic number", "account", "password", "email address",
    ]
    has_data_angle = any(s in text for s in data_signals)
    return not has_data_angle


def ask_next_question(conversation):
    """
    Flow:
    1. If first message clearly non-PDPA (specific keywords) → reject immediately
    2. Otherwise always ask clarifying questions first
    3. Only after READY_TO_FILE → handle_case runs triage properly
    """
    user_messages = [m for m in conversation if m["role"] == "user"]
    combined_user_text = " ".join(m["content"].lower() for m in user_messages)

    # Only reject immediately on very specific non-PDPA signals
    # Never reject on vague messages like "I want to file a complaint"
    if _is_clearly_non_pdpa(combined_user_text):
        # Build a friendly rejection without calling LLM
        matched = [kw for kw in NON_PDPA_KEYWORDS if kw in combined_user_text][0]
        explanation = (
            "We're sorry to hear about what you're going through, but this "
            "complaint is **not covered by the PDPA**. The PDPA only deals "
            "with how organisations collect, use, and protect your "
            "**personal data** — not workplace conduct or personal disputes.\n\n"
            "**You still have options:**\n"
            "- Workplace harassment: **Jabatan Tenaga Kerja** or **Industrial Court**.\n"
            "- Serious threats or assault: **PDRM (999)**.\n"
            "- Employment disputes: consult a **labour lawyer**."
        )
        return "NOT_PDPA::" + explanation

    # Normal flow: collect details then file
    questions_asked = _count_assistant_questions(conversation)
    if questions_asked >= 3 or _required_fields_present(conversation):
        return "READY_TO_FILE"

    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in conversation)
    prompt = (
        "You are an intake assistant for Malaysia's JPDP data protection office.\n\n"
        "REQUIRED INFO (only these 5 things matter):\n"
        "  1. Reporter full name\n"
        "  2. Reporter contact — IC number OR email OR phone (any one)\n"
        "  3. Company being complained about\n"
        "  4. What personal data was involved\n"
        "  5. What happened (the breach/incident)\n\n"
        "YOUR ONLY JOB:\n"
        "  - If ANY of the 5 items is missing, ask ONE short friendly question.\n"
        "  - If ALL 5 are present, output exactly: READY_TO_FILE\n\n"
        "ABSOLUTE PROHIBITIONS:\n"
        "  - NEVER ask 'is there anything else?'\n"
        "  - NEVER ask 'would you like to add anything?'\n"
        "  - NEVER ask for amounts, dates, or extra details.\n"
        "  - Output must be ONE short question OR: READY_TO_FILE\n\n"
        "CONVERSATION:\n" + transcript + "\nOutput:"
    )
    reply = generate_text(prompt).strip()

    soft_confirms = [
        "anything else", "anything more", "would you like to add",
        "shall we proceed", "may we proceed", "ready to proceed",
        "is there anything", "proceed with filing", "confirm", "go ahead",
    ]
    if any(p in reply.lower() for p in soft_confirms):
        return "READY_TO_FILE"
    return reply


def classify_case(narrative):
    query = generate_text(
        "Read this data-protection complaint and write ONE short line of "
        "search keywords for the legal issues it raises. Output keywords only.\n\n"
        + narrative
    )
    context = retrieve_context(query, how_many=15)
    prompt = (
        "You are a legal assistant for Malaysia's PDPA 2010 (amended 2024). "
        "Using ONLY the law text in CONTEXT below, explain which sections this "
        "complaint may breach. For each: section number, one line why it applies, "
        "source. If context doesn't cover something, say so. End with a reminder "
        "this is a suggestion for officer review, not a final decision.\n\n"
        "CONTEXT:\n" + context +
        "\nCOMPLAINT:\n" + narrative +
        "\n\nCLASSIFICATION:"
    )
    return generate_text(prompt)