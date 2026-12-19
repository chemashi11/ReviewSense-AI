"""Clipboard and image drop support for Streamlit review uploads."""

from __future__ import annotations

import base64
import binascii
from pathlib import Path
from typing import Any

import streamlit as st


MAX_IMAGE_BYTES = 500 * 1024 * 1024
IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
}

_COMPONENT_DIR = Path(__file__).parent / "components"
_HTML = (_COMPONENT_DIR / "clipboard_image.html").read_text(encoding="utf-8")
_CSS = (_COMPONENT_DIR / "clipboard_image.css").read_text(encoding="utf-8")
_JS = (_COMPONENT_DIR / "clipboard_image.mjs").read_text(encoding="utf-8")


_clipboard_component = st.components.v2.component(
    "reviewsense_clipboard_image",
    html=_HTML,
    css=_CSS,
    js=_JS,
)


def _current_image(key: str) -> dict[str, Any] | None:
    state = st.session_state.get(key)
    value = getattr(state, "image", None) if state is not None else None
    return value if isinstance(value, dict) else None


def decode_image_upload(value: object) -> tuple[str, bytes] | None:
    """Validate and decode an image value returned by the browser component."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("The selected screenshot could not be read. Please choose it again.")

    mime = str(value.get("type", "")).lower()
    if mime not in IMAGE_TYPES:
        raise ValueError("Choose a PNG, JPG, or JPEG screenshot.")
    try:
        size = int(value.get("size", 0))
    except (ValueError, TypeError):
        raise ValueError("The screenshot data was incomplete. Please upload it again.") from None
    if size <= 0:
        raise ValueError("The screenshot data was incomplete. Please upload it again.")
    if size > MAX_IMAGE_BYTES:
        raise ValueError("Screenshots must be 500 MB or smaller.")
    try:
        encoded = str(value.get("data", ""))
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("The screenshot data was incomplete. Please upload it again.") from None
    if not data or size != len(data):
        raise ValueError("The screenshot data was incomplete. Please upload it again.")

    supplied_name = Path(str(value.get("name", ""))).name
    suffix = Path(supplied_name).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg"}:
        suffix = IMAGE_TYPES[mime]
        supplied_name = f"review-screenshot{suffix}"
    return supplied_name, data


def render_clipboard_image_upload(key: str) -> tuple[str, bytes] | None:
    """Render a real image browse/drop/paste zone and return its image bytes."""
    result = _clipboard_component(
        data={"image": _current_image(key)},
        default={"image": None},
        on_image_change=lambda: None,
        key=key,
        width="stretch",
        height=150,
    )
    try:
        return decode_image_upload(getattr(result, "image", None))
    except ValueError as error:
        st.error(str(error))
        return None
