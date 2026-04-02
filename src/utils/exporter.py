import re
import os
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import pypandoc
import markdownify
from src.utils.formatter import repair_markdown_table

def export_to_docx(content, input_path, mode, output_dir="data/output"):
    """
    Unified entry point for exporting OCR results to Word (.docx).
    Supports Photo_Form, Health_Form (tabular), and General (markdown).
    """
    base_name = Path(input_path).stem
    # Organize into subfolders based on mode
    final_output_dir = Path(output_dir) / mode
    output_path = final_output_dir / f"{base_name}-Output.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    if mode in ["General", "General Table"]:
        md_content = markdownify.markdownify(content, heading_style="ATX")
        # Repair broken tables to ensure correct column matching for docx
        md_content = repair_markdown_table(md_content)
        pypandoc.convert_text(md_content, 'docx', format='md', outputfile=str(output_path))
        return output_path

    doc = Document()
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)

    table = doc.add_table(rows=0, cols=6)
    table.style = 'Table Grid'
    table.autofit = False
    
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

    section_label_cell = None
    section_check_cell = None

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
            cells = add_row()
            merged = cells[0].merge(cells[5])
            p = merged.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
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
            label = "Give this photo a TITLE:" if mode == "Photo_Form" else "Form Title:"
            cells[0].text = label
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            suffix = "TITLE:" if "TITLE:" in line else "[BOX_TITLE]"
            merged_val.text = line.split(suffix, 1)[1].strip()

        elif line.startswith("[SECTION_START]"):
            current_section = line.replace("[SECTION_START]", "").strip()
            section_label_cell = None
            section_check_cell = None

        elif line.startswith("[FIELD]"):
            if ":" not in line: continue
            label, val = line.replace("[FIELD]", "").strip().split(":", 1)
            cells = add_row()
            cells[1].text = label.strip() + ":"
            cells[1].paragraphs[0].runs[0].bold = True
            merged_val = cells[2].merge(cells[4])
            merged_val.text = val.strip()

            if current_section:
                if not section_label_cell:
                    section_text = current_section
                    if mode == "Photo_Form":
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
            parts = [p.strip() for p in line.replace("[FIELD_LR]", "").split("|") if ":" in p]
            # Chunk parts into pairs (max 2 parts per row for 6-column table)
            for i in range(0, len(parts), 2):
                chunk = parts[i:i+2]
                cells = add_row()
                for idx, part in enumerate(chunk):
                    label, val = part.split(":", 1)
                    col_base = 1 if idx == 0 else 3
                    cells[col_base].text = label.strip() + ":"
                    cells[col_base].paragraphs[0].runs[0].bold = True
                    cells[col_base+1].text = val.strip()

                if current_section:
                    if not section_label_cell:
                        section_text = current_section
                        if mode == "Photo_Form":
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
                # Append if multiple checks
                current = section_check_cell.text
                section_check_cell.text = (current + "\n" if current else "") + f"{status} {label}"
                section_check_cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                table.rows[-1].cells[5].text = f"{status}\n{label}"
                table.rows[-1].cells[5].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

        elif line.startswith("[BOX_DESCRIBE]"):
            cells = add_row()
            label = "Please DESCRIBE this photo..." if mode == "Photo_Form" else "Medical Concerns / Symptoms:"
            cells[0].text = label
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            merged_val.text = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_DESCRIBE]", "").strip()

        elif line.startswith("[BOX_LEARN]"):
            cells = add_row()
            label = "Is there anything about this photo..." if mode == "Photo_Form" else "Current Medications:"
            cells[0].text = label
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            merged_val.text = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_LEARN]", "").strip()

        elif line.startswith("[FOOTER]"):
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = line.replace("[FOOTER]", "").strip()
            for run in merged.paragraphs[0].runs:
                run.italic = True
                run.font.size = Pt(10)

    # VALIDATION: If no rows were added to the table (besides header logic if any)
    if row_idx == -1 and mode not in ["General", "General Table"]:
        print(f"[DEBUG] FAILED: No structured tags found in content for docx export.")
        return None

    doc.save(output_path)
    return output_path
