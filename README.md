# TXON_03 — Image Description & OCR Reader App

**TXON Internship · Level-01 (Beginner) · Week 3**

A Streamlit web app that reads the text out of an image (OCR) and writes a
plain-text description of what the image shows.

## What it does

1. **Upload** a JPG or PNG image and see a preview.
2. **Extract visible text** with OCR — Tesseract by default, with an
   optional EasyOCR path when EasyOCR is installed. The app always labels
   which engine produced the text.
3. **Generate a description** — with OpenAI vision (`gpt-4o-mini`) when
   `OPENAI_API_KEY` is set, otherwise a real description built from the
   OCR text plus measured image facts (dimensions, orientation, colour
   mode, top 3 dominant colours).
4. **Download** the extracted text as a `.txt` file.
5. Handles the **no-text-found** case gracefully:
   > "No readable text found in this image."

## Tech stack

- Python 3.10+
- [Streamlit](https://streamlit.io/) — web UI
- [Pillow](https://python-pillow.org/) — image loading, dominant colours
- [pytesseract](https://github.com/madmaze/pytesseract) — Tesseract OCR wrapper
- [requests](https://requests.readthedocs.io/) — OpenAI API calls
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) — optional OCR engine
- Tesseract OCR engine (system binary, see below)

## Setup

```bash
git clone <repo-url>
cd TXON_03
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Install the Tesseract system binary (required for OCR)

`pytesseract` is only a wrapper — it needs the Tesseract program itself.
Pick your OS:

| OS | Command |
|---|---|
| **Windows** | `winget install UB-Mannheim.TesseractOCR` — or download the installer from https://github.com/UB-Mannheim/tesseract/wiki (make sure "Add to PATH" is ticked) |
| **macOS** | `brew install tesseract` |
| **Linux (Debian/Ubuntu)** | `sudo apt install tesseract-ocr` |

Verify with `tesseract --version`. If the binary is missing, the app
shows a clear error message with these install steps instead of crashing.

### Optional: OpenAI vision descriptions

```bash
cp .env.example .env
# then put your key in .env:  OPENAI_API_KEY=sk-...
```

Without a key the app still works — descriptions are built from the OCR
text and the image's measured properties, and the UI says so.

### Optional: EasyOCR

```bash
pip install easyocr
```

EasyOCR is heavy (large download, and it downloads detection/recognition
models on first use). It is listed as commented-out in
`requirements.txt` for that reason. When installed, it appears as a
second engine choice in the sidebar.

## How to run

```bash
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## How to use

1. Click **Browse files** and upload a JPG or PNG (or use the included
   `sample_image.png` — generate it first with `python make_sample.py`).
2. Pick the OCR engine in the sidebar (Tesseract, or EasyOCR if installed).
3. Read the extracted text and the description side by side.
4. Click **Download extracted text (.txt)** to save the OCR output.

## Project structure

```
TXON_03/
├── app.py              # Streamlit app: upload, OCR, description, download
├── make_sample.py      # Generates sample_image.png (Pillow poster)
├── sample_image.png    # Demo poster: "ARIA — AI Voice Receptionist"
├── requirements.txt    # streamlit, pillow, pytesseract, requests
├── .env.example        # OPENAI_API_KEY template (no real value)
├── .gitignore
├── LICENSE             # MIT
└── README.md
```

## Limitations (honest)

- **OCR accuracy depends on image quality.** Blurry, low-contrast, skewed
  or handwritten text reads poorly; clean, high-contrast printed text
  reads best. Tesseract works best on English printed text.
- **The vision description needs an API key.** Without `OPENAI_API_KEY`
  the description is factual (size, orientation, colours, OCR text) but
  cannot describe objects, people or scenes the way a vision model can.
- **EasyOCR is heavy and optional.** It is a large install and downloads
  models on first run; Tesseract is the recommended default.
- **No image is ever uploaded anywhere** unless the OpenAI path is used —
  in that case the image is sent to OpenAI's API for the description.

## Tested

- `python -m py_compile app.py make_sample.py` — passes.
- `python make_sample.py` — generates `sample_image.png` (900×540).
- Core functions (`extract_text`, `build_facts_description`,
  `describe_image`, `get_dominant_colors`) run directly on the sample
  image and return real results (see test output below).
- Streamlit app smoke-tested with
  `streamlit run app.py --server.headless true` — serves HTTP 200 on
  `localhost:8501`.
- **Note:** Tesseract was *not* installed in the test environment, so the
  live OCR path could not be exercised there; the app's missing-binary
  error path was tested instead and returns the install instructions.
  Install Tesseract (see above) and re-run to test OCR end to end.

### Test results (this environment)

Sample image facts: 900×540 px, RGB, dominant colours
`#111827` (dark navy), `#4e83a1` (muted blue), `#1a2434` (dark blue-grey).

Facts-based description (no API key, no Tesseract):

> "This is a landscape image measuring 900 x 540 pixels (colour mode:
> RGB). The dominant colours are #111827, #4e83a1, #1a2434. No readable
> text was detected in this image, so the description is based on its
> size, orientation and colours only."

With OCR text supplied (simulating a successful OCR run), the same
function instead produces:

> "This is a landscape image measuring 900 x 540 pixels (colour mode:
> RGB). The dominant colours are #111827, #4e83a1, #1a2434. The image
> contains readable text, starting with: "ARIA". The full extracted
> text is shown in the OCR panel — the description above is based on it
> and on the image's measured properties."

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Hamid Raza.
