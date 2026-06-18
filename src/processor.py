"""Video processor — frame extraction and metadata."""

from __future__ import annotations

from typing import Dict, Generator, Optional, Tuple

import cv2
import numpy as np


class VideoProcessor:
    """Wraps OpenCV VideoCapture for frame-by-frame access."""

    def __init__(self, video_path: str) -> None:
        self.video_path = video_path
        self._cap: Optional[cv2.VideoCapture] = None
        self._metadata: Optional[Dict] = None
        self._open()

    # ------------------------------------------------------------------
    def _open(self) -> None:
        self._cap = cv2.VideoCapture(self.video_path)
        if not self._cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {self.video_path}")

    def _get_metadata(self) -> Dict:
        cap = self._cap
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps else 0.0
        fourcc_int = int(cap.get(cv2.CAP_PROP_FOURCC))
        fourcc = "".join([chr((fourcc_int >> 8 * i) & 0xFF) for i in range(4)])
        return {
            "width": width,
            "height": height,
            "fps": fps,
            "total_frames": total_frames,
            "duration": round(duration, 3),
            "fourcc": fourcc,
        }

    def get_metadata(self) -> Dict:
        if self._metadata is None:
            self._metadata = self._get_metadata()
        return self._metadata

    # ------------------------------------------------------------------
    def get_frame(self, frame_id: int) -> Optional[np.ndarray]:
        """Seek to and return a specific frame (0-indexed)."""
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, frame_id)
        ret, frame = self._cap.read()
        return frame if ret else None

    def get_frames_iterator(self) -> Generator[Tuple[int, np.ndarray], None, None]:
        """Yield (frame_id, frame) tuples from the beginning of the video."""
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        frame_id = 0
        while True:
            ret, frame = self._cap.read()
            if not ret:
                break
            yield frame_id, frame
            frame_id += 1

    # ------------------------------------------------------------------
    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def __enter__(self) -> "VideoProcessor":
        return self

    def __exit__(self, *args) -> None:
        self.close()
