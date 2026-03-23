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

from src.core.engine import OCREngine
from src.core.inference import run_ocr_inference
from src.utils.prompts import get_photo_form_prompt, get_health_form_prompt, get_general_prompt, get_general_table_prompt
from src.utils.exporter import export_to_docx
from src.utils.renderer import parse_tags_to_html
from src.utils.formatter import repair_markdown_table
from src.utils.image import encode_image
from src.utils.downloader import check_models, download_models

# Automatically download pandoc binaries if not found (needed for General Markdown export)
try:
    pypandoc.get_pandoc_version()
except OSError:
    pypandoc.download_pandoc()

# Cache the heavy OCR engine so it only loads once per session
@st.cache_resource
def load_engine():
    # 1. Check if models are missing
    exists, missing = check_models("models")
    if not exists:
        st.warning(f"⚠️ Required models are missing: {', '.join(missing)}")
        with st.status("📥 Downloading heavy OCR models... (This may take a minute)", expanded=True) as status:
            st.write("Fetching weights from Hugging Face Hub...")
            download_models("models")
            status.update(label="✅ Download Complete!", state="complete", expanded=False)
            st.rerun()

    msg = st.empty()
    msg.info("Initializing Heavy OCR Backend... (This happens only once)")
    engine = OCREngine(models_dir="models")
    msg.empty()
    return engine

engine = load_engine()

# --- Threaded Live Timer Execution ---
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
    
    if error_container:
        raise error_container[0]
        
    return result_container[0]



# Streamlit UI
st.set_page_config(layout="wide")
st.title("🏥 Multi-Form OCR Digitizer")
# --- UI Control Section at Top ---
mode = st.radio("Select Processing mode:", ["Photo_Form", "Health_Form", "General", "General Table"], horizontal=True)

uploaded_file = st.file_uploader("Upload Document Image", type=["png", "jpg", "jpeg", "tif", "tiff"])

if "extraction_result" not in st.session_state:
    st.session_state.extraction_result = None
if "docx_path" not in st.session_state:
    st.session_state.docx_path = None
if "last_image_name" not in st.session_state:
    st.session_state.last_image_name = None
if "last_mode" not in st.session_state:
    st.session_state.last_mode = None

if uploaded_file is not None:
    if st.session_state.last_image_name != uploaded_file.name or st.session_state.last_mode != mode:
        st.session_state.extraction_result = None
        st.session_state.docx_path = None
        st.session_state.last_image_name = uploaded_file.name
        st.session_state.last_mode = mode

    st.divider()

    run_pressed = st.button("🚀 Run OCR Extraction", use_container_width=True)

    st.divider()

    # --- Persistent Side-by-Side Layout ---
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Original Document")
        st.image(uploaded_file, use_container_width=True)
        
    with col2:
        st.subheader("Extraction Result")
        
        if run_pressed:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tf:
                tf.write(uploaded_file.getbuffer())
                temp_img_path = tf.name

            try:
                image_uri = encode_image(temp_img_path)
                
                if mode == "Photo_Form":
                    prompt_text = get_photo_form_prompt()
                elif mode == "Health_Form":
                    prompt_text = get_health_form_prompt()
                elif mode == "General Table":
                    prompt_text = get_general_table_prompt()
                else:
                    prompt_text = get_general_prompt()
                
                # The timer/spinner will appear here in col2
                raw_text = run_inference_threaded(engine, image_uri, prompt_text)
                
                if mode in ["General", "General Table"]:
                    raw_text = markdownify.markdownify(raw_text, heading_style="ATX")
                    raw_text = repair_markdown_table(raw_text)
                
                final_path = export_to_docx(raw_text, uploaded_file.name, mode=mode)
                
                st.session_state.extraction_result = raw_text
                st.session_state.docx_path = final_path
                    
            except Exception as e:
                st.error(f"Error: {e}")
            finally:
                if os.path.exists(temp_img_path):
                    os.remove(temp_img_path)
        if st.session_state.extraction_result is not None:
            raw_text = st.session_state.extraction_result
            final_path = st.session_state.docx_path
            
            tab1, tab2 = st.tabs(["📄 Doc Preview", "⌨️ Raw Output"])
            
            with tab1:
                if mode in ["General", "General Table"]:
                    st.markdown(raw_text)
                else:
                    html_table = parse_tags_to_html(raw_text, mode=mode)
                    st.markdown(html_table, unsafe_allow_html=True)
            
            with tab2:
                st.text_area("OCR Raw Generated Output", value=raw_text, height=600)
            
            # Download button placed at bottom of result column
            download_name = f"{uploaded_file.name.split('.')[0]}-Output.docx"
            with open(final_path, "rb") as f:
                st.download_button(
                    label=f"📥 Download {mode} Result (.docx)",
                    data=f,
                    file_name=download_name,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )
        else:
            st.info("Click 'Run OCR Extraction' to generate results.")
