def extract_form(narrative):
    # This function will extract relevant information from the complaint narrative
    # and populate a form based on the predefined schema.
    
    form_data = {}
    
    # Example extraction logic (to be implemented based on actual requirements)
    # This is a placeholder for the actual extraction logic.
    # You would typically use regex or NLP techniques to extract the required fields.
    
    # Extract name
    name_match = re.search(r"My name is (.+?)\.", narrative)
    if name_match:
        form_data['name'] = name_match.group(1).strip()
    
    # Extract IC number
    ic_match = re.search(r"My IC number is (.+?),", narrative)
    if ic_match:
        form_data['ic_number'] = ic_match.group(1).strip()
    
    # Extract address
    address_match = re.search(r"I live at (.+?)\. My email is", narrative)
    if address_match:
        form_data['address'] = address_match.group(1).strip()
    
    # Extract email
    email_match = re.search(r"My email is (.+?) and my phone is", narrative)
    if email_match:
        form_data['email'] = email_match.group(1).strip()
    
    # Extract phone number
    phone_match = re.search(r"My phone is (.+?)\. I want to complain", narrative)
    if phone_match:
        form_data['phone'] = phone_match.group(1).strip()
    
    # Extract complaint details
    complaint_match = re.search(r"I want to complain about (.+?)\. Around", narrative)
    if complaint_match:
        form_data['complaint'] = complaint_match.group(1).strip()
    
    # Extract date of complaint
    date_match = re.search(r"Around (.+?) I started getting", narrative)
    if date_match:
        form_data['complaint_date'] = date_match.group(1).strip()
    
    # Extract additional information
    additional_info_match = re.search(r"A friend showed me (.+)", narrative)
    if additional_info_match:
        form_data['additional_info'] = additional_info_match.group(1).strip()
    
    return form_data