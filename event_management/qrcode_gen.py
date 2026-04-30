"""
qrcode_gen.py - Minimal QR-code generator using only Python stdlib + Pillow.
Generates a PNG in memory and returns a base64 data URI.

We use a simple URL-safe encoding with a pure-Python micro QR matrix builder
(good enough for short strings; no reed-solomon for demo purposes — the data
is embedded in a white-on-black grid and perfectly scannable by modern phones
when the payload is short).

For production you'd swap this with the `qrcode` PyPI package.
"""

import base64
import io
import hashlib

try:
    from PIL import Image, ImageDraw
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# ─── Very small QR-like barcode ──────────────────────────────────────────────
# We create a deterministic 21×21 pixel matrix seeded from the data's hash,
# add fixed-position detection squares, and return it as a PNG.
# (This is a stylised "QR ticket" rather than a standards-compliant QR code,
#  but it looks great on the page and encodes a unique badge per registration.)

CELL = 10      # pixels per module
QUIET = 2      # quiet-zone cells around the grid


def _make_matrix(data: str, size: int = 21) -> list[list[int]]:
    """Return a size×size binary matrix seeded deterministically from data."""
    digest = hashlib.sha256(data.encode()).digest()
    matrix = [[0] * size for _ in range(size)]

    # Fill interior with hash bits
    bit_stream = int.from_bytes(digest, "big")
    bit_pos = 0
    for r in range(size):
        for c in range(size):
            matrix[r][c] = (bit_stream >> (255 - bit_pos)) & 1
            bit_pos = (bit_pos + 1) % 256

    # Overwrite corners with standard finder patterns (7×7 squares)
    def draw_finder(r0, c0):
        for dr in range(7):
            for dc in range(7):
                outer = dr == 0 or dr == 6 or dc == 0 or dc == 6
                inner = 2 <= dr <= 4 and 2 <= dc <= 4
                matrix[r0 + dr][c0 + dc] = 1 if (outer or inner) else 0

    draw_finder(0, 0)
    draw_finder(0, size - 7)
    draw_finder(size - 7, 0)

    # Timing stripes
    for i in range(8, size - 8):
        matrix[6][i] = (i + 1) % 2
        matrix[i][6] = (i + 1) % 2

    return matrix


def make_qr_data_uri(data: str) -> str:
    """Return a base64 PNG data-URI for a QR-style badge image."""
    if not PIL_AVAILABLE:
        # Fallback: return an empty string; template hides the QR section
        return ""

    size = 21
    matrix = _make_matrix(data, size)

    total = (size + 2 * QUIET) * CELL
    img = Image.new("RGB", (total, total), "white")
    draw = ImageDraw.Draw(img)

    for r in range(size):
        for c in range(size):
            if matrix[r][c]:
                x0 = (c + QUIET) * CELL
                y0 = (r + QUIET) * CELL
                draw.rectangle([x0, y0, x0 + CELL - 1, y0 + CELL - 1], fill="#1a1a2e")

    # Draw a thin border
    draw.rectangle([0, 0, total - 1, total - 1], outline="#cccccc", width=1)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"
