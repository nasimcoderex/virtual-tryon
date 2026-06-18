"""Bounding box analysis — center, size, and stability metrics."""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from .detector import Detection


class BoundingBoxAnalyzer:
    """Analyses a dict of frame detections to produce aggregate statistics."""

    def __init__(self, detections: Dict[int, List[Detection]]) -> None:
        self.detections = detections
        self._centers: List[Tuple[float, float]] = []
        self._sizes: List[Tuple[float, float]] = []
        self._extract_data()

    # ------------------------------------------------------------------
    def _extract_data(self) -> None:
        for dets in self.detections.values():
            if not dets:
                continue
            # Use the highest-confidence detection per frame
            best = max(dets, key=lambda d: d.conf)
            self._centers.append(best.center)
            self._sizes.append(best.size)

    # ------------------------------------------------------------------
    def calculate_center(self) -> Dict[str, float]:
        """Average and variance of the detected object center."""
        if not self._centers:
            return {"avg_x": 0.0, "avg_y": 0.0, "var_x": 0.0, "var_y": 0.0}
        arr = np.array(self._centers, dtype=float)
        return {
            "avg_x": float(np.mean(arr[:, 0])),
            "avg_y": float(np.mean(arr[:, 1])),
            "var_x": float(np.var(arr[:, 0])),
            "var_y": float(np.var(arr[:, 1])),
        }

    def calculate_size(self) -> Dict[str, float]:
        """Average width and height of detected bounding boxes."""
        if not self._sizes:
            return {"avg_w": 0.0, "avg_h": 0.0}
        arr = np.array(self._sizes, dtype=float)
        return {
            "avg_w": float(np.mean(arr[:, 0])),
            "avg_h": float(np.mean(arr[:, 1])),
        }

    def get_stability_score(self) -> float:
        """
        Returns a float 0–1 where 1 = perfectly stable (no jitter).
        Computed as 1 / (1 + normalised variance).
        """
        if len(self._centers) < 2:
            return 1.0
        arr = np.array(self._centers, dtype=float)
        var = float(np.var(arr[:, 0]) + np.var(arr[:, 1]))
        return round(1.0 / (1.0 + var / 1000.0), 4)

    def get_detection_stats(self) -> Dict:
        """Comprehensive statistics dictionary."""
        total_frames = len(self.detections)
        detected_frames = sum(1 for v in self.detections.values() if v)
        detection_rate = detected_frames / total_frames if total_frames else 0.0

        center = self.calculate_center()
        size = self.calculate_size()
        stability = self.get_stability_score()

        per_frame_counts = [len(v) for v in self.detections.values()]

        return {
            "total_frames": total_frames,
            "detected_frames": detected_frames,
            "detection_rate": round(detection_rate, 4),
            "avg_detections_per_frame": (
                round(float(np.mean(per_frame_counts)), 2) if per_frame_counts else 0.0
            ),
            "center": center,
            "size": size,
            "stability_score": stability,
        }
