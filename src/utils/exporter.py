import re
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

def export_to_docx(content, input_path, output_dir="data/output"):
    """
    Saves content as a single large 6-column table, replicating the visual PHOTO FORM exactly.
    """
    base_name = Path(input_path).stem
    output_path = Path(output_dir) / f"{base_name}-Output.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    doc = Document()
    # Set narrow margins for the complex table
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)

    # Initialize the ONE big table (6 columns)
    # Col 1: Major Label | Col 2: Key L | Col 3: Val L | Col 4: Key R | Col 5: Val R | Col 6: Checkbox
    table = doc.add_table(rows=0, cols=6)
    table.style = 'Table Grid'
    table.autofit = False
    
    # Set column widths (roughly adding up to 7.5 inches)
    widths = [Inches(1.2), Inches(1.2), Inches(1.8), Inches(1.0), Inches(1.5), Inches(0.8)]
    for i, width in enumerate(widths):
        table.columns[i].width = width

    lines = content.split('\n')
    current_section = None
    row_idx = -1

    def add_row():
        nonlocal row_idx
        row_idx += 1
        return table.add_row().cells

    for line in lines:
        line = line.strip()
        if not line: continue

        if line.startswith("[TITLE]"):
            cells = add_row()
            merged = cells[0].merge(cells[5])
            p = merged.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT # "PHOTO FORM" is at the top right
            run = p.add_run(line.replace("[TITLE]", "").strip())
            run.bold = True
            run.font.size = Pt(16)

        elif line.startswith("[METADATA]"):
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = line.replace("[METADATA]", "").strip()
            merged.paragraphs[0].runs[0].bold = True

        elif line.startswith("[CONTRIBUTOR]"):
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = line.replace("[CONTRIBUTOR]", "").strip()
            merged.paragraphs[0].runs[0].bold = True

        elif line.startswith("[BOX_TITLE]"):
            cells = add_row()
            cells[0].text = "Give this photo a TITLE:"
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            merged_val.text = line.split("TITLE:", 1)[1].strip()

        elif line.startswith("[SECTION_START]"):
            current_section = line.replace("[SECTION_START]", "").strip()
            section_label_cell = None
            section_check_cell = None

        elif line.startswith("[FIELD]"):
            label, val = line.replace("[FIELD]", "").strip().split(":", 1)
            cells = add_row()
            cells[1].text = label.strip() + ":"
            cells[1].paragraphs[0].runs[0].bold = True
            merged_val = cells[2].merge(cells[4])
            merged_val.text = val.strip()

            if current_section:
                if not section_label_cell:
                    section_text = current_section
                    if current_section == "WHERE": section_text = "WHERE was this photo taken?"
                    elif current_section == "WHEN": section_text = "WHEN was this photo taken?"
                    elif current_section == "PEOPLE": section_text = "Name the PEOPLE in this photo:"
                    
                    cells[0].text = section_text
                    cells[0].paragraphs[0].runs[0].bold = True
                    section_label_cell = cells[0]
                    section_check_cell = cells[5]
                else:
                    section_label_cell.merge(cells[0])
                    section_check_cell.merge(cells[5])

        elif line.startswith("[FIELD_LR]"):
            # Format: State: MA | Country: USA
            parts = line.replace("[FIELD_LR]", "").split("|")
            cells = add_row()
            if len(parts) == 2:
                # Left part
                l_label, l_val = parts[0].strip().split(":", 1)
                cells[1].text = l_label.strip() + ":"
                cells[1].paragraphs[0].runs[0].bold = True
                cells[2].text = l_val.strip()
                # Right part
                r_label, r_val = parts[1].strip().split(":", 1)
                cells[3].text = r_label.strip() + ":"
                cells[3].paragraphs[0].runs[0].bold = True
                cells[4].text = r_val.strip()

            if current_section:
                if not section_label_cell:
                    section_text = current_section
                    if current_section == "WHERE": section_text = "WHERE was this photo taken?"
                    elif current_section == "WHEN": section_text = "WHEN was this photo taken?"
                    elif current_section == "PEOPLE": section_text = "Name the PEOPLE in this photo:"
                    
                    cells[0].text = section_text
                    cells[0].paragraphs[0].runs[0].bold = True
                    section_label_cell = cells[0]
                    section_check_cell = cells[5]
                else:
                    section_label_cell.merge(cells[0])
                    section_check_cell.merge(cells[5])

        elif line.startswith("[CHECK]"):
            status = "[X]" if "[X]" in line else "☐"
            label = line.replace("[CHECK]", "").replace("[X]", "").replace("[ ]", "").strip()
            if section_check_cell:
                section_check_cell.text = f"{status}\n{label}"
                section_check_cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                table.rows[-1].cells[5].text = f"{status}\n{label}"
                table.rows[-1].cells[5].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

        elif line.startswith("[BOX_DESCRIBE]"):
            cells = add_row()
            cells[0].text = "Please DESCRIBE this photo..."
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            if ":" in line:
                merged_val.text = line.split(":", 1)[1].strip()
            else:
                merged_val.text = line.replace("[BOX_DESCRIBE]", "").strip()

        elif line.startswith("[BOX_LEARN]"):
            cells = add_row()
            cells[0].text = "Is there anything about this photo..."
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            if ":" in line:
                merged_val.text = line.split(":", 1)[1].strip()
            else:
                merged_val.text = line.replace("[BOX_LEARN]", "").strip()

        elif line.startswith("[FOOTER]"):
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = line.replace("[FOOTER]", "").strip()
            for run in merged.paragraphs[0].runs:
                run.italic = True
                run.font.size = Pt(10)

    doc.save(output_path)
    return output_path
