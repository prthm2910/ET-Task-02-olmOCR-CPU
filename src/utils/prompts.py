def get_photo_form_prompt():
    return (
        "You are a highly accurate OCR system. Your goal is to convert the 'PHOTO FORM' "
        "into the exact structured JSON format provided by the schema. "
        "Extract all requested fields accurately. Do not invent information.\n\n"
        "EXAMPLE OUTPUT:\n"
        "{\n"
        '  "photo_id": "12345",\n'
        '  "contributor_name": "John Doe",\n'
        '  "photo_title": "Summer Vacation at the Beach",\n'
        '  "where_neighborhood": "Downtown",\n'
        '  "where_town_city": "Los Angeles",\n'
        '  "where_state": "CA",\n'
        '  "where_country": "USA",\n'
        '  "where_dont_know": false,\n'
        '  "when_year": "1995",\n'
        '  "when_month": "07",\n'
        '  "when_day": "15",\n'
        '  "when_dont_know": false,\n'
        '  "people_1": "Jane Doe",\n'
        '  "people_2": "Jimmy Doe",\n'
        '  "people_3": "",\n'
        '  "people_4": "",\n'
        '  "people_dont_know": false,\n'
        '  "describe_photo": "Family enjoying a sunny afternoon.",\n'
        '  "learn_more": "Stayed near the resort.",\n'
        '  "reviewer_1_initials": "JD",\n'
        '  "reviewer_2_initials": "RM",\n'
        '  "event_number": "Ev-01"\n'
        "}"
    )

def get_health_form_prompt():
    return (
        "You are a highly accurate OCR system. Your goal is to convert the 'HEALTH INTAKE FORM' "
        "into the exact structured JSON format provided by the schema. "
        "Extract all requested fields accurately. Do not invent information.\n\n"
        "EXAMPLE OUTPUT:\n"
        "{\n"
        '  "date": "10/12/2023",\n'
        '  "patient_name": "Alice Smith",\n'
        '  "dob": "05/14/1980",\n'
        '  "address": "123 Main St",\n'
        '  "city": "Springfield",\n'
        '  "state": "IL",\n'
        '  "zip_code": "62704",\n'
        '  "gender": "Female",\n'
        '  "email": "alice@email.com",\n'
        '  "phone": "555-1234",\n'
        '  "marital_status": "Married",\n'
        '  "occupation": "Teacher",\n'
        '  "referred_by": "Dr. Miller",\n'
        '  "emergency_contact_name": "Bob Smith",\n'
        '  "emergency_contact_phone": "555-9876",\n'
        '  "medical_concerns": "Frequent headaches.",\n'
        '  "current_medications": "Ibuprofen PRN"\n'
        "}"
    )

def get_general_prompt():
    return (
        "You are a highly accurate OCR system. Convert the provided image into a structured markdown document. "
        "Follow a logical structure using appropriate headers (##), bolded text (**text**), and lists (-). "
        "Do not invent information. Output strictly using the JSON schema provided.\n\n"
        "EXAMPLE OUTPUT:\n"
        "{\n"
        '  "markdown_content": "# Monthly Report\\n\\n## Overview\\nSales increased.\\n\\n- Key Metric 1: $10K\\n- Key Metric 2: 450 users"\n'
        "}"
    )

def get_general_table_prompt():
    return (
        "You are a highly accurate table extraction system. Look at the image provided and extract ALL tables present. "
        "Format the output strictly as Github-Flavored Markdown tables. Ensure all rows and columns match. "
        "Output strictly using the JSON schema provided.\n\n"
        "EXAMPLE OUTPUT:\n"
        "{\n"
        '  "markdown_content": "| ID | Name | Role |\\n|---|---|---|\\n| 1 | Alice | Admin |\\n| 2 | Bob | User |"\n'
        "}"
    )
