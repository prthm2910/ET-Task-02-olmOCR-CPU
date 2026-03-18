import streamlit as st
import pandas as pd
import pypandoc
import markdownify
import tempfile

import threading
import time
import os
import sys
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

# Ensure the root directory is in the path to import src modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.engine import OlmOCREngine
from src.core.inference import run_ocr_inference
from src.utils.prompts import get_prompt, get_general_prompt
from src.utils.exporter import export_to_docx
from src.utils.image import encode_image

# Automatically download pandoc binaries if not found (needed for General Markdown export)
try:
    pypandoc.get_pandoc_version()
except OSError:
    pypandoc.download_pandoc()

# Cache the heavy OlmOCR engine so it only loads once per session (saves ~1 minute of RAM loading)
@st.cache_resource
def load_engine():
    st.info("Initializing 6.5GB OCR Engine... (This happens only once)")
    return OlmOCREngine(models_dir="models")

engine = load_engine()

# --- NEW: Threaded Live Timer Execution ---
def run_inference_threaded(engine, image_uri, prompt_text):
    result_container = []
    error_container = []
    
    def target():
        try:
            res = run_ocr_inference(engine, image_uri, prompt_text)
            result_container.append(res)
        except Exception as e:
            error_container.append(e)

    ctx = get_script_run_ctx()
    thread = threading.Thread(target=target)
    add_script_run_ctx(thread, ctx)
    thread.start()
    
    start_time = time.time()
    timer_placeholder = st.empty()
    
    while thread.is_alive():
        elapsed = time.time() - start_time
        timer_placeholder.info(f"⏳ Processing Image... Time Elapsed: {elapsed:.1f} seconds")
        time.sleep(0.5)
        
    thread.join()
    timer_placeholder.empty()
    
    final_time = time.time() - start_time
    st.success(f"✅ OCR Execution Completed in **{final_time:.2f} seconds**!")
    
    if error_container:
        raise error_container[0]
        
    return result_container[0]


# --- NEW: Exact HTML Parsing for Streamlit UI ---
def parse_tags_to_html(raw_text):
    """Parses the specialized PHOTO FORM tags into a perfectly formatted visual HTML table."""
    html = '<table style="width:100%; border-collapse: collapse; font-family: sans-serif;" border="1">'
    lines = raw_text.strip().split('\n')
    
    current_section = None
    section_rows = []
    
    def render_section(section_name, rows):
        nonlocal html
        if not rows: return
        rowspan = len(rows)
        for i, row in enumerate(rows):
            html += "<tr>"
            if i == 0:
                html += f'<td rowspan="{rowspan}" style="font-weight:bold; padding:8px; vertical-align: top;">{section_name}</td>'
            
            html += row['cells']
            
            if i == 0 and 'checkbox' in row:
                html += f'<td rowspan="{rowspan}" style="text-align:center; padding:8px; vertical-align: middle;">{row["checkbox"]}</td>'
            
            html += "</tr>"

    for line in lines:
        line = line.strip()
        if not line: continue
        
        if line.startswith("[TITLE]"):
            html += f'<tr><td colspan="6" style="text-align:right; font-weight:bold; font-size:1.2em; padding:8px;">{line.replace("[TITLE]", "").strip()}</td></tr>'
            
        elif line.startswith("[METADATA]"):
            html += f'<tr><td colspan="6" style="font-weight:bold; padding:8px;">{line.replace("[METADATA]", "").strip()}</td></tr>'
            
        elif line.startswith("[CONTRIBUTOR]"):
            html += f'<tr><td colspan="6" style="font-weight:bold; padding:8px;">{line.replace("[CONTRIBUTOR]", "").strip()}</td></tr>'
            
        elif line.startswith("[BOX_TITLE]"):
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_TITLE]", "").strip()
            html += f'<tr><td style="font-weight:bold; padding:8px;">Give this photo a TITLE:</td><td colspan="5" style="padding:8px;">{val}</td></tr>'
            
        elif line.startswith("[SECTION_START]"):
            if current_section:
                render_section(current_section, section_rows)
            
            raw_sec = line.replace("[SECTION_START]", "").strip()
            if raw_sec == "WHERE": current_section = "WHERE was this photo taken?"
            elif raw_sec == "WHEN": current_section = "WHEN was this photo taken?"
            elif raw_sec == "PEOPLE": current_section = "Name the PEOPLE in this photo:"
            else: current_section = raw_sec
            section_rows = []
            
        elif line.startswith("[FIELD]"):
            label, val = line.replace("[FIELD]", "").strip().split(":", 1)
            cells_html = f'<td style="font-weight:bold; padding:8px;">{label.strip()}:</td><td colspan="3" style="padding:8px;">{val.strip()}</td>'
            section_rows.append({'cells': cells_html})
            
        elif line.startswith("[FIELD_LR]"):
            parts = line.replace("[FIELD_LR]", "").split("|")
            if len(parts) == 2:
                l_label, l_val = parts[0].strip().split(":", 1)
                r_label, r_val = parts[1].strip().split(":", 1)
                cells_html = f'<td style="font-weight:bold; padding:8px;">{l_label.strip()}:</td><td style="padding:8px;">{l_val.strip()}</td><td style="font-weight:bold; padding:8px;">{r_label.strip()}:</td><td style="padding:8px;">{r_val.strip()}</td>'
                section_rows.append({'cells': cells_html})
                
        elif line.startswith("[CHECK]"):
            status = "[X]" if "[X]" in line else "☐"
            label = line.replace("[CHECK]", "").replace("[X]", "").replace("[ ]", "").strip()
            checkbox_html = f'{status}<br>{label}'
            if section_rows:
                section_rows[0]['checkbox'] = checkbox_html

        elif line.startswith("[BOX_DESCRIBE]"):
            if current_section:
                render_section(current_section, section_rows)
                current_section = None
                
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_DESCRIBE]", "").strip()
            html += f'<tr><td style="font-weight:bold; padding:8px;">Please DESCRIBE this photo...</td><td colspan="5" style="padding:8px;">{val}</td></tr>'

        elif line.startswith("[BOX_LEARN]"):
            val = line.split(":", 1)[1].strip() if ":" in line else line.replace("[BOX_LEARN]", "").strip()
            html += f'<tr><td style="font-weight:bold; padding:8px;">Is there anything about this photo...</td><td colspan="5" style="padding:8px;">{val}</td></tr>'

        elif line.startswith("[FOOTER]"):
            html += f'<tr><td colspan="6" style="font-style:italic; font-size:0.9em; padding:8px;">{line.replace("[FOOTER]", "").strip()}</td></tr>'

    if current_section:
        render_section(current_section, section_rows)
        
    html += '</table>'
    return html


# Streamlit UI Definition
st.title("OCR Document Digitizer")

# Radio buttons to switch between our two required modes
mode = st.radio("Select Processing Mode:", ["Application Form", "General"])

# Initialize session state variables
if "extraction_result" not in st.session_state:
    st.session_state.extraction_result = None
if "docx_path" not in st.session_state:
    st.session_state.docx_path = None
if "last_image_name" not in st.session_state:
    st.session_state.last_image_name = None
if "last_mode" not in st.session_state:
    st.session_state.last_mode = None

# Single generic file uploader
uploaded_file = st.file_uploader("Upload Image Document", type=["png", "jpg", "jpeg", "tif", "tiff"])

if uploaded_file is not None:
    # Clear state if a new image arrives or the mode is toggled
    if st.session_state.last_image_name != uploaded_file.name or st.session_state.last_mode != mode:
        st.session_state.extraction_result = None
        st.session_state.docx_path = None
        st.session_state.last_image_name = uploaded_file.name
        st.session_state.last_mode = mode

    st.image(uploaded_file, caption="Uploaded Image Preview", use_container_width=True)
    
    if st.button("Run OCR Extraction"):
        # Save uploaded file temporarily for engine to read
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tf:
            tf.write(uploaded_file.getbuffer())
            temp_img_path = tf.name

        try:
            # Encode the image exactly like main.py did so the engine gets a Data URI
            image_uri = encode_image(temp_img_path)

            if mode == "Application Form":
                prompt_text = get_prompt()
                raw_text = run_inference_threaded(engine, image_uri, prompt_text)
                
                out_dir = os.path.dirname(temp_img_path)
                final_path = export_to_docx(raw_text, "Application_Form", output_dir=out_dir)
                
                # Save to session_state so it persists after reloads
                st.session_state.extraction_result = raw_text
                st.session_state.docx_path = final_path
            
            elif mode == "General":
                prompt_text = get_general_prompt()
                raw_text = run_inference_threaded(engine, image_uri, prompt_text)
                
                # Forcibly strip any stubborn HTML tables generated by the VLM back into pure Markdown
                raw_text = markdownify.markdownify(raw_text, heading_style="ATX")
                
                out_dir = os.path.dirname(temp_img_path)
                final_path = os.path.join(out_dir, "General_Digitized.docx")
                pypandoc.convert_text(raw_text, 'docx', format='md', outputfile=final_path)
                
                # Save to session_state
                st.session_state.extraction_result = raw_text
                st.session_state.docx_path = final_path
                
        except Exception as e:
            st.error(f"Error during OCR pipeline: {e}")
        finally:
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)

    # Render results globally from session state (persists through button clicks!)
    if st.session_state.extraction_result is not None:
        raw_text = st.session_state.extraction_result
        final_path = st.session_state.docx_path
        
        if st.session_state.last_mode == "Application Form":
            st.subheader("Tabular Extraction Preview")
            try:
                # RENDER CUSTOM EXACT HTML TABLE
                html_table = parse_tags_to_html(raw_text)
                st.markdown(html_table, unsafe_allow_html=True)
            except Exception as e:
                st.error("Could not parse perfectly styled HTML structure. Showing raw text instead.")
                st.text(raw_text)
                st.exception(e)
            
            with open(final_path, "rb") as f:
                st.download_button(
                    label="Download Application Form (.docx)",
                    data=f,
                    file_name="Application_Form_Digitized.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )
                
        elif st.session_state.last_mode == "General":
            st.subheader("Extracted Markdown Render Preview")
            # Render Markdown cleanly on the UI
            st.markdown(raw_text)
            
            with open(final_path, "rb") as f:
                st.download_button(
                    label="Download General Export (.docx)",
                    data=f,
                    file_name="General_Digitized.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )
