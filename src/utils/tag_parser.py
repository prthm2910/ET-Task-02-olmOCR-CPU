import re

def parse_ocr_tags(raw_text, mode):
    """
    Unified AST Parser for olmOCR structured outputs.
    Takes raw model output and standardizes it into a sequence of Python block definitions.
    Prevents repetitive regex logic across DOCX and HTML rendering.
    """
    lines = raw_text.strip().split('\n')
    blocks = []
    
    for line in lines:
        line = line.strip()
        if not line: continue

        # Normalization: Convert Markdown **TAG** to [TAG] for uniform processing
        # 1. Handle explicit tags in bold: **FIELD** -> [FIELD]
        line = re.sub(r'^\s*\*\*(TITLE|SECTION_START|FIELD|FIELD_LR|CHECK|BOX_TITLE|BOX_DESCRIBE|BOX_LEARN|FOOTER|METADATA|CONTRIBUTOR)\*\*', r'[\1]', line, flags=re.IGNORECASE)
        # 2. Handle implicit fields in bold: **Name**: Value -> [FIELD] Name: Value
        line = re.sub(r'^\s*\*\*(.*?)\*\*:', r'[FIELD] \1:', line)
        # 3. Handle remaining bold wrappers: **[TAG]** -> [TAG]
        line = re.sub(r'^\s*\*\*(\[.*?\])\*\*', r'\1', line)

        if line.startswith("[TITLE]"):
            blocks.append({"type": "TITLE", "value": line.replace("[TITLE]", "").strip()})
            
        elif line.startswith("[METADATA]"):
            blocks.append({"type": "METADATA", "value": line.replace("[METADATA]", "").strip()})
            
        elif line.startswith("[CONTRIBUTOR]"):
            blocks.append({"type": "CONTRIBUTOR", "value": line.replace("[CONTRIBUTOR]", "").strip()})
            
        elif line.startswith("[BOX_TITLE]"):
            label = "Give this photo a TITLE:" if mode == "Photo_Form" else "Form Title:"
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_TITLE]", "").strip()
            blocks.append({"type": "BOX_TITLE", "label": label, "value": val})
            
        elif line.startswith("[SECTION_START]"):
            raw_sec = line.replace("[SECTION_START]", "").strip()
            label = raw_sec
            if mode == "Photo_Form":
                if raw_sec == "WHERE": label = "WHERE was this photo taken?"
                elif raw_sec == "WHEN": label = "WHEN was this photo taken?"
                elif raw_sec == "PEOPLE": label = "Name the PEOPLE in this photo:"
            blocks.append({"type": "SECTION_START", "raw": raw_sec, "label": label})
            
        elif line.startswith("[FIELD]"):
            if ":" not in line: continue
            label, val = line.replace("[FIELD]", "").strip().split(":", 1)
            blocks.append({"type": "FIELD", "label": label.strip(), "value": val.strip()})
            
        elif line.startswith("[FIELD_LR]"):
            parts = [p.strip() for p in line.replace("[FIELD_LR]", "").split("|") if ":" in p]
            pairs = []
            for part in parts:
                label, val = part.split(":", 1)
                pairs.append({"label": label.strip(), "value": val.strip()})
            if pairs:
                blocks.append({"type": "FIELD_LR", "pairs": pairs})
                
        elif line.startswith("[CHECK]"):
            is_checked = "[X]" in line
            status = "[X]" if is_checked else "☐"
            label = line.replace("[CHECK]", "").replace("[X]", "").replace("[ ]", "").strip()
            blocks.append({"type": "CHECK", "is_checked": is_checked, "status": status, "label": label})
            
        elif line.startswith("[BOX_DESCRIBE]"):
            label = "Please DESCRIBE this photo..." if mode == "Photo_Form" else "Medical Concerns / Symptoms:"
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_DESCRIBE]", "").strip()
            blocks.append({"type": "BOX_DESCRIBE", "label": label, "value": val})
            
        elif line.startswith("[BOX_LEARN]"):
            label = "Is there anything about this photo..." if mode == "Photo_Form" else "Current Medications:"
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_LEARN]", "").strip()
            blocks.append({"type": "BOX_LEARN", "label": label, "value": val})
            
        elif line.startswith("[FOOTER]"):
            blocks.append({"type": "FOOTER", "value": line.replace("[FOOTER]", "").strip()})
            
    return blocks
