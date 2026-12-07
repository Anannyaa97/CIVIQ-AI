import io
import re

from PIL import Image, ImageOps

import config

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<![\w-])(?:\+?\d[\s().-]?){8,14}\d(?![\w-])")


def redact(text: str) -> str:
    """Best-effort removal of emails and phone numbers (not a full PII filter)."""
    text = EMAIL.sub("[email removed]", text or "")
    return PHONE.sub("[number removed]", text)


def parse_coordinates(lat: str, lon: str):
    lat, lon = (lat or "").strip(), (lon or "").strip()
    if not lat and not lon:
        return None, None
    if not lat or not lon:
        raise ValueError("Provide both latitude and longitude, or neither.")
    try:
        la, lo = float(lat), float(lon)
    except ValueError:
        raise ValueError("Latitude and longitude must be numbers.") from None
    if not (-90 <= la <= 90 and -180 <= lo <= 180):
        raise ValueError("Coordinates are out of range.")
    return la, lo


def _meaningful(text: str, words: int) -> bool:
    found = [w for w in re.findall(r"[^\W\d_]{2,}", text) if len(set(w.lower())) > 1]
    return len(set(w.lower() for w in found)) >= words


def validate_report(title: str, description: str, location: str) -> list[str]:
    errors = []
    title, description, location = title.strip(), description.strip(), location.strip()
    if not config.MIN_TITLE <= len(title) <= config.MAX_TITLE or not _meaningful(title, 2):
        errors.append(f"Title must be {config.MIN_TITLE}-{config.MAX_TITLE} characters "
                      "and describe the problem in at least two words.")
    if (not config.MIN_DESCRIPTION <= len(description) <= config.MAX_DESCRIPTION
            or not _meaningful(description, 4)):
        errors.append(f"Description must be {config.MIN_DESCRIPTION}-{config.MAX_DESCRIPTION} "
                      "characters and explain the problem in a sentence.")
    if not 3 <= len(location) <= 160:
        errors.append("Enter a location or locality (3-160 characters).")
    return errors


def process_image(data: bytes) -> bytes:
    """Verify by content, downscale and re-encode. Re-encoding strips EXIF/GPS data."""
    if len(data) > config.MAX_IMAGE_MB * 1024 * 1024:
        raise ValueError(f"Image is larger than {config.MAX_IMAGE_MB} MB.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                raise ValueError("Only JPEG, PNG or WEBP images are accepted.")
            if probe.width * probe.height > 40_000_000:
                raise ValueError("Image dimensions are too large.")
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((1280, 1280))
            out = io.BytesIO()
            img.save(out, "JPEG", quality=82)
            return out.getvalue()
    except ValueError:
        raise
    except Exception:
        raise ValueError("The file is not a valid image.") from None
