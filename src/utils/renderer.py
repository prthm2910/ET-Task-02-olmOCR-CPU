def parse_tags_to_html(raw_text, mode):
    """
    Parses structured tags into a perfectly formatted visual HTML table.
    Works for Photo_Form and Health_Form. Optimized for themed UIs.
    Now handles multiple parts in [FIELD_LR] tags.
    """
    html = '<table style="width:100%; border-collapse: collapse; font-family: sans-serif; background-color: transparent !important; color: inherit !important; border: 1px solid rgba(255,255,255,0.1);">'
    lines = raw_text.strip().split('\n')
    
    current_section = None
    section_rows = []
    
    def render_section(section_name, rows):
        section_html = ""
        if not rows: return section_html
        rowspan = len(rows)
        for i, row in enumerate(rows):
            section_html += "<tr>"
            if i == 0:
                section_html += f'<td rowspan="{rowspan}" style="font-weight:bold; padding:12px; vertical-align: top; background-color: transparent !important; color: inherit !important; border: 1px solid rgba(255,255,255,0.1);">{section_name}</td>'
            
            section_html += row['cells']
            
            if i == 0 and 'checkbox' in row:
                section_html += f'<td rowspan="{rowspan}" style="text-align:center; padding:12px; vertical-align: middle; border: 1px solid rgba(255,255,255,0.1);">{row["checkbox"]}</td>'
            elif 'checkbox' not in row and i == 0:
                # Add an empty cell for checkbox column if none exists
                # Wait, this logic needs to be consistent. Let's ensure column 5 is always handled.
                pass
                
            section_html += "</tr>"
        return section_html
 
    import re
    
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
            html += f'<tr><td colspan="6" style="text-align:right; font-weight:bold; font-size:1.25em; padding:16px; border-bottom: 2px solid rgba(255,255,255,0.2);">{line.replace("[TITLE]", "").strip()}</td></tr>'
            
        elif line.startswith("[METADATA]"):
            html += f'<tr><td colspan="6" style="font-weight:bold; padding:10px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{line.replace("[METADATA]", "").strip()}</td></tr>'
            
        elif line.startswith("[CONTRIBUTOR]"):
            html += f'<tr><td colspan="6" style="padding:10px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);"><strong>Contributor:</strong> {line.replace("[CONTRIBUTOR]", "").strip()}</td></tr>'
            
        elif line.startswith("[BOX_TITLE]"):
            label = "Give this photo a TITLE:" if mode == "Photo_Form" else "Form Title:"
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_TITLE]", "").strip()
            html += f'<tr><td style="font-weight:bold; padding:10px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{label}</td><td colspan="5" style="padding:10px; border: 1px solid rgba(255,255,255,0.1);">{val}</td></tr>'
            
        elif line.startswith("[SECTION_START]"):
            if section_rows:
                html += render_section(current_section if current_section else "Information", section_rows)
            
            raw_sec = line.replace("[SECTION_START]", "").strip()
            if mode == "Photo_Form":
                if raw_sec == "WHERE": current_section = "WHERE was this photo taken?"
                elif raw_sec == "WHEN": current_section = "WHEN was this photo taken?"
                elif raw_sec == "PEOPLE": current_section = "Name the PEOPLE in this photo:"
                else: current_section = raw_sec
            else:
                current_section = raw_sec
            section_rows = []
            
        elif line.startswith("[FIELD]"):
            if ":" not in line: continue
            label, val = line.replace("[FIELD]", "").strip().split(":", 1)
            cells_html = f'<td style="font-weight:bold; padding:10px; width: 15%; border: 1px solid rgba(255,255,255,0.1);">{label.strip()}:</td><td colspan="4" style="padding:10px; border: 1px solid rgba(255,255,255,0.1);">{val.strip()}</td>'
            section_rows.append({'cells': cells_html})
            
        elif line.startswith("[FIELD_LR]"):
            parts = [p.strip() for p in line.replace("[FIELD_LR]", "").split("|") if ":" in p]
            # Chunk parts into pairs
            for i in range(0, len(parts), 2):
                chunk = parts[i:i+2]
                cells_html = ""
                for idx, part in enumerate(chunk):
                    label, val = part.split(":", 1)
                    cells_html += f'<td style="font-weight:bold; padding:10px; border: 1px solid rgba(255,255,255,0.1);">{label.strip()}:</td><td style="padding:10px; width: 25%; border: 1px solid rgba(255,255,255,0.1);">{val.strip()}</td>'
                
                # If only one part in chunk, add an empty filler
                if len(chunk) == 1:
                    cells_html += '<td colspan="2" style="border: 1px solid rgba(255,255,255,0.1);"></td>'
                
                section_rows.append({'cells': cells_html})
                
        elif line.startswith("[CHECK]"):
            status = "[X]" if "[X]" in line else "☐"
            label = line.replace("[CHECK]", "").replace("[X]", "").replace("[ ]", "").strip()
            checkbox_html = f'<div style="border: 1px solid rgba(255,255,255,0.1); padding: 5px; border-radius: 4px;">{status}<br><small>{label}</small></div>'
            if section_rows:
                section_rows[0]['checkbox'] = checkbox_html
 
        elif line.startswith("[BOX_DESCRIBE]"):
            if current_section:
                html += render_section(current_section, section_rows)
                current_section = None
            
            label = "Please DESCRIBE this photo..." if mode == "Photo_Form" else "Medical Concerns / Symptoms:"
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_DESCRIBE]", "").strip()
            html += f'<tr><td style="font-weight:bold; padding:12px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{label}</td><td colspan="5" style="padding:16px; height: 120px; vertical-align: top; border: 1px solid rgba(255,255,255,0.1);">{val}</td></tr>'
 
        elif line.startswith("[BOX_LEARN]"):
            label = "Is there anything about this photo..." if mode == "Photo_Form" else "Current Medications:"
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_LEARN]", "").strip()
            html += f'<tr><td style="font-weight:bold; padding:12px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{label}</td><td colspan="5" style="padding:16px; height: 120px; vertical-align: top; border: 1px solid rgba(255,255,255,0.1);">{val}</td></tr>'
 
        elif line.startswith("[FOOTER]"):
            html += f'<tr><td colspan="6" style="font-style:italic; font-size:0.85em; padding:12px; text-align: center; color: rgba(255,255,255,0.5); border-top: 1px solid rgba(255,255,255,0.1);">{line.replace("[FOOTER]", "").strip()}</td></tr>'
 
    if current_section:
        html += render_section(current_section, section_rows)
        
    # VALIDATION: If we only have the table header and no rows were actually rendered
    if html.count("<tr>") <= 1:
        return f"""
        <div style="padding: 20px; border: 1px solid #ff4b4b; border-radius: 5px; background-color: rgba(255,75,75,0.1);">
            <h4 style="color: #ff4b4b; margin-top: 0;">⚠️ Extraction Format Error</h4>
            <p>The model response did not contain the expected structure. This often happens if the model echoes the prompt or fails to use the required [TAGS].</p>
            <p><strong>Raw Hint:</strong> {raw_text[:100]}...</p>
        </div>
        """

    html += '</table>'
    return html
