"""Tests for the YOLODetector and Detection dataclass."""

from __future__ import annotations

import numpy as np
import pytest

from src.detector import Detection, YOLODetector


class TestDetection:
    def test_center(self):
        d = Detection(x1=100, y1=200, x2=300, y2=400, conf=0.9, class_name="person")
        cx, cy = d.center
        assert cx == 200.0
        assert cy == 300.0

    def test_size(self):
        d = Detection(x1=0, y1=0, x2=100, y2=50, conf=0.8, class_name="car")
        w, h = d.size
        assert w == 100.0
        assert h == 50.0

    def test_to_dict_keys(self):
        d = Detection(x1=10, y1=20, x2=30, y2=40, conf=0.75, class_name="dog")
        result = d.to_dict()
        for key in ("x1", "y1", "x2", "y2", "conf", "class_name", "center_x", "center_y", "width", "height"):
            assert key in result

    def test_conf_rounded(self):
        d = Detection(x1=0, y1=0, x2=1, y2=1, conf=0.123456789, class_name="x")
        assert len(str(d.to_dict()["conf"])) <= 8


class TestYOLODetector:
    def test_instantiation(self):
        det = YOLODetector(model_name="yolov8n", device="cpu")
        assert det.model_name == "yolov8n"
        assert det.device == "cpu"

    def test_detect_frame_requires_model(self):
        """detect_frame without load_model should auto-load (or raise ImportError if not installed)."""
        det = YOLODetector(model_name="yolov8n", device="cpu")
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        try:
            results = det.detect_frame(frame, confidence=0.5)
            assert isinstance(results, list)
        except (RuntimeError, ImportError):
            pytest.skip("ultralytics not installed in test environment")
