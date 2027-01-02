"""Validate and normalize bounded avatar thumbnails before storing them."""

from __future__ import annotations

import base64
import binascii
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

PREFIX = "data:image/jpeg;base64,"
MAX_INPUT_CHARS = 100_000
MAX_OUTPUT_BYTES = 24 * 1024
MAX_SIDE = 512
AVATAR_SIDE = 256


def normalize_avatar(value: str) -> str:
    """Accept only small JPEG data URLs and regenerate a metadata-free thumbnail."""
    if len(value) > MAX_INPUT_CHARS or not value.startswith(PREFIX):
        raise ValueError("Choose a valid profile photo.")

    try:
        raw = base64.b64decode(value[len(PREFIX):], validate=True)
        with Image.open(BytesIO(raw), formats=["JPEG"]) as image:
            if max(image.size) > MAX_SIDE or min(image.size) < 1:
                raise ValueError("Profile photo dimensions are invalid.")
            image.load()
            square = ImageOps.fit(image.convert("RGB"), (AVATAR_SIDE, AVATAR_SIDE))
            # Saving to a fresh JPEG strips source metadata (including EXIF).
            for quality in (85, 70, 55, 40, 25):
                output = BytesIO()
                square.save(output, format="JPEG", quality=quality, optimize=True)
                result = output.getvalue()
                if len(result) <= MAX_OUTPUT_BYTES:
                    return PREFIX + base64.b64encode(result).decode("ascii")
    except (binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Choose a valid profile photo.") from exc
    raise ValueError("The profile photo is too large.")
