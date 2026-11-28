"""
TXON_03 — Image Description & OCR Reader App
Level-01 (Beginner), Week 3 — TXON Internship Task

A Streamlit web app that:
  1. Lets the user upload an image (JPG / PNG).
  2. Extracts the visible text with OCR (pytesseract by default,
     EasyOCR as an optional engine when it is installed).
  3. Generates a plain-text description of the image — with the
     OpenAI vision model (gpt-4o-mini) when OPENAI_API_KEY is set,
     otherwise from the OCR text plus real image facts
     (dimensions, colour mode, dominant colours).

Run with:  streamlit run app.py
"""

import base64
import os
from collections import Counter
from io import BytesIO

import requests
from PIL import Image, ImageOps

# ---------------------------------------------------------------------------
# OCR engines
# ---------------------------------------------------------------------------

TESSERACT_INSTALL_HELP = (
    "Tesseract OCR is not installed on this system.\n\n"
    "Install it first, then restart the app:\n"
    "  Windows:  winget install UB-Mannheim.TesseractOCR\n"
    "            (or download the installer from "
    "https://github.com/UB-Mannheim/tesseract/wiki)\n"
    "  macOS:    brew install tesseract\n"
    "  Linux:    sudo apt install tesseract-ocr\n\n"
    "Then install the Python wrapper:  pip install pytesseract"
)


def extract_text_pytesseract(image: Image.Image) -> tuple[str, str]:
    """Extract text with Tesseract (via pytesseract).

    Returns (text, engine_label). Raises RuntimeError with install
    instructions when the Tesseract binary is missing.
    """
    import pytesseract
    from pytesseract import TesseractNotFoundError

    try:
        text = pytesseract.image_to_string(image)
    except TesseractNotFoundError as exc:
        raise RuntimeError(TESSERACT_INSTALL_HELP) from exc
    return text.strip(), "Tesseract (pytesseract)"


def extract_text_easyocr(image: Image.Image) -> tuple[str, str]:
    """Extract text with EasyOCR — only used when it is installed.

    Returns (text, engine_label). Raises ImportError when EasyOCR
    is not installed (callers should check first with
    ``easyocr_available()``).
    """
    import easyocr  # heavy optional dependency (~100 MB+ of models)
    import numpy as np

    reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    result = reader.readtext(np.array(image.convert("RGB")), detail=0)
    return "\n".join(result).strip(), "EasyOCR"


def easyocr_available() -> bool:
    """True when the optional EasyOCR package can be imported."""
    try:
        import easyocr  # noqa: F401
    except ImportError:
        return False
    return True


def extract_text(image: Image.Image, engine: str = "tesseract") -> tuple[str, str]:
    """Run the requested OCR engine on an image.

    ``engine`` is "tesseract" or "easyocr". Falls back to Tesseract
    with a clear error if EasyOCR was requested but is not installed.
    Returns (text, engine_label).
    """
    if engine == "easyocr":
        if not easyocr_available():
            raise ImportError(
                "EasyOCR is not installed. Install it with "
                "`pip install easyocr` (large download, first run also "
                "downloads detection/recognition models), or use Tesseract."
            )
        return extract_text_easyocr(image)
    return extract_text_pytesseract(image)


# ---------------------------------------------------------------------------
# Image facts — used for the no-API-key description
# ---------------------------------------------------------------------------

def get_dominant_colors(image: Image.Image, n: int = 3) -> list[tuple[int, int, int]]:
    """Return the top ``n`` dominant colours as (R, G, B) tuples.

    The image is downscaled and quantised first so this stays fast
    even on large photos.
    """
    small = image.convert("RGB").copy()
    small.thumbnail((150, 150))  # downscale: speed over precision
    quantised = small.quantize(colors=8)  # 8-colour palette
    palette = quantised.getpalette()
    counts = sorted(quantised.getcolors(), reverse=True)  # (count, index)
    colours = []
    for _count, index in counts[:n]:
        r, g, b = palette[index * 3 : index * 3 + 3]
        colours.append((r, g, b))
    return colours


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    """(R, G, B) -> '#rrggbb'."""
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def image_facts(image: Image.Image) -> dict:
    """Collect the measurable facts we know about an image."""
    return {
        "width": image.width,
        "height": image.height,
        "mode": image.mode,
        "format": image.format or "unknown",
        "dominant_colors": get_dominant_colors(image),
    }


def build_facts_description(image: Image.Image, ocr_text: str = "") -> str:
    """Build a real description from OCR text + measured image facts.

    This is the fallback used when no OpenAI API key is configured.
    It never invents content — every sentence comes from the image
    itself or from the text OCR actually found in it.
    """
    facts = image_facts(image)
    width, height = facts["width"], facts["height"]
    orientation = (
        "landscape" if width > height else "portrait" if height > width else "square"
    )
    colours = ", ".join(rgb_to_hex(c) for c in facts["dominant_colors"])

    lines = [
        f"This is a {orientation} image measuring {width} x {height} pixels "
        f"(colour mode: {facts['mode']}).",
        f"The dominant colours are {colours}.",
    ]
    if ocr_text:
        # Quote the first readable line so the description stays grounded.
        first_line = next((ln for ln in ocr_text.splitlines() if ln.strip()), "")
        lines.append(f'The image contains readable text, starting with: "{first_line}".')
        lines.append(
            "The full extracted text is shown in the OCR panel — "
            "the description above is based on it and on the image's "
            "measured properties."
        )
    else:
        lines.append(
            "No readable text was detected in this image, so the "
            "description is based on its size, orientation and colours only."
        )
    return " ".join(lines)


# ---------------------------------------------------------------------------
# OpenAI vision description (only when a key is configured)
# ---------------------------------------------------------------------------

def describe_with_openai(image: Image.Image, ocr_text: str = "") -> str:
    """Ask gpt-4o-mini (vision) to describe the image.

    Requires the OPENAI_API_KEY environment variable. Raises
    RuntimeError with a clear message when it is missing, and
    requests exceptions propagate on API/network errors.
    """
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to a .env file "
            "(see .env.example) or export it before running the app."
        )

    buffered = BytesIO()
    image.convert("RGB").save(buffered, format="JPEG")
    image_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

    prompt = (
        "Describe this image in 3-5 plain sentences: what it shows, "
        "its layout and colours, and what any visible text says."
    )
    if ocr_text:
        prompt += f"\nOCR also found this text in the image:\n{ocr_text}"

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "gpt-4o-mini",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                }
            ],
            "max_tokens": 300,
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


def describe_image(image: Image.Image, ocr_text: str = "") -> tuple[str, str]:
    """Generate the image description and say how it was produced.

    Returns (description, source_label). Uses OpenAI vision when an
    API key is configured, otherwise the facts-based description.
    """
    if os.environ.get("OPENAI_API_KEY", "").strip():
        try:
            return describe_with_openai(image, ocr_text), "OpenAI vision (gpt-4o-mini)"
        except Exception as exc:  # API/network failure: fall back honestly
            fallback = build_facts_description(image, ocr_text)
            return (
                f"{fallback}\n\n(Note: OpenAI vision failed ({exc}), "
                "so this description was built from the image's measured "
                "properties instead.)",
                "Image facts (OpenAI vision failed)",
            )
    return build_facts_description(image, ocr_text), "Image facts (no API key)"


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------

NO_TEXT_MESSAGE = "No readable text found in this image."


def main() -> None:
    """Streamlit app entry point."""
    import streamlit as st

    st.set_page_config(page_title="Image Description & OCR Reader", page_icon="🖼️")
    st.title("🖼️ Image Description & OCR Reader")
    st.write(
        "Upload an image to extract its visible text (OCR) and get a "
        "plain-text description of what it shows."
    )

    # --- Sidebar: options -----------------------------------------------
    st.sidebar.header("Options")
    engines = ["tesseract"]
    if easyocr_available():
        engines.append("easyocr")
    engine = st.sidebar.selectbox(
        "OCR engine",
        engines,
        help="EasyOCR appears here only when it is installed "
        "(it is a large, optional dependency).",
    )
    if not easyocr_available():
        st.sidebar.info(
            "EasyOCR is not installed — Tesseract is the available engine. "
            "Install EasyOCR with `pip install easyocr` to enable it."
        )
    run_ocr = st.sidebar.checkbox("Extract text (OCR)", value=True)
    run_description = st.sidebar.checkbox("Generate description", value=True)

    # --- Upload ----------------------------------------------------------
    uploaded = st.file_uploader(
        "Upload an image", type=["jpg", "jpeg", "png"]
    )
    if uploaded is None:
        st.info(
            "👆 Upload a JPG or PNG image to begin — or try the included "
            "`sample_image.png`."
        )
        return

    image = ImageOps.exif_transpose(Image.open(uploaded))
    st.subheader("Preview")
    st.image(image, caption=uploaded.name, use_container_width=True)

    facts = image_facts(image)
    st.caption(
        f"{facts['width']} × {facts['height']} px · mode {facts['mode']} · "
        "dominant colours: "
        + ", ".join(rgb_to_hex(c) for c in facts["dominant_colors"])
    )

    # --- Results: OCR text and description side by side ------------------
    ocr_text, engine_label = "", ""
    description, description_source = "", ""

    if run_ocr:
        with st.spinner(f"Reading text with {engine}…"):
            try:
                ocr_text, engine_label = extract_text(image, engine)
            except RuntimeError as exc:  # e.g. Tesseract binary missing
                st.error(str(exc))
                return
            except ImportError as exc:  # EasyOCR not installed
                st.error(str(exc))
                return
            except Exception as exc:  # any other OCR failure
                st.error(f"OCR failed: {exc}")
                return

    if run_description:
        with st.spinner("Generating description…"):
            description, description_source = describe_image(image, ocr_text)

    col_ocr, col_desc = st.columns(2)
    with col_ocr:
        st.subheader("📝 Extracted Text (OCR)")
        if run_ocr:
            st.caption(f"Engine: {engine_label}")
            if ocr_text:
                st.text_area("OCR text", ocr_text, height=220)
                st.download_button(
                    label="⬇️ Download extracted text (.txt)",
                    data=ocr_text,
                    file_name="extracted_text.txt",
                    mime="text/plain",
                )
            else:
                st.warning(NO_TEXT_MESSAGE)
        else:
            st.write("OCR is disabled in the sidebar.")
    with col_desc:
        st.subheader("🗒️ Image Description")
        if run_description:
            st.caption(f"Source: {description_source}")
            st.write(description)
        else:
            st.write("Description is disabled in the sidebar.")


if __name__ == "__main__":
    main()
