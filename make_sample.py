"""
make_sample.py — generate sample_image.png for TXON_03.

Draws a small, clean poster with a few lines of readable text so the
app can be demoed immediately without hunting for a test image.

Run:  python make_sample.py
"""

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 900, 540
BACKGROUND = (17, 24, 39)       # dark navy
ACCENT = (56, 189, 248)         # sky blue
TEXT_WHITE = (248, 250, 252)
TEXT_MUTED = (148, 163, 184)

LINES = [
    ("ARIA", 96, ACCENT, True),
    ("AI Voice Receptionist", 52, TEXT_WHITE, True),
    ("Answers every call — 24/7", 36, TEXT_MUTED, False),
    ("Books appointments automatically", 36, TEXT_MUTED, False),
]


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Best-effort font loading: DejaVu (bundled with Pillow on most
    systems) first, then the Pillow default bitmap font as fallback."""
    candidates = (
        ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"] if bold
        else ["DejaVuSans.ttf"]
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def main() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)

    # Accent bar at the top and a thin frame, so the poster looks designed.
    draw.rectangle([0, 0, WIDTH, 10], fill=ACCENT)
    draw.rectangle([14, 14, WIDTH - 15, HEIGHT - 15], outline=ACCENT, width=2)

    y = 90
    for text, size, colour, bold in LINES:
        font = _load_font(size, bold)
        # Centre each line horizontally.
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        draw.text(((WIDTH - text_width) / 2, y), text, font=font, fill=colour)
        y += size + 28

    image.save("sample_image.png", format="PNG")
    print(f"Saved sample_image.png ({WIDTH}x{HEIGHT})")


if __name__ == "__main__":
    main()
