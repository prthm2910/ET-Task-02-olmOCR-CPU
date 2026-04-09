def get_photo_form_prompt():
    return (
        "You are a highly accurate OCR system. Your goal is to convert the 'PHOTO FORM' "
        "into the exact structured JSON format provided by the schema. "
        "Extract all requested fields accurately."
    )

def get_health_form_prompt():
    return (
        "You are a highly accurate OCR system. Your goal is to convert the 'HEALTH INTAKE FORM' "
        "into the exact structured JSON format provided by the schema. "
        "Extract all requested fields accurately."
    )

def get_general_prompt():
    return (
        "You are a highly capable OCR text extraction system. Your task is to read the handwritten text in the "
        "provided image and completely transcribe it into plain Markdown within the JSON schema's markdown_content field. "
        "Preserve the original vertical structure (paragraphs, lists). Do not summarize."
    )

def get_general_table_prompt():
    return (
        "You are a highly accurate OCR system specialized in extracting structured data from handwritten tables. "
        "Your task is to convert the handwritten table in the image into a standard Markdown pipe table format "
        "inside the markdown_content field of the schema. Capture every row and column accurately."
    )

