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
    "army", "tentera", "atm", "armed forces",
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
    "kementerian", "ministry of", "jabatan", "majlis", "badan berkanun",
    "perbadanan", "suruhanjaya", "lembaga",
    "petronas",   # national oil company — statutory body
    "pos malaysia",  # partially govt
    "dbkl", "mpaj", "mpsj", "mbpj",  # local councils
]

DOMESTIC_KEYWORDS = [
    "my neighbour", "my neighbor", "my friend shared",
    "family member", "my relative", "whatsapp group",
    "family group chat", "classmate", "my colleague shared",
    "personal photo of me", "photo of me without",
]

# Complaints that are clearly NOT data protection issues —
# workplace grievances, harassment, employment disputes, etc.
# These should be rejected at the earliest possible stage.
NON_PDPA_KEYWORDS = [
    # Workplace harassment / misconduct
    "shouting at me", "shouting at staff", "screaming at me",
    "yelling at me", "humiliated me", "humiliated in front",
    "embarrassed me", "embarrassed in front", "verbal abuse",
    "bullying at work", "bully at work", "workplace bully",
    "hostile work environment", "toxic workplace",
    # Employment disputes
    "wrongful dismissal", "wrongful termination", "unfair dismissal",
    "forced to resign", "constructive dismissal",
    "salary not paid", "unpaid salary", "salary dispute",
    "bonus not paid", "overtime not paid",
    "annual leave not approved", "mc rejected",
    # Interpersonal / non-data grievances
    "spreading rumours", "spreading rumors", "gossiping about me",
    "talking bad about me", "badmouthing me",
    "insult me", "insulting me", "called me names",
    # Physical harassment (not data-related)
    "touched me", "physical assault", "push me", "hit me",
]


def triage(narrative):
    """
    3-layer triage:
      Layer 1 — hardcoded govt keyword check (fastest, no LLM)
      Layer 2 — hardcoded domestic/personal use check
      Layer 3 — LLM check for ambiguous cases
    """
    text = narrative.lower()

    # ── Layer 1: Government / statutory body ─────────────────────────────────
    for kw in EXEMPT_GOVT_KEYWORDS:
        if kw in text:
            return {
                "is_data_complaint": False,
                "reason": (
                    f"Keyword '{kw}' matches a government agency or statutory body. "
                    f"Under PDPA 2010 Section 3(1), the Act does not apply to the "
                    f"Federal or State Government or any of their statutory authorities."
                ),
                "explanation": (
                    "We understand your concern, but this complaint may **not be "
                    "covered by the PDPA**. Government agencies and statutory bodies "
                    "(like LHDN, JPJ, PDRM, EPF, etc.) are **exempt from the PDPA** "
                    "when processing data as part of their official duties.\n\n"
                    "**However, you still have options:**\n"
                    "- If a **private company** received or misused your government "
                    "data — that company **can** still be reported under the PDPA. "
                    "Please refile your complaint naming the private company.\n"
                    "- For misconduct by a government officer: complain to **MACC** "
                    "or the relevant **Ministry**.\n"
                    "- If fraud was involved: report to **PDRM (999)** or "
                    "**CCID Scam Response Centre: 03-2610 1559**.\n"
                    "- For financial data misuse: "
                    "**Bank Negara BNMLINK: 1-300-88-5465**."
                ),
            }

    # ── Layer 2: Personal / domestic use ─────────────────────────────────────
    for kw in DOMESTIC_KEYWORDS:
        if kw in text:
            return {
                "is_data_complaint": False,
                "reason": (
                    "This appears to involve personal or domestic sharing of data. "
                    "PDPA Section 45 exempts personal, family, or household affairs "
                    "from the Act — it only covers commercial data processing."
                ),
                "explanation": (
                    "We understand this feels like a privacy violation, but the PDPA "
                    "only covers **commercial data processing by organisations** — "
                    "not individuals sharing data in a personal or social context.\n\n"
                    "**You still have options:**\n"
                    "- If you are being harassed or stalked: report to **PDRM (999)**.\n"
                    "- For cyberbullying or offensive content: report to "
                    "**MCMC at aduan.mcmc.gov.my** or call **1-800-188-030**.\n"
                    "- For defamation: consult a civil lawyer."
                ),
            }

    # ── Layer 2.5: Workplace harassment / non-data grievances ────────────────
    for kw in NON_PDPA_KEYWORDS:
        if kw in text:
            return {
                "is_data_complaint": False,
                "reason": (
                    f"Keyword '{kw}' indicates a workplace harassment or employment "
                    f"dispute — not a personal data breach. PDPA 2010 only covers "
                    f"the collection, processing, and misuse of personal data by "
                    f"commercial organisations; it does not govern employer conduct "
                    f"or interpersonal workplace behaviour."
                ),
                "explanation": (
                    "We're sorry to hear about what you're going through, but this "
                    "type of complaint is **not covered by the PDPA**. The PDPA only "
                    "deals with how organisations collect, use, and protect your "
                    "**personal data** — it does not cover workplace harassment, "
                    "verbal abuse, or employment disputes.\n\n"
                    "**However, you have other options:**\n"
                    "- **Workplace harassment / verbal abuse:** Lodge a complaint "
                    "with the **Department of Labour (Jabatan Tenaga Kerja)** under "
                    "the Employment Act or the **Industrial Relations Department "
                    "(Jabatan Perhubungan Perusahaan — JKKP)**.\n"
                    "- **If your boss disclosed your warning letter to colleagues "
                    "without authorisation:** This *may* have a data angle — a "
                    "private company sharing your HR records without consent could "
                    "fall under PDPA. If that is your main concern, please refile "
                    "describing specifically how your personal data was shared.\n"
                    "- **For serious harassment or threats:** Report to "
                    "**PDRM (999)**.\n"
                    "- **For employment disputes:** Contact the **Industrial Court** "
                    "or consult a labour lawyer."
                ),
            }

    # ── Layer 3: LLM for ambiguous cases ─────────────────────────────────────
    context = retrieve_context(
        "PDPA exemptions scope government personal data commercial", how_many=6
    )
    prompt = (
        "You are a triage officer for Malaysia's JPDP data protection office.\n\n"
        "The PDPA 2010 ONLY covers commercial data controllers in the PRIVATE "
        "SECTOR. It does NOT cover:\n"
        "  - Government bodies and statutory authorities\n"
        "  - Personal or domestic use of data\n"
        "  - Credit reference agencies acting under their own regulations\n\n"
        "PDPA LAW CONTEXT:\n" + context + "\n\n"
        "Read the complaint. Return ONLY valid JSON with exactly these keys:\n"
        '  "is_data_complaint": true or false\n'
        '  "reason": one technical sentence for internal records\n'
        '  "explanation": 2-3 sentences in plain English TO THE VICTIM — '
        "what this means for them, their rights, and what they can do next\n\n"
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
        "name", "ic number", "phone", "email", "address", "account",
        "password", "data", "personal", "purchase", "medical",
    ])
    has_incident = any(w in text for w in [
        "breach", "leak", "hack", "stolen", "sold", "shared",
        "disclosed", "unauthorized", "without permission",
        "misuse", "exposed", "telegram", "dark web", "calls", "sms",
    ])
    return has_name and has_contact and has_company and has_data and has_incident


def ask_next_question(conversation):
    # ── Pre-triage: run fast keyword triage on the FIRST user message only.
    # If the very first thing the user says is clearly not a PDPA complaint
    # (workplace harassment, employment dispute, etc.) we reject immediately
    # before asking a single follow-up question.
    user_messages = [m for m in conversation if m["role"] == "user"]
    if len(user_messages) == 1:
        first_message = user_messages[0]["content"]
        pre_check = triage(first_message)
        if not pre_check.get("is_data_complaint", True):
            # Return a sentinel that carries the rejection payload so
            # app.py can render the friendly explanation instead of the form.
            return "NOT_PDPA::" + pre_check.get("explanation", pre_check.get("reason", ""))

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
        "  - If ANY of the 5 items is missing, ask ONE short question for it.\n"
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