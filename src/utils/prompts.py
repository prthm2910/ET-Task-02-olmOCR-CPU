def get_photo_form_prompt():
    """Returns the strict tagging prompt for the PHOTO FORM 6-column mapping."""
    return (
        "You are a highly accurate OCR system. Your goal is to convert the 'PHOTO FORM' into a "
        "structured format that will be mapped into a 6-column Word table. "
        "Output ONLY the following tags in order:\n\n"
        "[TITLE] PHOTO FORM\n"
        "[METADATA] PHOTO ID #: [Value] .TIF\n"
        "[CONTRIBUTOR] CONTRIBUTOR NAME: [Value]\n"
        "[BOX_TITLE] Give this photo a TITLE: [Value]\n"
        "[SECTION_START] WHERE\n"
        "  [FIELD] Neighborhood: [Value]\n"
        "  [FIELD] Town/City: [Value]\n"
        "  [FIELD_LR] State: [Value] | Country: [Value]\n"
        "  [CHECK] I don't know: [X/ ]\n"
        "[SECTION_START] WHEN\n"
        "  [FIELD] Year: [Value]\n"
        "  [FIELD_LR] Month: [Value] | Day: [Value]\n"
        "  [CHECK] I don't know: [X/ ]\n"
        "[SECTION_START] PEOPLE\n"
        "  [FIELD] 1: [Name]\n"
        "  [FIELD] 2: [Name]\n"
        "  [FIELD] 3: [Name]\n"
        "  [FIELD] 4: [Name]\n"
        "  [CHECK] I don't know: [X/ ]\n"
        "[BOX_DESCRIBE] Please DESCRIBE this photo...: [Value]\n"
        "[BOX_LEARN] Is there anything...: [Value]\n"
        "[FOOTER] Reviewer #1 Initials: [Value] | Reviewer #2 Initials: [Value] | Event #: [Value]\n\n"
        "### RULES:\n"
        "- [FIELD_LR] is for side-by-side fields (Left | Right).\n"
        "- [CHECK] is MUST be [X] if checked, [ ] if empty.\n"
        "- NO additional text. ONLY the tags."
    )

def get_health_form_prompt():
    """Returns the strict tagging prompt for the HEALTH INTAKE FORM."""
    print("DEBUG: Loading Health Form Prompt from src/utils/prompts.py")
    return (
        "You are a highly accurate OCR system. Your goal is to convert the 'HEALTH INTAKE FORM' into a "
        "structured format that will be mapped into a 6-column Word table. "
        "Output ONLY the following tags in order:\n\n"
        "[TITLE] HEALTH INTAKE FORM\n"
        "[METADATA] Date: [Value]\n"
        "[SECTION_START] PATIENT INFORMATION\n"
        "  [FIELD] Name: [Value]\n"
        "  [FIELD] DOB: [Value]\n"
        "  [FIELD] Address: [Value]\n"
        "  [FIELD_LR] City: [Value] | State: [Value]\n"
        "  [FIELD_LR] Zip: [Value] | Gender: [Value]\n"
        "  [FIELD] Email: [Value]\n"
        "  [FIELD] Phone #: [Value]\n"
        "  [FIELD] Marital Status: [Value]\n"
        "  [FIELD] Occupation: [Value]\n"
        "  [FIELD] Referred By: [Value]\n"
        "[SECTION_START] EMERGENCY CONTACT\n"
        "  [FIELD] Name: [Value]\n"
        "  [FIELD] Phone: [Value]\n"
        "[BOX_DESCRIBE] Describe your medical concerns (symptoms, diagnoses, etc): [Value]\n"
        "[BOX_LEARN] Are you currently taking any medication? (If yes, please describe): [Value]\n"
        "[FOOTER] Confidential Health Profile\n\n"
        "### RULES:\n"
        "- [FIELD_LR] is for side-by-side fields (Left | Right).\n"
        "- NO additional text. ONLY the tags."
    )

def get_general_prompt():
    """Returns the prompt for general handwritten text images, outputting strictly as Markdown."""
    return (
        "You are a highly capable OCR text extraction system. Your task is to read the handwritten text in the "
        "provided image and perfectly transcribe it into plain Markdown text. "
        "Preserve the original vertical structure (paragraphs, lists) but focus on the transcription. "
        "Do not output anything besides the exact text present in the image. "
        "CRITICAL: Do NOT truncate, summarize, or skip any words. Extract every single word and sentence exactly as written."
    )

def get_general_table_prompt():
    """Returns the prompt for handwritten or hand-drawn table extraction into Markdown format."""
    return (
        "You are a highly accurate OCR system specialized in extracting structured data from handwritten or hand-drawn tables. "
        "Your task is to convert the handwritten table in the image into a standard Markdown pipe table format (| Column 1 | Column 2 |). "
        "Ensure you capture every row and column accurately, even if the lines are hand-drawn or irregular. "
        "Each handwritten cell's content must be transcribed exactly into the corresponding Markdown table cell. "
        "Do not output anything besides the Markdown table structure."
    )
