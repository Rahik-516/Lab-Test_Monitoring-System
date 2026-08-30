"""Utilities for persisting and retrieving screenshot files."""

from __future__ import annotations

import base64
import os
from typing import Optional


def is_within_directory(directory: str, target: str) -> bool:
    """Return True when ``target`` resolves to a path inside ``directory``.

    Used to guard the screenshot HTTP endpoint against path-traversal reads of
    arbitrary files on the teacher machine.
    """
    directory_real = os.path.realpath(directory)
    target_real = os.path.realpath(target)
    return (
        target_real == directory_real
        or target_real.startswith(directory_real + os.sep)
    )


class ScreenshotStore:
    """Persists screenshots on disk and resolves their paths."""

    def __init__(self, screenshots_dir: str) -> None:
        """Create the screenshots directory if needed."""
        self.screenshots_dir = screenshots_dir
        os.makedirs(self.screenshots_dir, exist_ok=True)

    def save(self, pc_id: str, timestamp: float, b64_str: str, trigger: str) -> str:
        """Decode a base64 screenshot and write it to disk."""
        safe_trigger = (trigger or "unknown").replace(
            " ", "_").replace("/", "_")
        timestamp_label = f"{timestamp:.3f}".replace(".", "_")
        pc_dir = os.path.join(self.screenshots_dir, pc_id)
        os.makedirs(pc_dir, exist_ok=True)
        raw = base64.b64decode(b64_str.encode("ascii")) if b64_str else b""
        extension = self._detect_extension(raw)
        file_name = f"{timestamp_label}_{safe_trigger}.{extension}"
        file_path = os.path.join(pc_dir, file_name)

        with open(file_path, "wb") as handle:
            handle.write(raw)
        return file_path

    def _detect_extension(self, raw: bytes) -> str:
        """Infer a screenshot file extension from the raw bytes."""
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png"
        if raw.startswith(b"\xff\xd8"):
            return "jpg"
        if raw.startswith(b"BM"):
            return "bmp"
        sniff = raw.lstrip().lower()
        if sniff.startswith(b"<?xml") or sniff.startswith(b"<svg"):
            return "svg"
        return "bin"

    def get_image_b64(self, file_path: str) -> str:
        """Read a screenshot file and return a base64 string."""
        with open(file_path, "rb") as handle:
            data = handle.read()
        return base64.b64encode(data).decode("ascii")
