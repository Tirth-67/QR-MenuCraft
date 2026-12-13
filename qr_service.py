"""QR code generation service for restaurant digital menus."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Load a clean TrueType font with graceful fallback to PIL's default."""
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_public_menu_url(base_url: str, slug: str) -> str:
    """Construct the full public menu URL encoded inside the restaurant's QR code."""
    clean_base = (base_url or "https://qr-menu-craft.vercel.app").strip().rstrip("/")
    return f"{clean_base}/menu/{slug}"


def generate_restaurant_qr(
    restaurant_name: str,
    slug: str,
    base_url: str,
    output_dir: str,
    previous_filename: str = "",
) -> tuple[str, str]:
    """
    Generate a printable QR card PNG containing the public menu URL and restaurant name.

    Returns (filename, encoded_url).
    """
    os.makedirs(output_dir, exist_ok=True)
    menu_url = build_public_menu_url(base_url, slug)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=2,
    )
    qr.add_data(menu_url)
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color="#1C1714", back_color="#FFFFFF").convert("RGB")
    qr_w, qr_h = qr_img.size

    pad_x = 48
    pad_top = 42
    footer_height = 112
    canvas_w = max(qr_w + pad_x * 2, 420)
    canvas_h = qr_h + pad_top + footer_height

    card = Image.new("RGB", (canvas_w, canvas_h), "#FFFFFF")
    draw = ImageDraw.Draw(card)

    # Subtle outer frame and terracotta top accent strip
    draw.rectangle([0, 0, canvas_w - 1, canvas_h - 1], outline="#E6DDD3", width=2)
    draw.rectangle([0, 0, canvas_w, 8], fill="#C9532B")

    qr_x = (canvas_w - qr_w) // 2
    card.paste(qr_img, (qr_x, pad_top))

    title_font = _load_font(26, bold=True)
    sub_font = _load_font(15, bold=False)

    title_text = (restaurant_name or "MenuCraft Restaurant").strip()
    if len(title_text) > 32:
        title_text = title_text[:29].rstrip() + "..."

    title_bbox = draw.textbbox((0, 0), title_text, font=title_font)
    title_w = title_bbox[2] - title_bbox[0]
    title_x = (canvas_w - title_w) // 2
    title_y = pad_top + qr_h + 18
    draw.text((title_x, title_y), title_text, fill="#1C1714", font=title_font)

    subtitle = "Scan with your phone camera to view menu & order"
    sub_bbox = draw.textbbox((0, 0), subtitle, font=sub_font)
    sub_w = sub_bbox[2] - sub_bbox[0]
    sub_x = (canvas_w - sub_w) // 2
    sub_y = title_y + 38
    draw.text((sub_x, sub_y), subtitle, fill="#6B5E57", font=sub_font)

    if previous_filename:
        old_path = Path(output_dir) / Path(previous_filename).name
        if old_path.is_file():
            try:
                old_path.unlink()
            except OSError:
                pass

    filename = f"qr_{slug}_{uuid.uuid4().hex[:8]}.png"
    target_path = Path(output_dir) / filename
    card.save(target_path, format="PNG", optimize=True)
    return filename, menu_url

