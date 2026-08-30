"""Unit tests for ScreenshotStore and the path-traversal guard."""

import base64
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from screenshot_store import ScreenshotStore, is_within_directory  # noqa: E402


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPG_MAGIC = b"\xff\xd8\xff"


def test_save_detects_png_extension_and_writes_file(tmp_path):
    store = ScreenshotStore(str(tmp_path))
    b64 = base64.b64encode(PNG_MAGIC + b"payload").decode()
    path = store.save("pc-1", 1700000000.5, b64, "PERIODIC")
    assert os.path.isfile(path)
    assert path.endswith(".png")
    assert "pc-1" in path


def test_save_detects_jpeg_extension(tmp_path):
    store = ScreenshotStore(str(tmp_path))
    b64 = base64.b64encode(JPG_MAGIC + b"payload").decode()
    path = store.save("pc-1", 1700000000.5, b64, "WINDOW_SWITCH")
    assert path.endswith(".jpg")


def test_save_sanitizes_trigger_in_filename(tmp_path):
    store = ScreenshotStore(str(tmp_path))
    b64 = base64.b64encode(PNG_MAGIC).decode()
    path = store.save("pc-1", 1700000000.5, b64, "a b/c")
    assert " " not in os.path.basename(path)
    assert "/" not in os.path.basename(path)


def test_is_within_directory_allows_nested_paths(tmp_path):
    base = str(tmp_path)
    inside = os.path.join(base, "pc-1", "shot.png")
    assert is_within_directory(base, inside) is True


def test_is_within_directory_blocks_traversal(tmp_path):
    base = os.path.join(str(tmp_path), "screenshots")
    os.makedirs(base, exist_ok=True)
    outside = os.path.join(base, "..", "secret.txt")
    assert is_within_directory(base, outside) is False


def test_is_within_directory_blocks_absolute_escape(tmp_path):
    base = os.path.join(str(tmp_path), "screenshots")
    os.makedirs(base, exist_ok=True)
    # An unrelated absolute path must be rejected.
    assert is_within_directory(base, os.path.abspath(os.sep)) is False
