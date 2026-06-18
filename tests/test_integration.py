"""End-to-end integration test for PerfectCrop pipeline."""

from __future__ import annotations

import os

import cv2
import numpy as np
import pytest

from src.analyzer import BoundingBoxAnalyzer
from src.cropper import VideoCropper
from src.detector import Detection
from src.processor import VideoProcessor


def _make_test_video(path: str, frames: int = 15) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, 25.0, (640, 480))
    for _ in range(frames):
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        writer.write(frame)
    writer.release()


def _fake_detections(total: int = 15):
    """Create synthetic detections (no YOLO needed) around (320, 240)."""
    return {
        i: [Detection(x1=280, y1=200, x2=360, y2=280, conf=0.95, class_name="person")]
        for i in range(total)
    }


class TestIntegration:
    def test_analyzer_with_fake_detections(self):
        dets = _fake_detections(15)
        analyzer = BoundingBoxAnalyzer(dets)
        stats = analyzer.get_detection_stats()
        assert stats["detected_frames"] == 15
        assert abs(stats["center"]["avg_x"] - 320.0) < 1
        assert stats["stability_score"] == 1.0

    def test_cropper_bounds_within_frame(self):
        dets = _fake_detections(10)
        cropper = VideoCropper(dets, crop_size=(360, 360), padding=0.1)
        x1, y1, x2, y2 = cropper.get_crop_bounds(640, 480)
        assert x1 >= 0
        assert y1 >= 0
        assert x2 <= 640
        assert y2 <= 480

    def test_cropper_output_size(self):
        dets = _fake_detections(5)
        cropper = VideoCropper(dets, crop_size=(200, 200), padding=0.0)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        x1, y1, x2, y2 = cropper.get_crop_bounds(640, 480)
        result = cropper.crop_frame(frame, x1, y1, x2, y2)
        assert result.shape == (200, 200, 3)

    def test_full_pipeline_no_yolo(self, tmp_path):
        """Pipeline without actual YOLO — uses synthetic detections."""
        video_path = str(tmp_path / "sample.mp4")
        _make_test_video(video_path)

        proc = VideoProcessor(video_path)
        meta = proc.get_metadata()
        dets = _fake_detections(meta["total_frames"])

        cropper = VideoCropper(dets, crop_size=(320, 320), padding=0.05)
        x1, y1, x2, y2 = cropper.get_crop_bounds(meta["width"], meta["height"])

        output_frames = []
        for _, frame in proc.get_frames_iterator():
            output_frames.append(cropper.crop_frame(frame, x1, y1, x2, y2))
        proc.close()

        assert len(output_frames) == meta["total_frames"]
        for f in output_frames:
            assert f.shape == (320, 320, 3)
