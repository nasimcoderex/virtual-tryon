"""Tests for VideoProcessor."""

from __future__ import annotations

import os
import tempfile

import cv2
import numpy as np
import pytest

from src.processor import VideoProcessor


def _make_test_video(path: str, frames: int = 10, w: int = 320, h: int = 240, fps: float = 25.0) -> None:
    """Create a minimal test video with solid-colour frames."""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(path, fourcc, fps, (w, h))
    for i in range(frames):
        colour = (i * 25, 100, 200 - i * 10)
        frame = np.full((h, w, 3), colour, dtype=np.uint8)
        writer.write(frame)
    writer.release()


class TestVideoProcessor:
    def test_metadata(self, tmp_path):
        p = str(tmp_path / "test.mp4")
        _make_test_video(p)
        proc = VideoProcessor(p)
        meta = proc.get_metadata()
        assert meta["width"] == 320
        assert meta["height"] == 240
        assert meta["total_frames"] == 10
        proc.close()

    def test_get_frame(self, tmp_path):
        p = str(tmp_path / "test.mp4")
        _make_test_video(p)
        proc = VideoProcessor(p)
        frame = proc.get_frame(0)
        assert frame is not None
        assert frame.shape == (240, 320, 3)
        proc.close()

    def test_frames_iterator_count(self, tmp_path):
        p = str(tmp_path / "test.mp4")
        _make_test_video(p, frames=5)
        proc = VideoProcessor(p)
        frames = list(proc.get_frames_iterator())
        assert len(frames) == 5
        proc.close()

    def test_context_manager(self, tmp_path):
        p = str(tmp_path / "test.mp4")
        _make_test_video(p)
        with VideoProcessor(p) as proc:
            meta = proc.get_metadata()
        assert meta["total_frames"] == 10

    def test_invalid_path_raises(self):
        with pytest.raises(FileNotFoundError):
            VideoProcessor("/nonexistent/video.mp4")
