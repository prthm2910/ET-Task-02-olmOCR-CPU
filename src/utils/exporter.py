import re
import logging
import os
from datetime import datetime
from pathlib import Path
from docx import Document
from src.utils.tag_parser import parse_ocr_tags
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import pypandoc
import markdownify
from src.utils.formatter import repair_markdown_table

logger = logging.getLogger(__name__)

def _add_ocr_to_doc(doc, content, mode):
    """Internal helper to add a single OCR result to an existing Document object."""
    if mode in ["General", "General Table"]:
        md_content = markdownify.markdownify(content, heading_style="ATX")
        md_content = repair_markdown_table(md_content)
        doc.add_paragraph(md_content)
        return doc

    table = doc.add_table(rows=0, cols=6)
    table.style = 'Table Grid'
    table.autofit = False
    
    widths = [Inches(1.2), Inches(1.2), Inches(1.8), Inches(1.0), Inches(1.5), Inches(0.8)]
    for i, width in enumerate(widths):
        table.columns[i].width = width

    blocks = parse_ocr_tags(content, mode)
    row_idx = -1

    def add_row():
        nonlocal row_idx
        row_idx += 1
        return table.add_row().cells

    section_label_cell = None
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

        elif btype == "FIELD":
            cells = add_row()
            cells[1].text = block["label"] + ":"
            cells[1].paragraphs[0].runs[0].bold = True
            merged_val = cells[2].merge(cells[5])
            merged_val.text = block["value"]

            if current_section_label:
                if not section_label_cell:
                    cells[0].text = current_section_label
                    cells[0].paragraphs[0].runs[0].bold = True
                    section_label_cell = cells[0]
                else:
                    section_label_cell.merge(cells[0])

        elif btype == "FIELD_LR":
            pairs = block["pairs"]
            for i in range(0, len(pairs), 2):
                chunk = pairs[i:i+2]
                cells = add_row()
                for idx, kv in enumerate(chunk):
                    col_base = 1 if idx == 0 else 3
                    cells[col_base].text = kv["label"] + ":"
                    cells[col_base].paragraphs[0].runs[0].bold = True
                    # If 2 parts, use col+1. If 1 part, merge till end
                    val_cell = cells[col_base+1]
                    if len(chunk) == 1:
                        val_cell = val_cell.merge(cells[5])
                    val_cell.text = kv["value"]

                if current_section_label:
                    if not section_label_cell:
                        cells[0].text = current_section_label
                        cells[0].paragraphs[0].runs[0].bold = True
                        section_label_cell = cells[0]
                    else:
                        section_label_cell.merge(cells[0])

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
    
    return doc

def export_to_docx(content, input_path, mode, output_dir="data/output"):
    """
    Unified entry point for exporting OCR results to Word (.docx).
    Supports Photo_Form, Health_Form (tabular), and General (markdown).
    """
    base_name = Path(input_path).stem
    final_output_dir = Path(output_dir) / mode
    output_path = final_output_dir / f"{base_name}-Output.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    if mode in ["General", "General Table"]:
        md_content = markdownify.markdownify(content, heading_style="ATX")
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

    doc = _add_ocr_to_doc(doc, content, mode)
    doc.save(output_path)
    return output_path

def export_batch_to_docx(batch_data, mode, output_dir="data/output"):
    """
    Stitches multiple OCR results into a single Word document.
    batch_data: list of tuples (content, input_filename)
    """
    if not batch_data:
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_output_dir = Path(output_dir) / "Batches" / mode
    output_path = final_output_dir / f"Batch_Result_{timestamp}.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if mode in ["General", "General Table"]:
        combined_md = ""
        for content, filename in batch_data:
            combined_md += f"# File: {filename}\n\n"
            md = markdownify.markdownify(content, heading_style="ATX")
            combined_md += repair_markdown_table(md)
            combined_md += "\n\n---\n\n"
        
        pypandoc.convert_text(combined_md, 'docx', format='md', outputfile=str(output_path))
        return output_path

    doc = Document()
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)

    for i, (content, filename) in enumerate(batch_data):
        if i > 0:
            doc.add_page_break()
        
        doc.add_heading(f"Source File: {filename}", level=1)
        doc = _add_ocr_to_doc(doc, content, mode)

    doc.save(output_path)
    return output_path
