"""Screenshot capture hook for periodic and triggered screenshots."""

from __future__ import annotations

import base64
import io
import logging
import threading
from typing import Callable, Optional

from PIL import Image, ImageGrab

import config


class ScreenshotHook:
    """Captures, compresses, and encodes screenshots for the agent."""

    def __init__(self) -> None:
        """Initialize the screenshot hook state."""
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def capture_and_encode(self) -> str:
        """Capture the screen and return a base64-encoded JPEG string."""
        try:
            image = ImageGrab.grab()
            if (
                image.width > config.SCREENSHOT_MAX_WIDTH
                or image.height > config.SCREENSHOT_MAX_HEIGHT
            ):
                image.thumbnail(
                    (config.SCREENSHOT_MAX_WIDTH, config.SCREENSHOT_MAX_HEIGHT),
                    Image.LANCZOS,
                )
            image = image.convert("RGB")

            quality = config.SCREENSHOT_QUALITY
            buffer = io.BytesIO()
            while True:
                buffer.seek(0)
                buffer.truncate(0)
                image.save(buffer, format="JPEG", quality=quality)
                if buffer.tell() <= config.MAX_SCREENSHOT_SIZE_KB * 1024:
                    break
                if quality <= 10:
                    break
                quality = max(quality - 5, 10)

            return base64.b64encode(buffer.getvalue()).decode("ascii")
        except Exception as exc:
            logging.error("Screenshot capture failed: %s", exc)
            return ""

    def start_periodic(self, callback: Callable[[str, str], None]) -> None:
        """Start periodic screenshots and dispatch them to the callback."""
        self._thread = threading.Thread(
            target=self._periodic_loop,
            args=(callback,),
            name="ScreenshotHookThread",
            daemon=True,
        )
        self._thread.start()

    def capture_immediate(
        self, callback: Callable[[str, str], None], trigger: str
    ) -> None:
        """Capture a screenshot immediately in a background thread."""

        def _capture() -> None:
            """Capture one screenshot and dispatch it to the callback."""
            image_b64 = self.capture_and_encode()
            callback(image_b64, trigger)

        threading.Thread(
            target=_capture,
            name="ScreenshotHookImmediate",
            daemon=True,
        ).start()

    def stop(self) -> None:
        """Stop the periodic screenshot loop."""
        self._stop_event.set()

    def _periodic_loop(self, callback: Callable[[str, str], None]) -> None:
        """Capture screenshots on a fixed interval until stopped."""
        while not self._stop_event.is_set():
            image_b64 = self.capture_and_encode()
            callback(image_b64, "PERIODIC")
            self._stop_event.wait(config.SCREENSHOT_INTERVAL)
