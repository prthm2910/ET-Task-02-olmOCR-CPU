import re
import logging
from src.utils.tag_parser import parse_ocr_tags
import os
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import pypandoc
import markdownify
from src.utils.formatter import repair_markdown_table

logger = logging.getLogger(__name__)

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

    blocks = parse_ocr_tags(content, mode)
    current_section = None
    row_idx = -1

    def add_row():
        nonlocal row_idx
        row_idx += 1
        return table.add_row().cells

    section_label_cell = None
    section_check_cell = None
    current_section_label = None

    for block in blocks:
        btype = block["type"]

        if btype == "TITLE":
            cells = add_row()
            merged = cells[0].merge(cells[5])
            p = merged.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run = p.add_run(block["value"])
            run.bold = True
            run.font.size = Pt(16)

        elif btype == "METADATA":
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = block["value"]
            merged.paragraphs[0].runs[0].bold = True

        elif btype == "CONTRIBUTOR":
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = block["value"]
            merged.paragraphs[0].runs[0].bold = True

        elif btype == "BOX_TITLE":
            cells = add_row()
            cells[0].text = block["label"]
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            merged_val.text = block["value"]

        elif btype == "SECTION_START":
            current_section_label = block["label"]
            section_label_cell = None
            section_check_cell = None

        elif btype == "FIELD":
            cells = add_row()
            cells[1].text = block["label"] + ":"
            cells[1].paragraphs[0].runs[0].bold = True
            merged_val = cells[2].merge(cells[4])
            merged_val.text = block["value"]

            if current_section_label:
                if not section_label_cell:
                    cells[0].text = current_section_label
                    cells[0].paragraphs[0].runs[0].bold = True
                    section_label_cell = cells[0]
                    section_check_cell = cells[5]
                else:
                    section_label_cell.merge(cells[0])
                    section_check_cell.merge(cells[5])

        elif btype == "FIELD_LR":
            # Chunk parts into pairs (max 2 parts per row for 6-column table)
            pairs = block["pairs"]
            for i in range(0, len(pairs), 2):
                chunk = pairs[i:i+2]
                cells = add_row()
                for idx, kv in enumerate(chunk):
                    col_base = 1 if idx == 0 else 3
                    cells[col_base].text = kv["label"] + ":"
                    cells[col_base].paragraphs[0].runs[0].bold = True
                    cells[col_base+1].text = kv["value"]

                if current_section_label:
                    if not section_label_cell:
                        cells[0].text = current_section_label
                        cells[0].paragraphs[0].runs[0].bold = True
                        section_label_cell = cells[0]
                        section_check_cell = cells[5]
                    else:
                        section_label_cell.merge(cells[0])
                        section_check_cell.merge(cells[5])

        elif btype == "CHECK":
            if section_check_cell:
                # Append if multiple checks
                current = section_check_cell.text
                section_check_cell.text = (current + "\n" if current else "") + f"{block['status']} {block['label']}"
                section_check_cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                table.rows[-1].cells[5].text = f"{block['status']}\n{block['label']}"
                table.rows[-1].cells[5].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

        elif btype == "BOX_DESCRIBE":
            cells = add_row()
            cells[0].text = block["label"]
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            merged_val.text = block["value"]

        elif btype == "BOX_LEARN":
            cells = add_row()
            cells[0].text = block["label"]
            cells[0].paragraphs[0].runs[0].bold = True
            merged_val = cells[1].merge(cells[5])
            merged_val.text = block["value"]

        elif btype == "FOOTER":
            cells = add_row()
            merged = cells[0].merge(cells[5])
            merged.text = block["value"]
            for run in merged.paragraphs[0].runs:
                run.italic = True
                run.font.size = Pt(10)

    # VALIDATION: If no rows were added to the table (besides header logic if any)
    if row_idx == -1 and mode not in ["General", "General Table"]:
        logger.error(f"FAILED: No structured tags found in content for docx export.")
        return None

    doc.save(output_path)
    return output_path
