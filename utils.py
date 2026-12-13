"""File upload validation, WhatsApp formatting, and sanitization utilities."""

from __future__ import annotations

import os
import re
import secrets
import uuid
from pathlib import Path
from typing import Iterable
from urllib.parse import quote

from PIL import Image, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def allowed_image_file(filename: str) -> bool:
    """Return True if filename has a permitted image extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_IMAGE_EXTENSIONS


def save_validated_image(
    file_storage: FileStorage | None,
    upload_folder: str,
    prefix: str = "img",
    previous_filename: str = "",
) -> tuple[str | None, str | None]:
    """
    Validate and save an uploaded image file safely.

    Returns (saved_filename, error_message). If no file was submitted, returns (None, None).
    """
    if file_storage is None or not file_storage.filename:
        return None, None

    raw_name = file_storage.filename
    if not allowed_image_file(raw_name):
        return None, "Invalid image format. Please upload a JPG, JPEG, PNG, or WEBP file."

    safe_base = secure_filename(raw_name)
    if not safe_base or "." not in safe_base:
        return None, "Invalid file name."
    ext = safe_base.rsplit(".", 1)[1].lower()

    # Verify the uploaded stream is genuinely an image using Pillow
    try:
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            img.verify()
        file_storage.stream.seek(0)
    except (UnidentifiedImageError, OSError, ValueError):
        return None, "The uploaded file does not appear to be a valid image."

    os.makedirs(upload_folder, exist_ok=True)
    new_filename = f"{prefix}_{uuid.uuid4().hex[:12]}.{ext}"
    dest = Path(upload_folder) / new_filename
    file_storage.save(dest)

    if previous_filename:
        delete_uploaded_file(upload_folder, previous_filename)

    return new_filename, None


def delete_uploaded_file(folder: str, filename: str) -> None:
    """Delete a previously uploaded file inside the given folder safely."""
    if not filename:
        return
    target = Path(folder) / Path(filename).name
    if target.is_file():
        try:
            target.unlink()
        except OSError:
            pass


def normalize_whatsapp_digits(raw_number: str) -> str:
    """Strip non-digit characters for wa.me URL construction."""
    return re.sub(r"\D+", "", raw_number or "")


def generate_order_ref() -> str:
    """Create a human-friendly unique order reference like MC-8F3A92."""
    return f"MC-{secrets.token_hex(3).upper()}"


def build_whatsapp_order_url(
    whatsapp_number: str,
    restaurant_name: str,
    order_ref: str,
    customer_name: str,
    customer_phone: str,
    order_type: str,
    table_number: str,
    items: Iterable[dict],
    total_amount: float,
    currency_symbol: str,
    special_instructions: str = "",
) -> tuple[str | None, str]:
    """
    Build the formatted WhatsApp order message and official wa.me link.

    Returns (wa_me_url_or_none, formatted_message_text).
    """
    lines = [
        f"*New Order Request — {restaurant_name}*",
        f"Order Ref: *{order_ref}*",
        f"Customer: {customer_name}",
        f"Phone: {customer_phone}",
        f"Order Type: {order_type}",
    ]
    if order_type == "Dine-in" and table_number:
        lines.append(f"Table Number: {table_number}")

    lines.append("")
    lines.append("*Order Items:*")
    for item in items:
        qty = item["quantity"]
        name = item["item_name"]
        line_total = item["line_total"]
        lines.append(f"- {qty} x {name} ({currency_symbol}{line_total:.2f})")

    lines.append("")
    lines.append(f"*Total Amount: {currency_symbol}{total_amount:.2f}*")
    if special_instructions.strip():
        lines.append(f"Special Instructions: {special_instructions.strip()}")
    lines.append("")
    lines.append("Please confirm my order. Thank you!")

    message_text = "\n".join(lines)
    digits = normalize_whatsapp_digits(whatsapp_number)
    if not digits:
        return None, message_text

    return f"https://wa.me/{digits}?text={quote(message_text)}", message_text

