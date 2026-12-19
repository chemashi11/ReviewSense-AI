from __future__ import annotations

import base64
import unittest
from unittest.mock import patch

from src.clipboard_upload import MAX_IMAGE_BYTES, decode_image_upload


class ClipboardUploadTests(unittest.TestCase):
    def test_decodes_image_bytes_for_existing_ocr_pipeline(self):
        payload = b"image bytes"
        result = decode_image_upload(
            {
                "name": "review.png",
                "type": "image/png",
                "size": len(payload),
                "data": base64.b64encode(payload).decode("ascii"),
            }
        )
        self.assertEqual(result, ("review.png", payload))

    def test_rejects_mismatched_or_unsupported_upload_values(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            decode_image_upload(
                {"name": "review.png", "type": "image/png", "size": 8, "data": "aW1hZ2U="}
            )
        with self.assertRaisesRegex(ValueError, "PNG, JPG"):
            decode_image_upload(
                {"name": "review.gif", "type": "image/gif", "size": 4, "data": "aW1hZw=="}
            )

    def test_enforces_image_size_limit(self):
        too_large = b"x" * 11
        with patch("src.clipboard_upload.MAX_IMAGE_BYTES", 10):
            with self.assertRaisesRegex(ValueError, "500 MB"):
                decode_image_upload(
                    {
                        "name": "review.jpg",
                        "type": "image/jpeg",
                        "size": len(too_large),
                        "data": base64.b64encode(too_large).decode("ascii"),
                    }
                )


if __name__ == "__main__":
    unittest.main()
