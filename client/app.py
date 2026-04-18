import pandas as pd
import pypandoc
import markdownify

import tempfile
import threading
import json
import time
import os
import sys
import logging
import concurrent.futures
from datetime import datetime

import streamlit as st
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

# Ensure the root directory is in the path to import src modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.engine import OCREngine
from src.core.nvidia_engine import NvidiaEngine
from src.core.inference import run_ocr_inference
from src.utils.prompts import get_photo_form_prompt, get_health_form_prompt, get_general_prompt, get_general_table_prompt
from src.utils.exporter import export_to_docx, export_batch_to_docx
from src.utils.tag_parser import extract_json
from src.utils.renderer import parse_tags_to_html
from src.utils.formatter import repair_markdown_table
from src.utils.image import encode_image
from src.utils.downloader import check_models, download_models
from src.core.schemas import PhotoFormSchema, HealthFormSchema, GeneralExtractionSchema
from src.utils.logger import setup_logger

# Initialize global logging configuration
setup_logger()
logger = logging.getLogger(__name__)

# --- Hardcoded Batch Configuration ---
MAX_BATCH_FILES = 10
MAX_FILE_SIZE_MB = 10
MAX_CONCURRENT_RPM = 35

# Automatically download pandoc binaries if not found
try:
    pypandoc.get_pandoc_version()
except OSError:
    pypandoc.download_pandoc()

# Cache the heavy OCR engine
@st.cache_resource
def load_local_engine():
    exists, missing = check_models("models")
    if not exists:
        st.warning(f"⚠️ Required models are missing: {', '.join(missing)}")
        with st.status("📥 Downloading heavy OCR models...", expanded=True) as status:
            download_models("models")
            status.update(label="✅ Download Complete!", state="complete", expanded=False)
            st.rerun()

    engine = OCREngine(models_dir="models")
    return engine

def load_nvidia_engine(model_name=None):
    try:
        return NvidiaEngine(model_name=model_name)
    except ValueError as e:
        st.error(f"❌ Configuration Error: {e}")
        return None

# --- Global Semaphore for Rate Limiting ---
api_semaphore = threading.Semaphore(MAX_CONCURRENT_RPM)
local_semaphore = threading.Semaphore(1) # Sequential for Local

def process_single_image(engine, uploaded_file, mode, model_source, nvidia_model_choice, file_index):
    """Worker function for concurrent processing."""
    semaphore = api_semaphore if model_source == "NVIDIA API" else local_semaphore
    
    with semaphore:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tf:
            tf.write(uploaded_file.getbuffer())
            temp_img_path = tf.name

        try:
            image_uri = encode_image(temp_img_path)
            
            prompt_map = {
                "Photo_Form": get_photo_form_prompt,
                "Health_Form": get_health_form_prompt,
                "General Table": get_general_table_prompt,
                "General": get_general_prompt
            }
            prompt_text = prompt_map.get(mode, get_general_prompt)()
            
            schema_map = {
                "Photo_Form": PhotoFormSchema,
                "Health_Form": HealthFormSchema,
                "General Table": GeneralExtractionSchema,
                "General": GeneralExtractionSchema
            }
            schema_model = schema_map.get(mode)
            
            raw_text = run_ocr_inference(engine, image_uri, prompt_text, schema_model=schema_model)
            
            if not raw_text or len(raw_text.strip()) < 10:
                return {"error": "Empty response from model", "filename": uploaded_file.name, "index": file_index}

            if mode in ["General", "General Table"]:
                try:
                    clean_text = extract_json(raw_text)
                    parsed = json.loads(clean_text)
                    raw_text = parsed.get("markdown_content", raw_text)
                except Exception:
                    pass
                    
                raw_text = repair_markdown_table(raw_text)
            
            return {
                "index": file_index,
                "filename": uploaded_file.name,
                "result": raw_text,
                "success": True
            }
                
        except Exception as e:
            return {"error": str(e), "filename": uploaded_file.name, "index": file_index}
        finally:
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)

# Streamlit UI
st.set_page_config(layout="wide", page_title="olmOCR Multi-Document Digitizer")
st.title("🏥 Multi-Form OCR Digitizer")

# --- UI Control Section ---
model_source = st.radio("Select Model Platform:", ["Local GGUF", "NVIDIA API"], horizontal=True)

nvidia_model_choice = None
if model_source == "NVIDIA API":
    nvidia_model_choice = st.radio("Select NVIDIA Model:", ["LLaMA-3.2", "Mistral"], horizontal=True)

mode = st.radio("Select Processing mode:", ["Photo_Form", "Health_Form", "General", "General Table"], horizontal=True)

# Multiple file upload
uploaded_files = st.file_uploader(
    f"Upload Document Images (Max {MAX_BATCH_FILES} files, {MAX_FILE_SIZE_MB}MB each)", 
    type=["png", "jpg", "jpeg", "tif", "tiff"],
    accept_multiple_files=True
)

# Initialize session state using index-based keys for robustness
if "batch_results" not in st.session_state:
    st.session_state.batch_results = {}
if "last_mode" not in st.session_state:
    st.session_state.last_mode = mode
if "last_files_id" not in st.session_state:
    st.session_state.last_files_id = []
if "batch_docx_path" not in st.session_state:
    st.session_state.batch_docx_path = None
if "batch_filename" not in st.session_state:
    st.session_state.batch_filename = None
if "processing_active" not in st.session_state:
    st.session_state.processing_active = False

# Robust Reset Logic: 
current_files_id = [(f.name, f.size) for f in uploaded_files] if uploaded_files else []

# If mode changes, clear results but KEEP files
if st.session_state.last_mode != mode:
    st.session_state.batch_results = {}
    st.session_state.batch_docx_path = None
    st.session_state.batch_filename = None
    st.session_state.last_mode = mode
    # We DON'T clear processing_active if we're just resetting mode, but usually it's False here anyway

# If the ACTUAL files change (upload/remove), clear everything
if st.session_state.last_files_id != current_files_id:
    st.session_state.batch_results = {}
    st.session_state.batch_docx_path = None
    st.session_state.batch_filename = None
    st.session_state.last_files_id = current_files_id
    st.session_state.processing_active = False

if uploaded_files:
    # Batch Validation
    valid_batch = True
    if len(uploaded_files) > MAX_BATCH_FILES:
        st.error(f"❌ Batch too large! Maximum allowed is {MAX_BATCH_FILES} files. You uploaded {len(uploaded_files)}.")
        valid_batch = False
    
    oversized_files = [f.name for f in uploaded_files if f.size > MAX_FILE_SIZE_MB * 1024 * 1024]
    if oversized_files:
        st.error(f"❌ File(s) too large! Limit is {MAX_FILE_SIZE_MB}MB. Oversized: {', '.join(oversized_files)}")
        valid_batch = False

    if valid_batch:
        st.divider()
        
        # --- Scrollable File List Preview ---
        st.write(f"📂 **Files in Batch ({len(uploaded_files)}):**")
        # Fixed height scrollable area for file names
        with st.container(height=150, border=True):
            for i, f in enumerate(uploaded_files):
                st.text(f"{i+1}. {f.name} ({(f.size/1024):.1f} KB)")

        # Only show the button if not currently processing
        if not st.session_state.processing_active:
            if st.button("🚀 Run Batch OCR Extraction", use_container_width=True):
                st.session_state.processing_active = True
                # Initialize statuses by index
                st.session_state.batch_results = {i: {"status": "Pending", "name": f.name} for i, f in enumerate(uploaded_files)}
                st.rerun()
        
        # --- Execution Block ---
        if st.session_state.processing_active and not all(res.get("status") in ["Complete", "Error"] for res in st.session_state.batch_results.values()):
            # Load engine
            if model_source == "Local GGUF":
                engine = load_local_engine()
            else:
                model_mapping = {
                    "Mistral": "mistralai/mistral-large-3-675b-instruct-2512",
                    "LLaMA-3.2": "meta/llama-3.2-90b-vision-instruct",
                }
                engine = load_nvidia_engine(model_mapping.get(nvidia_model_choice))

            if engine:
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_CONCURRENT_RPM) as executor:
                    # Submit all tasks with their index
                    future_to_index = {
                        executor.submit(process_single_image, engine, f, mode, model_source, nvidia_model_choice, i): i 
                        for i, f in enumerate(uploaded_files) if st.session_state.batch_results.get(i, {}).get("status") == "Pending"
                    }
                    
                    completed_count = 0
                    total_count = len(future_to_index)
                    
                    for future in concurrent.futures.as_completed(future_to_index):
                        res = future.result()
                        idx = res["index"]
                        if "success" in res:
                            st.session_state.batch_results[idx] = {
                                "status": "Complete",
                                "result": res["result"],
                                "name": res["filename"]
                            }
                        else:
                            st.session_state.batch_results[idx] = {
                                "status": "Error",
                                "error": res["error"],
                                "name": res["filename"]
                            }
                        
                        completed_count += 1
                        progress_bar.progress(completed_count / total_count)
                        status_text.text(f"Processing: {completed_count}/{total_count} files complete...")

                # After batch completion, generate unified DOCX
                batch_data = []
                for i, f in enumerate(uploaded_files):
                    res = st.session_state.batch_results.get(i, {})
                    if res.get("status") == "Complete":
                        batch_data.append((res["result"], f.name))
                
                if batch_data:
                    st.session_state.batch_docx_path = str(export_batch_to_docx(batch_data, mode))
                    st.session_state.batch_filename = f"Batch_OCR_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
                
                st.session_state.processing_active = False
                st.rerun()

        # --- Render Results in Vertical Scroll Fashion ---
        for i, uploaded_file in enumerate(uploaded_files):
            fname = uploaded_file.name
            res_data = st.session_state.batch_results.get(i, {"status": "Waiting"})
            
            with st.container():
                st.subheader(f"📄 [{i+1}] {fname}")
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.image(uploaded_file, use_container_width=True)
                
                with col2:
                    status = res_data["status"]
                    if status == "Waiting":
                        st.info("⌛ Waiting to start...")
                    elif status == "Pending":
                        st.warning("⏳ In Queue / Processing...")
                    elif status == "Error":
                        st.error(f"❌ Error: {res_data['error']}")
                    elif status == "Complete":
                        raw_text = res_data["result"]
                        # Use unique key per index to prevent Streamlit widget collisions
                        tab1, tab2 = st.tabs(["📄 Preview", "⌨️ Raw"])
                        with tab1:
                            if mode in ["General", "General Table"]:
                                st.markdown(raw_text)
                            else:
                                html_table = parse_tags_to_html(raw_text, mode=mode)
                                st.markdown(html_table, unsafe_allow_html=True)
                        with tab2:
                            st.text_area(f"Raw Output - {fname}", value=raw_text, height=400, key=f"raw_{i}_{fname}")
            st.divider()

        # Batch Download Button at the bottom
        if st.session_state.batch_docx_path and os.path.exists(st.session_state.batch_docx_path):
            with st.container():
                st.success("✅ Batch processing complete!")
                with open(st.session_state.batch_docx_path, "rb") as f:
                    st.download_button(
                        label=f"📥 Download COMPLETE BATCH Result ({len(uploaded_files)} Files)",
                        data=f,
                        file_name=st.session_state.batch_filename,
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True,
                        type="primary"
                    )
else:
    st.info("Upload document images to begin batch processing.")
