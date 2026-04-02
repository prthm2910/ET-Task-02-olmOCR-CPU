from src.utils.tag_parser import parse_ocr_tags

def parse_tags_to_html(raw_text, mode):
    """
    Parses structured tags into a perfectly formatted visual HTML table.
    Works for Photo_Form and Health_Form. Optimized for themed UIs.
    Now handles multiple parts in [FIELD_LR] tags.
    """
    html = '<table style="width:100%; border-collapse: collapse; font-family: sans-serif; background-color: transparent !important; color: inherit !important; border: 1px solid rgba(255,255,255,0.1);">'
    blocks = parse_ocr_tags(raw_text, mode)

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
            if i == 0:
                if 'checkbox' in row:
                    section_html += f'<td rowspan="{rowspan}" style="text-align:center; padding:12px; vertical-align: middle; border: 1px solid rgba(255,255,255,0.1);">{row["checkbox"]}</td>'
                else:
                    # Ensure the 6th column is always present for correct table structure.
                    section_html += f'<td rowspan="{rowspan}" style="border: 1px solid rgba(255,255,255,0.1);"></td>'
            section_html += "</tr>"
        return section_html

    for block in blocks:
        btype = block["type"]

        if btype == "TITLE":
            html += f'<tr><td colspan="6" style="text-align:right; font-weight:bold; font-size:1.25em; padding:16px; border-bottom: 2px solid rgba(255,255,255,0.2);">{block["value"]}</td></tr>'

        elif btype == "METADATA":
            html += f'<tr><td colspan="6" style="font-weight:bold; padding:10px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{block["value"]}</td></tr>'

        elif btype == "CONTRIBUTOR":
            html += f'<tr><td colspan="6" style="padding:10px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);"><strong>Contributor:</strong> {block["value"]}</td></tr>'

        elif btype == "BOX_TITLE":
            html += f'<tr><td style="font-weight:bold; padding:10px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{block["label"]}</td><td colspan="5" style="padding:10px; border: 1px solid rgba(255,255,255,0.1);">{block["value"]}</td></tr>'

        elif btype == "SECTION_START":
            if section_rows:
                html += render_section(current_section if current_section else "Information", section_rows)
            current_section = block["label"]
            section_rows = []

        elif btype == "FIELD":
            cells_html = f'<td style="font-weight:bold; padding:10px; width: 15%; border: 1px solid rgba(255,255,255,0.1);">{block["label"]}:</td><td colspan="4" style="padding:10px; border: 1px solid rgba(255,255,255,0.1);">{block["value"]}</td>'
            section_rows.append({'cells': cells_html})

        elif btype == "FIELD_LR":
            pairs = block["pairs"]
            for i in range(0, len(pairs), 2):
                chunk = pairs[i:i+2]
                cells_html = ""
                for kv in chunk:
                    cells_html += f'<td style="font-weight:bold; padding:10px; border: 1px solid rgba(255,255,255,0.1);">{kv["label"]}:</td><td style="padding:10px; width: 25%; border: 1px solid rgba(255,255,255,0.1);">{kv["value"]}</td>'
                if len(chunk) == 1:
                    cells_html += '<td colspan="2" style="border: 1px solid rgba(255,255,255,0.1);"></td>'
                section_rows.append({'cells': cells_html})

        elif btype == "CHECK":
            checkbox_html = f'<div style="border: 1px solid rgba(255,255,255,0.1); padding: 5px; border-radius: 4px;">{block["status"]}<br><small>{block["label"]}</small></div>'
            if section_rows:
                section_rows[0]['checkbox'] = checkbox_html

        elif btype == "BOX_DESCRIBE":
            if current_section:
                html += render_section(current_section, section_rows)
                current_section = None
            html += f'<tr><td style="font-weight:bold; padding:12px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{block["label"]}</td><td colspan="5" style="padding:16px; height: 120px; vertical-align: top; border: 1px solid rgba(255,255,255,0.1);">{block["value"]}</td></tr>'

        elif btype == "BOX_LEARN":
            html += f'<tr><td style="font-weight:bold; padding:12px; background-color: transparent !important; border: 1px solid rgba(255,255,255,0.1);">{block["label"]}</td><td colspan="5" style="padding:16px; height: 120px; vertical-align: top; border: 1px solid rgba(255,255,255,0.1);">{block["value"]}</td></tr>'

        elif btype == "FOOTER":
            html += f'<tr><td colspan="6" style="font-style:italic; font-size:0.85em; padding:12px; text-align: center; color: rgba(255,255,255,0.5); border-top: 1px solid rgba(255,255,255,0.1);">{block["value"]}</td></tr>'
 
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
