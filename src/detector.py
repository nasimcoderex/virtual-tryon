"""YOLO-based object detection for PerfectCrop."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np


@dataclass
class Detection:
    """Single detection result for one frame."""

    x1: float
    y1: float
    x2: float
    y2: float
    conf: float
    class_name: str

    @property
    def center(self) -> Tuple[float, float]:
        """Returns (cx, cy) center of the bounding box."""
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)

    @property
    def size(self) -> Tuple[float, float]:
        """Returns (width, height) of the bounding box."""
        return (self.x2 - self.x1, self.y2 - self.y1)

    def to_dict(self) -> dict:
        cx, cy = self.center
        w, h = self.size
        return {
            "x1": self.x1,
            "y1": self.y1,
            "x2": self.x2,
            "y2": self.y2,
            "conf": round(self.conf, 4),
            "class_name": self.class_name,
            "center_x": cx,
            "center_y": cy,
            "width": w,
            "height": h,
        }


class YOLODetector:
    """Wraps Ultralytics YOLO for frame and video detection."""

    def __init__(
        self,
        model_name: str = "yolov8m",
        device: str = "cuda",
    ) -> None:
        self.model_name = model_name
        self.device = device
        self._model = None

    # ------------------------------------------------------------------
    def load_model(self) -> None:
        """Load the YOLO model (auto-downloads weights if needed)."""
        try:
            from ultralytics import YOLO
            import torch

            # Fall back to CPU if CUDA is requested but unavailable
            if self.device == "cuda" and not torch.cuda.is_available():
                self.device = "cpu"
            self._model = YOLO(self.model_name)
        except ImportError as exc:
            raise RuntimeError(
                "ultralytics is not installed. Run: pip install ultralytics"
            ) from exc

    # ------------------------------------------------------------------
    def detect_frame(
        self,
        frame: np.ndarray,
        confidence: float = 0.5,
        target_classes: Optional[List[str]] = None,
    ) -> List[Detection]:
        """Detect objects in a single BGR frame."""
        if self._model is None:
            self.load_model()

        results = self._model.predict(
            frame,
            conf=confidence,
            device=self.device,
            verbose=False,
        )

        detections: List[Detection] = []
        for r in results:
            boxes = r.boxes
            if boxes is None:
                continue
            for box in boxes:
                cls_id = int(box.cls[0])
                cls_name = self._model.names.get(cls_id, str(cls_id))
                if target_classes and cls_name not in target_classes:
                    continue
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                detections.append(
                    Detection(
                        x1=x1,
                        y1=y1,
                        x2=x2,
                        y2=y2,
                        conf=float(box.conf[0]),
                        class_name=cls_name,
                    )
                )
        return detections

    # ------------------------------------------------------------------
    def detect_video(
        self,
        video_path: str,
        confidence: float = 0.5,
        target_classes: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[int, List[Detection]]:
        """
        Detect objects in every frame of a video.

        Returns a dict mapping frame_id → list of Detection objects.
        """
        if self._model is None:
            self.load_model()

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {video_path}")

        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        all_detections: Dict[int, List[Detection]] = {}
        frame_id = 0

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                all_detections[frame_id] = self.detect_frame(
                    frame, confidence, target_classes
                )
                if progress_callback:
                    progress_callback(frame_id + 1, total)
                frame_id += 1
        finally:
            cap.release()

        return all_detections

    # ------------------------------------------------------------------
    def save_detections(
        self, detections: Dict[int, List[Detection]], output_path: str
    ) -> None:
        """Serialize detection results to JSON."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        serializable = {
            str(fid): [d.to_dict() for d in dets]
            for fid, dets in detections.items()
        }
        with open(output_path, "w", encoding="utf-8") as fh:
            json.dump(serializable, fh, indent=2)
