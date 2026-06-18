"""FFmpeg operations for PerfectCrop."""

from __future__ import annotations

import json
import os
import subprocess
from typing import Dict, Optional


class FFmpegHandler:
    """Static helpers for FFmpeg/ffprobe operations."""

    @staticmethod
    def check_ffmpeg() -> bool:
        """Return True if ffmpeg is installed and accessible."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                timeout=10,
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    @staticmethod
    def get_video_info(video_path: str) -> Dict:
        """Return video metadata via ffprobe."""
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_streams",
            "-show_format",
            video_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"ffprobe failed: {result.stderr.strip()}")
        return json.loads(result.stdout)

    @staticmethod
    def extract_frames(
        video_path: str,
        output_dir: str,
        fps: Optional[float] = None,
    ) -> None:
        """Extract frames as JPEGs into output_dir."""
        os.makedirs(output_dir, exist_ok=True)
        pattern = os.path.join(output_dir, "frame_%06d.jpg")
        cmd = ["ffmpeg", "-y", "-i", video_path]
        if fps:
            cmd += ["-vf", f"fps={fps}"]
        cmd += ["-q:v", "2", pattern]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg frame extraction failed: {result.stderr[-500:]}")

    @staticmethod
    def write_video_from_frames(
        frame_pattern: str,
        output_path: str,
        fps: float,
        codec: str = "libx265",
        crf: int = 18,
        preset: str = "slow",
    ) -> None:
        """Write a video from a glob frame pattern using FFmpeg."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", frame_pattern,
            "-c:v", codec,
            "-crf", str(crf),
            "-preset", preset,
            "-pix_fmt", "yuv420p",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg encode failed: {result.stderr[-500:]}")

    @staticmethod
    def mux_audio(
        video_path: str,
        audio_source: str,
        output_path: str,
    ) -> None:
        """Copy audio from audio_source into video_path and write to output_path."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", audio_source,
            "-c:v", "copy",
            "-c:a", "aac",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg audio mux failed: {result.stderr[-500:]}")
