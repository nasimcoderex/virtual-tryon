"""Configuration management for PerfectCrop."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Optional

import yaml


@dataclass
class DetectionConfig:
    model: str = "yolov8m"
    confidence: float = 0.5
    iou: float = 0.45
    device: str = "cuda"
    classes: Optional[List[int]] = None


@dataclass
class CropConfig:
    output_size: List[int] = field(default_factory=lambda: [720, 720])
    aspect_ratio: str = "square"
    padding: float = 0.1
    smooth: bool = True
    fill_missing: bool = True


@dataclass
class OutputConfig:
    codec: str = "libx265"
    crf: int = 18
    preset: str = "slow"
    fps: Optional[float] = None
    include_audio: bool = True
    extension: str = "mp4"


@dataclass
class ProcessingConfig:
    batch_workers: int = 4
    skip_existing: bool = True
    resume_on_error: bool = True
    log_level: str = "INFO"


@dataclass
class AppConfig:
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    cropping: CropConfig = field(default_factory=CropConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)


class ConfigManager:
    """Loads and manages YAML-based configuration."""

    DEFAULT_CONFIG_PATH = os.path.join(
        os.path.dirname(__file__), "..", "config", "default.yaml"
    )

    def __init__(self, config_path: Optional[str] = None) -> None:
        raw = self._load_yaml(config_path or self.DEFAULT_CONFIG_PATH)
        self.config = self._parse(raw)

    # ------------------------------------------------------------------
    def _load_yaml(self, path: str) -> dict:
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh) or {}

    def load_yaml(self, path: str) -> "ConfigManager":
        """Reload configuration from a different YAML file."""
        raw = self._load_yaml(path)
        self.config = self._parse(raw)
        return self

    def _parse(self, raw: dict) -> AppConfig:
        det = raw.get("detection", {})
        crop = raw.get("cropping", {})
        out = raw.get("output", {})
        proc = raw.get("processing", {})

        return AppConfig(
            detection=DetectionConfig(
                model=det.get("model", "yolov8m"),
                confidence=det.get("confidence", 0.5),
                iou=det.get("iou", 0.45),
                device=det.get("device", "cuda"),
                classes=det.get("classes"),
            ),
            cropping=CropConfig(
                output_size=crop.get("output_size", [720, 720]),
                aspect_ratio=crop.get("aspect_ratio", "square"),
                padding=crop.get("padding", 0.1),
                smooth=crop.get("smooth", True),
                fill_missing=crop.get("fill_missing", True),
            ),
            output=OutputConfig(
                codec=out.get("codec", "libx265"),
                crf=out.get("crf", 18),
                preset=out.get("preset", "slow"),
                fps=out.get("fps"),
                include_audio=out.get("include_audio", True),
                extension=out.get("extension", "mp4"),
            ),
            processing=ProcessingConfig(
                batch_workers=proc.get("batch_workers", 4),
                skip_existing=proc.get("skip_existing", True),
                resume_on_error=proc.get("resume_on_error", True),
                log_level=proc.get("log_level", "INFO"),
            ),
        )

    def save_default_config(self, output_path: str) -> None:
        """Write the default configuration to a YAML file."""
        default: dict = {
            "detection": {
                "model": "yolov8m",
                "confidence": 0.5,
                "iou": 0.45,
                "device": "cuda",
                "classes": None,
            },
            "cropping": {
                "output_size": [720, 720],
                "aspect_ratio": "square",
                "padding": 0.1,
                "smooth": True,
                "fill_missing": True,
            },
            "output": {
                "codec": "libx265",
                "crf": 18,
                "preset": "slow",
                "fps": None,
                "include_audio": True,
            },
            "processing": {
                "batch_workers": 4,
                "skip_existing": True,
                "resume_on_error": True,
                "log_level": "INFO",
            },
        }
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as fh:
            yaml.dump(default, fh, default_flow_style=False, sort_keys=False)
