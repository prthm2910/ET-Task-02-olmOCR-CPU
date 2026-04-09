import json

def parse_ocr_tags(raw_text, mode):
    """
    Unified AST Parser for olmOCR structured outputs.
    Parses the validated JSON Schema response and standardizes it into a sequence of Python block definitions
    expected by the renderer and exporter.
    """
    try:
        data = json.loads(raw_text)
        blocks = []
        
        if mode == "Photo_Form":
            if data.get("photo_title"):
                blocks.append({"type": "TITLE", "value": "PHOTO FORM"})
            
            blocks.append({"type": "SECTION_START", "label": "FORM INFORMATION"})
            blocks.append({"type": "FIELD", "label": "PHOTO ID #", "value": data.get("photo_id", "")})
            blocks.append({"type": "FIELD", "label": "CONTRIBUTOR NAME", "value": data.get("contributor_name", "")})
            blocks.append({"type": "BOX_TITLE", "label": "Give this photo a TITLE:", "value": data.get("photo_title", "")})
            
            blocks.append({"type": "SECTION_START", "label": "WHERE was this photo taken?"})
            blocks.append({"type": "FIELD", "label": "Neighborhood", "value": data.get("where_neighborhood", "")})
            blocks.append({"type": "FIELD", "label": "Town/City", "value": data.get("where_town_city", "")})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "State", "value": data.get("where_state", "")},
                {"label": "Country", "value": data.get("where_country", "")}
            ]})
            dk_where = data.get("where_dont_know", False)
            blocks.append({"type": "CHECK", "is_checked": dk_where, "status": "[X]" if dk_where else "☐", "label": "I don't know"})
            
            blocks.append({"type": "SECTION_START", "label": "WHEN was this photo taken?"})
            blocks.append({"type": "FIELD", "label": "Year", "value": data.get("when_year", "")})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "Month", "value": data.get("when_month", "")},
                {"label": "Day", "value": data.get("when_day", "")}
            ]})
            dk_when = data.get("when_dont_know", False)
            blocks.append({"type": "CHECK", "is_checked": dk_when, "status": "[X]" if dk_when else "☐", "label": "I don't know"})
            
            blocks.append({"type": "SECTION_START", "label": "Name the PEOPLE in this photo:"})
            blocks.append({"type": "FIELD", "label": "1", "value": data.get("people_1", "")})
            blocks.append({"type": "FIELD", "label": "2", "value": data.get("people_2", "")})
            blocks.append({"type": "FIELD", "label": "3", "value": data.get("people_3", "")})
            blocks.append({"type": "FIELD", "label": "4", "value": data.get("people_4", "")})
            dk_people = data.get("people_dont_know", False)
            blocks.append({"type": "CHECK", "is_checked": dk_people, "status": "[X]" if dk_people else "☐", "label": "I don't know"})
            
            blocks.append({"type": "BOX_DESCRIBE", "label": "Please DESCRIBE this photo...", "value": data.get("describe_photo", "")})
            blocks.append({"type": "BOX_LEARN", "label": "Is there anything about this photo...", "value": data.get("learn_more", "")})
            
            rev_1 = data.get("reviewer_1_initials", "") or ""
            rev_2 = data.get("reviewer_2_initials", "") or ""
            event = data.get("event_number", "") or ""
            footer = f"Reviewer #1 Initials: {rev_1} | Reviewer #2 Initials: {rev_2} | Event #: {event}"
            blocks.append({"type": "FOOTER", "value": footer})
            
            return blocks
            
        elif mode == "Health_Form":
            blocks.append({"type": "TITLE", "value": "HEALTH INTAKE FORM"})
            
            blocks.append({"type": "SECTION_START", "label": "PATIENT INFORMATION"})
            blocks.append({"type": "FIELD", "label": "Date", "value": data.get("date", "")})
            blocks.append({"type": "FIELD", "label": "Name", "value": data.get("patient_name", "")})
            blocks.append({"type": "FIELD", "label": "DOB", "value": data.get("dob", "")})
            blocks.append({"type": "FIELD", "label": "Address", "value": data.get("address", "")})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "City", "value": data.get("city", "")},
                {"label": "State", "value": data.get("state", "")}
            ]})
            blocks.append({"type": "FIELD_LR", "pairs": [
                {"label": "Zip", "value": data.get("zip_code", "")},
                {"label": "Gender", "value": data.get("gender", "")}
            ]})
            blocks.append({"type": "FIELD", "label": "Email", "value": data.get("email", "")})
            blocks.append({"type": "FIELD", "label": "Phone #", "value": data.get("phone", "")})
            blocks.append({"type": "FIELD", "label": "Marital Status", "value": data.get("marital_status", "")})
            blocks.append({"type": "FIELD", "label": "Occupation", "value": data.get("occupation", "")})
            blocks.append({"type": "FIELD", "label": "Referred By", "value": data.get("referred_by", "")})
            
            blocks.append({"type": "SECTION_START", "label": "EMERGENCY CONTACT"})
            blocks.append({"type": "FIELD", "label": "Name", "value": data.get("emergency_contact_name", "")})
            blocks.append({"type": "FIELD", "label": "Phone", "value": data.get("emergency_contact_phone", "")})
            
            blocks.append({"type": "BOX_DESCRIBE", "label": "Medical Concerns / Symptoms:", "value": data.get("medical_concerns", "")})
            blocks.append({"type": "BOX_LEARN", "label": "Current Medications:", "value": data.get("current_medications", "")})
            blocks.append({"type": "FOOTER", "value": "Confidential Health Profile"})
            
            return blocks
            
    except json.JSONDecodeError:
        pass
    
    # Fallback to empty blocks if parsing fails, or return raw structure representation
    print(f"[DEBUG] tag_parser failed to decode JSON: {raw_text[:100]}")
    return []
