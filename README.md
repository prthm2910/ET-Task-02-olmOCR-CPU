
## Project Structure
```text
olmOCR_Model/
├── client/                     # Streamlit Frontend
│   └── app.py                  # Main UI App
├── src/                        # Core Engine & Processing
│   ├── core/
│   │   ├── engine.py           # Model Loading & Timing
│   │   └── inference.py        # OCR Generation
│   ├── utils/
│   │   ├── exporter.py         # Unified .docx Export
│   │   ├── renderer.py         # Premium HTML/UI Rendering
│   │   ├── formatter.py        # Table Repair Utility
│   │   ├── prompts.py          # Specialized OCR Prompts
│   │   ├── downloader.py       # Automated HF Model Fetching
│   │   ├── image.py            # Encoding & Pre-processing
│   │   └── tracking.py         # Resource & Time Monitoring
│   └── main.py                 # Multi-mode CLI Tool
├── data/                       # Project Data (Organized by Mode)
│   ├── input/                  # Input Images
│   │   ├── Photo_Form/         # Photo-focused intake
│   │   ├── Health_Form/        # Tabular Health forms
│   │   └── General/            # Raw text/Markdown
│   ├── output/                 # Results categorized by Mode
│   │   ├── Photo_Form/
│   │   ├── Health_Form/
│   │   └── General/
│   └── showcase/               # Example gallery
├── models/                     # GGUF Model weights (~6GB)
├── requirements.txt            # Python dependencies
└── README.md                 # Documentation
```

## Installation

1. Create and activate a Python virtual environment.
2. Install the CPU-optimized version of `llama-cpp-python`:
```bash
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```
3. Install other requirements (including `pypandoc` and `markdownify`):
```bash
pip install -r requirements.txt
```

## Usage

### 🚀 Interactive Web App (Recommended)
Launch the premium side-by-side digitization tool:
```bash
streamlit run client/app.py
```

### 💻 Command Line Interface (CLI)
Process individual images from the terminal:
```bash
python src/main.py data/input/General/table-handwritten.jpg --mode General
```

### Modes
- **Photo_Form**: Digitizes photo-intake forms (Where, When, People, Description).
- **Health_Form**: Digitizes tabular health intake forms including `Referred By`.
- **General**: Extracts raw text/tables strictly into Markdown format.

## Output
All results are automatically saved in the corresponding `data/output/{mode}/` directory:
- **`{input-name}-Output.docx`**: A professionally formatted Microsoft Word document tailored to the selected mode.
