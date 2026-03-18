
## Project Structure
```text
olmOCR_Model/
├── src/                      # Source Code
│   ├── core/
│   │   ├── engine.py         # Model loading & HF Downloads
│   │   └── inference.py      # OCR Logic & Prompts
│   ├── utils/
│   │   ├── image.py          # Image Encoding
│   │   └── tracking.py       # Performance Tracking
│   └── main.py               # Main Entry Point
├── data/                     # Project Data
│   ├── input/                # Place images here
│   ├── output/               # Results saved here
│   └── showcase/             # Examples gallery
├── models/                   # GGUF Model weights (~6GB)
├── requirements.txt          # Python dependencies
└── README.md                 # Documentation
```

## Installation

1. Create and activate a Python virtual environment.
2. Install the CPU-optimized version of `llama-cpp-python`:
```bash
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```
3. Install other requirements:
```bash
pip install -r requirements.txt
```

## Usage

Place your input images in `data/input/` and run the script:

```bash
python src/main.py data/input/your-image.jpg
```

### Output
The system will automatically generate a professionally formatted result file in the `data/output/` directory:
- **`<your-image>-Output.docx`**: A professional Microsoft Word document (specifically optimized for structured **Health Intake Forms**).
