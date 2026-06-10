# form_schema.py
# Describes the data breach notification form: every field to fill, plus a
# short hint for the AI about what goes in it and what to do if it's unknown.

FORM_FIELDS = [
    # Data controller details
    {"key": "organization", "label": "Organization (company being reported)",
     "guidance": "The company the complaint is about. If unknown, 'Not provided'."},
    {"key": "controller_address", "label": "Address of the organization",
     "guidance": "Usually 'Obtain from controller' if the reporter does not know it."},
    {"key": "contact_person", "label": "Contact person at the organization",
     "guidance": "Name/position/phone/email at the company. Usually 'Obtain from controller'."},
    {"key": "reporting_party", "label": "Person making this report",
     "guidance": "Full name of the reporter, plus IC, address, email, phone if given."},
    {"key": "report_date", "label": "Date of this report",
     "guidance": "The date the person gives, or 'Not provided'."},

    # Section A: basic information
    {"key": "notification_type", "label": "New notification or update",
     "guidance": "Usually 'New notification'."},
    {"key": "within_72_hours", "label": "Submitted within 72 hours of becoming aware",
     "guidance": "This is from the company's view. For a customer report, 'Obtain from controller'."},

    # Section B: details of the breach
    {"key": "when_aware", "label": "When the organization became aware of the breach",
     "guidance": "The company's date. If only the customer's date is known, note it and 'Obtain from controller'."},
    {"key": "how_detected", "label": "How the breach was detected",
     "guidance": "How it was noticed, based on what the person said."},
    {"key": "how_compromised", "label": "How the data was compromised (can be more than one)",
     "guidance": "From: disclosed to unauthorized parties, lost, temporarily unavailable, released/stolen, accessed without authorization, other. Mark guesses '(suspected)'."},
    {"key": "root_cause", "label": "Root cause (choose one)",
     "guidance": "ONE of: cyber incident, human error, system error, theft/misuse by malicious actors, other. Mark '(suspected)' if not confirmed."},
    {"key": "root_cause_identified", "label": "How the root cause was identified",
     "guidance": "Usually 'Obtain from controller' for a customer report."},
    {"key": "affected_systems", "label": "Systems or applications affected",
     "guidance": "E.g. the company's customer database. Mark '(suspected)' if guessed."},
    {"key": "data_location", "label": "Where the affected data is stored",
     "guidance": "Malaysia or another country."},
    {"key": "incident_status", "label": "Status of the incident",
     "guidance": "'In progress' or 'Corrected/mitigated'."},
    {"key": "other_parties_affected", "label": "Other parties affected",
     "guidance": "E.g. other customers. 'To be confirmed' if unsure."},

    # Section C: compromised data
    {"key": "data_types_affected", "label": "Types of personal data affected",
     "guidance": "List the kinds of data, e.g. name, IC number, phone, email."},
    {"key": "number_of_data_subjects", "label": "Number of data subjects affected",
     "guidance": "A number if known, else 'At least 1 (the reporter); to be confirmed'."},
    {"key": "only_malaysian", "label": "Affects only Malaysian citizens",
     "guidance": "Yes/No, or 'To be confirmed'."},

    # Section D: containment and recovery
    {"key": "harm_risks", "label": "Likely harm or risk (can be more than one)",
     "guidance": "From: physical harm, financial loss, identity theft/fraud, unlawful use, sensitive data involved, financial info involved, no harm, other."},
    {"key": "containment_actions", "label": "Containment actions taken",
     "guidance": "Usually 'Obtain from controller' for a customer report."},
    {"key": "data_subject_actions", "label": "Actions taken for affected data subjects",
     "guidance": "Usually 'Obtain from controller' for a customer report."},

    # Section E: communication and notice
    {"key": "contacted_threat_actor", "label": "Contacted the threat actor directly",
     "guidance": "Yes/No/Not applicable."},
    {"key": "authorities_notified", "label": "Authorities notified",
     "guidance": "Note this report itself notifies the PDP Commissioner."},
    {"key": "data_subjects_notified", "label": "Did the company notify affected data subjects",
     "guidance": "Based on what the person said the company did."},
    {"key": "notification_method", "label": "How affected data subjects were notified",
     "guidance": "Direct/individual or public announcement, or 'Not applicable'."},

    # Section F: other
    {"key": "additional_info", "label": "Any additional information",
     "guidance": "Anything else relevant the person mentioned."},
]


def empty_form():
    # Make a fresh form where every field is 'Not provided'.
    form = {}
    for field in FORM_FIELDS:
        form[field["key"]] = "Not provided"
    return form