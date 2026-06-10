def triage(narrative):
    # Placeholder logic for triaging a complaint
    # This function should analyze the narrative and determine if it qualifies as a data privacy complaint.
    
    # Example logic (to be replaced with actual implementation):
    if "complain" in narrative and ("data" in narrative or "privacy" in narrative):
        return {
            "is_data_complaint": True,
            "reason": "",
            "explanation": "The narrative indicates a complaint related to data privacy."
        }
    else:
        return {
            "is_data_complaint": False,
            "reason": "The narrative does not indicate a data privacy complaint.",
            "explanation": "No relevant keywords found."
        }