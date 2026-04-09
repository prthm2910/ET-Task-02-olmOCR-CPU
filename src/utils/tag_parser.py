import json

def extract_json(text):
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end >= start:
        return text[start:end+1]
    return text

def parse_ocr_tags(raw_text, mode):
    """
    Unified AST Parser for olmOCR structured outputs.
    Parses the validated JSON Schema response and standardizes it into a sequence of Python block definitions
    expected by the renderer and exporter.
    """
    clean_text = extract_json(raw_text)
    try:
        data = json.loads(clean_text)
        blocks = []
        
        # Helper to get values with fallbacks in case the LLM hallucinates description keys
        def get_val(keys, default=""):
            for k in keys:
                if k in data and data[k] is not None:
                    return data[k]
            return default
        
        if mode == "Photo_Form":
            title = get_val(["photo_title", "Title", "Give this photo a TITLE", "Title of Photo"])
            if title:
                blocks.append({"type": "TITLE", "value": "PHOTO FORM"})
            
            blocks.append({"type": "SECTION_START", "label": "FORM INFORMATION"})
            blocks.append({"type": "FIELD", "label": "PHOTO ID #", "value": get_val(["photo_id", "Photo ID", "PHOTO ID #", "Photo ID #"])})
            blocks.append({"type": "FIELD", "label": "CONTRIBUTOR NAME", "value": get_val(["contributor_name", "Contributor Name", "CONTRIBUTOR NAME"])})
            blocks.append({"type": "BOX_TITLE", "label": "Give this photo a TITLE:", "value": title})
            
            blocks.append({"type": "SECTION_START", "label": "WHERE was this photo taken?"})
            # Sometime LLMs aggregate the where fields
            where_agg = get_val(["Where was this photo taken?", "where_was_this_photo_taken"])
            blocks.append({"type": "FIELD", "label": "Neighborhood", "value": get_val(["where_neighborhood", "Neighborhood"]) or (where_agg if where_agg else "")})
            blocks.append({"type": "FIELD", "label": "Town/City", "value": get_val(["where_town_city", "Town/City"])})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "State", "value": get_val(["where_state", "State"])},
                {"label": "Country", "value": get_val(["where_country", "Country"])}
            ]})
            dk_where = get_val(["where_dont_know", "I don't know where this was taken", "I don't know"], False)
            blocks.append({"type": "CHECK", "is_checked": bool(dk_where), "status": "[X]" if dk_where else "☐", "label": "I don't know"})
            
            blocks.append({"type": "SECTION_START", "label": "WHEN was this photo taken?"})
            when_agg = get_val(["When was this photo taken?", "when_was_this_photo_taken"])
            blocks.append({"type": "FIELD", "label": "Year", "value": get_val(["when_year", "Year"]) or (when_agg if when_agg else "")})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "Month", "value": get_val(["when_month", "Month"])},
                {"label": "Day", "value": get_val(["when_day", "Day"])}
            ]})
            dk_when = get_val(["when_dont_know", "I don't know when this was taken", "I don't know"], False)
            blocks.append({"type": "CHECK", "is_checked": bool(dk_when), "status": "[X]" if dk_when else "☐", "label": "I don't know"})
            
            blocks.append({"type": "SECTION_START", "label": "Name the PEOPLE in this photo:"})
            people_agg = get_val(["Name the PEOPLE in this photo", "Name the PEOPLE in this photo:", "people"])
            blocks.append({"type": "FIELD", "label": "1", "value": get_val(["people_1", "1", "Person 1 name"]) or (people_agg if people_agg else "")})
            blocks.append({"type": "FIELD", "label": "2", "value": get_val(["people_2", "2", "Person 2 name"])})
            blocks.append({"type": "FIELD", "label": "3", "value": get_val(["people_3", "3", "Person 3 name"])})
            blocks.append({"type": "FIELD", "label": "4", "value": get_val(["people_4", "4", "Person 4 name"])})
            dk_people = get_val(["people_dont_know", "I don't know the people", "I don't know"], False)
            blocks.append({"type": "CHECK", "is_checked": bool(dk_people), "status": "[X]" if dk_people else "☐", "label": "I don't know"})
            
            blocks.append({"type": "BOX_DESCRIBE", "label": "Please DESCRIBE this photo...", "value": get_val(["describe_photo", "Please DESCRIBE this photo And let us know why it is important to you", "Please DESCRIBE this photo and let us know why it is important to you"])})
            blocks.append({"type": "BOX_LEARN", "label": "Is there anything about this photo...", "value": get_val(["learn_more", "Is there anything else to learn from this photo?"])})
            
            rev_1 = get_val(["reviewer_1_initials", "Reviewer #1 Initials"])
            rev_2 = get_val(["reviewer_2_initials", "Reviewer #2 Initials"])
            event = get_val(["event_number", "Event #"])
            footer = f"Reviewer #1 Initials: {rev_1} | Reviewer #2 Initials: {rev_2} | Event #: {event}"
            blocks.append({"type": "FOOTER", "value": footer})
            
            return blocks
            
        elif mode == "Health_Form":
            blocks.append({"type": "TITLE", "value": "HEALTH INTAKE FORM"})
            
            blocks.append({"type": "SECTION_START", "label": "PATIENT INFORMATION"})
            blocks.append({"type": "FIELD", "label": "Date", "value": get_val(["date", "Date"])})
            blocks.append({"type": "FIELD", "label": "Name", "value": get_val(["patient_name", "Name", "Patient Name"])})
            blocks.append({"type": "FIELD", "label": "DOB", "value": get_val(["dob", "DOB", "Date of Birth (DOB)"])})
            blocks.append({"type": "FIELD", "label": "Address", "value": get_val(["address", "Address"])})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "City", "value": get_val(["city", "City"])},
                {"label": "State", "value": get_val(["state", "State"])}
            ]})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "Zip", "value": get_val(["zip_code", "Zip Code"])},
                {"label": "Gender", "value": get_val(["gender", "Gender"])}
            ]})
            blocks.append({"type": "FIELD", "label": "Email", "value": get_val(["email", "Email Address"])})
            blocks.append({"type": "FIELD", "label": "Phone #", "value": get_val(["phone", "Phone #"])})
            blocks.append({"type": "FIELD", "label": "Marital Status", "value": get_val(["marital_status", "Marital Status"])})
            blocks.append({"type": "FIELD", "label": "Occupation", "value": get_val(["occupation", "Occupation"])})
            blocks.append({"type": "FIELD", "label": "Referred By", "value": get_val(["referred_by", "Referred By"])})
            
            blocks.append({"type": "SECTION_START", "label": "EMERGENCY CONTACT"})
            blocks.append({"type": "FIELD", "label": "Name", "value": get_val(["emergency_contact_name", "Emergency Contact Name", "Name", "Emergency Name"])})
            blocks.append({"type": "FIELD", "label": "Phone", "value": get_val(["emergency_contact_phone", "Emergency Contact Phone", "Phone", "Emergency Phone"])})
            
            blocks.append({"type": "BOX_DESCRIBE", "label": "Medical Concerns / Symptoms:", "value": get_val(["medical_concerns", "Describe your medical concerns (symptoms, diagnoses, etc)"])})
            blocks.append({"type": "BOX_LEARN", "label": "Current Medications:", "value": get_val(["current_medications", "Are you currently taking any medication? (If yes, please describe)"])})
            blocks.append({"type": "FOOTER", "value": "Confidential Health Profile"})
            
            return blocks
            
    except json.JSONDecodeError:
        pass
    
    # Fallback to empty blocks if parsing fails, or return raw structure representation
    print(f"[DEBUG] tag_parser failed to decode JSON: {clean_text[:100]}...")
    return []
