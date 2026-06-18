"""Scene change detection for PerfectCrop."""

from __future__ import annotations

from typing import List, Dict

import cv2
import numpy as np


class SceneDetector:
    """Detects scene changes using histogram distance between consecutive frames."""

    def __init__(self, video_path: str, threshold: float = 20.0) -> None:
        self.video_path = video_path
        self.threshold = threshold

    # ------------------------------------------------------------------
    @staticmethod
    def histogram_distance(frame1: np.ndarray, frame2: np.ndarray) -> float:
        """
        Compute the histogram difference between two BGR frames.
        Uses normalised Bhattacharyya distance scaled to 0–100.
        """
        dist = 0.0
        for ch in range(3):
            h1 = cv2.calcHist([frame1], [ch], None, [256], [0, 256])
            h2 = cv2.calcHist([frame2], [ch], None, [256], [0, 256])
            cv2.normalize(h1, h1)
            cv2.normalize(h2, h2)
            dist += cv2.compareHist(h1, h2, cv2.HISTCMP_BHATTACHARYYA)
        return round((dist / 3.0) * 100.0, 4)

    # ------------------------------------------------------------------
    def detect_scenes(self) -> List[Dict]:
        """
        Return a list of scene segments:
        [{"start_frame": int, "end_frame": int, "duration": float}, ...]
        """
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {self.video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        scenes: List[Dict] = []
        scene_start = 0
        prev_frame = None
        frame_id = 0

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                small = cv2.resize(frame, (160, 90))
                if prev_frame is not None:
                    dist = self.histogram_distance(prev_frame, small)
                    if dist > self.threshold:
                        scenes.append({
                            "start_frame": scene_start,
                            "end_frame": frame_id - 1,
                            "duration": round((frame_id - scene_start) / fps, 3),
                        })
                        scene_start = frame_id
                prev_frame = small
                frame_id += 1
        finally:
            cap.release()

        # Append last scene
        if frame_id > scene_start:
            scenes.append({
                "start_frame": scene_start,
                "end_frame": frame_id - 1,
                "duration": round((frame_id - scene_start) / fps, 3),
            })

        return scenes
