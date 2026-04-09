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
from src.core.nvidia_engine import NvidiaEngine
from src.core.inference import run_ocr_inference
from src.utils.prompts import get_photo_form_prompt, get_health_form_prompt, get_general_prompt, get_general_table_prompt
from src.utils.exporter import export_to_docx
from src.utils.renderer import parse_tags_to_html
from src.utils.formatter import repair_markdown_table
from src.utils.image import encode_image
from src.utils.downloader import check_models, download_models
from src.core.schemas import PhotoFormSchema, HealthFormSchema, GeneralExtractionSchema

# Automatically download pandoc binaries if not found (needed for General Markdown export)
try:
    pypandoc.get_pandoc_version()
except OSError:
    pypandoc.download_pandoc()

# Cache the heavy OCR engine so it only loads once per session
@st.cache_resource
def load_local_engine():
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

def load_nvidia_engine(model_name=None):
    try:
        return NvidiaEngine(model_name=model_name)
    except ValueError as e:
        st.error(f"❌ Configuration Error: {e}")
        return None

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
model_source = st.radio("Select Model Platform:", ["Local GGUF", "NVIDIA API"], horizontal=True)

nvidia_model_choice = None
if model_source == "NVIDIA API":
    nvidia_model_choice = st.radio(
        "Select NVIDIA Model:", 
        ["LLaMA-3.2", "Mistral"], 
        horizontal=True
    )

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

    run_pressed = st.button("🚀 Run OCR Extraction", width="stretch")

    st.divider()

    # --- Persistent Side-by-Side Layout ---
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Original Document")
        st.image(uploaded_file, width="stretch")
        
    with col2:
        st.subheader("Extraction Result")
        
        if run_pressed:
            # Clear previous results to prevent showing stale download button during processing
            st.session_state.extraction_result = None
            st.session_state.docx_path = None
            
            print(f"\n[DEBUG] Starting extraction for: {uploaded_file.name}")
            print(f"[DEBUG] Model Source: {model_source} | Nvidia Model: {nvidia_model_choice} | Mode: {mode}")
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tf:
                tf.write(uploaded_file.getbuffer())
                temp_img_path = tf.name
            print(f"[DEBUG] Created temporary image at: {temp_img_path}")

            try:
                # 1. Initialize Engine based on choice (Lazy Load)
                if model_source == "Local GGUF":
                    print("[DEBUG] Loading Local OCREngine...")
                    engine = load_local_engine()
                else:
                    print("[DEBUG] Initializing NVIDIA Engine (API)...")
                    model_mapping = {
                        "Mistral": "mistralai/mistral-large-3-675b-instruct-2512",
                        "LLaMA-3.2": "meta/llama-3.2-90b-vision-instruct",
                    }
                    # For other models like Llama-4-Scout, nvidia_model_name will be None, correctly falling back to the environment variable.
                    nvidia_model_name = model_mapping.get(nvidia_model_choice)
                    engine = load_nvidia_engine(nvidia_model_name)

                if engine is None:
                    print("[DEBUG] FAILED: Engine initialization returned None.")
                    st.stop()
                print("[DEBUG] Engine initialized successfully.")

                print("[DEBUG] Encoding image to base64...")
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
                
                print(f"[DEBUG] Prompt text retrieved (Length: {len(prompt_text)})")
                
                print("[DEBUG] Starting inference...")
                start_time = time.time()
                
                # Using a standard spinner instead of the complex thread for better reliability in UI rendering
                with st.spinner("⏳ Model is processing image..."):
                    raw_text = run_ocr_inference(engine, image_uri, prompt_text, schema_model=schema_model)
                
                elapsed = time.time() - start_time
                print(f"[DEBUG] Raw response start: {raw_text[:200]}...")
                
                if not raw_text or len(raw_text.strip()) < 10:
                    print("[DEBUG] FAILED: Empty response.")
                    st.error("❌ The model returned an empty response.")
                    st.stop()

                if mode in ["General", "General Table"]:
                    import json
                    try:
                        start = raw_text.find('{')
                        end = raw_text.rfind('}')
                        if start != -1 and end != -1 and end >= start:
                            clean_text = raw_text[start:end+1]
                            parsed = json.loads(clean_text)
                            raw_text = parsed.get("markdown_content", raw_text)
                    except Exception:
                        pass
                        
                    raw_text = markdownify.markdownify(raw_text, heading_style="ATX")
                    raw_text = repair_markdown_table(raw_text)
                
                print("[DEBUG] Exporting to .docx...")
                final_path = export_to_docx(raw_text, uploaded_file.name, mode=mode)
                
                # UPDATE SESSION STATE AT THE END TO TRIGGER RE-RENDER
                st.session_state.extraction_result = raw_text
                st.session_state.docx_path = str(final_path)
                print(f"[DEBUG] Process complete. Result stored in session state.")
                
                # Force a rerun to ensure the columns refresh with the new session state
                st.rerun()
                    
            except Exception as e:
                print(f"[DEBUG] CRITICAL ERROR during processing: {str(e)}")
                st.error(f"Error: {e}")
            finally:
                if os.path.exists(temp_img_path):
                    os.remove(temp_img_path)
                    print(f"[DEBUG] Cleaned up temporary image: {temp_img_path}")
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
            if final_path and os.path.exists(final_path):
                download_name = f"{uploaded_file.name.split('.')[0]}-Output.docx"
                with open(final_path, "rb") as f:
                    st.download_button(
                        label=f"📥 Download {mode} Result (.docx)",
                        data=f,
                        file_name=download_name,
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        width="stretch"
                    )
            else:
                st.warning("⚠️ Word document could not be generated due to formatting issues in the model response.")
        else:
            st.info("Click 'Run OCR Extraction' to generate results.")
