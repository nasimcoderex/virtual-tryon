"""Cropping logic — window calculation and frame cropping."""

from __future__ import annotations

from typing import Dict, List, Tuple

import cv2
import numpy as np

from .analyzer import BoundingBoxAnalyzer
from .detector import Detection


class VideoCropper:
    """Calculates and applies a fixed crop window centred on the detected object."""

    def __init__(
        self,
        detections: Dict[int, List[Detection]],
        crop_size: Tuple[int, int] = (720, 720),
        padding: float = 0.1,
    ) -> None:
        self.detections = detections
        self.crop_w, self.crop_h = crop_size
        self.padding = padding
        self._analyzer = BoundingBoxAnalyzer(detections)

    # ------------------------------------------------------------------
    def get_center(self) -> Tuple[float, float]:
        """Average center (cx, cy) across all detections."""
        c = self._analyzer.calculate_center()
        return c["avg_x"], c["avg_y"]

    def get_crop_bounds(
        self, frame_width: int, frame_height: int
    ) -> Tuple[int, int, int, int]:
        """
        Returns (x1, y1, x2, y2) crop rectangle, constrained to frame bounds.
        Padding expands the crop window proportionally.
        """
        cx, cy = self.get_center()

        pad_w = int(self.crop_w * self.padding)
        pad_h = int(self.crop_h * self.padding)
        eff_w = self.crop_w + 2 * pad_w
        eff_h = self.crop_h + 2 * pad_h

        x1 = int(cx - eff_w / 2)
        y1 = int(cy - eff_h / 2)
        x2 = x1 + eff_w
        y2 = y1 + eff_h

        # Shift into frame bounds
        if x1 < 0:
            x2 -= x1
            x1 = 0
        if y1 < 0:
            y2 -= y1
            y1 = 0
        if x2 > frame_width:
            x1 -= x2 - frame_width
            x2 = frame_width
        if y2 > frame_height:
            y1 -= y2 - frame_height
            y2 = frame_height

        # Final clamp
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(frame_width, x2), min(frame_height, y2)

        return x1, y1, x2, y2

    # ------------------------------------------------------------------
    def crop_frame(
        self,
        frame: np.ndarray,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
    ) -> np.ndarray:
        """Crop and resize a single frame to the target output size."""
        cropped = frame[y1:y2, x1:x2]
        if cropped.size == 0:
            return np.zeros((self.crop_h, self.crop_w, 3), dtype=np.uint8)
        return cv2.resize(cropped, (self.crop_w, self.crop_h), interpolation=cv2.INTER_LANCZOS4)
