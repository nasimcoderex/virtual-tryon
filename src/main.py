"""PerfectCrop CLI entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from typing import Dict, Optional

# Make sure src/ is importable when run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import ConfigManager
from src.cropper import VideoCropper
from src.detector import YOLODetector
from src.ffmpeg_handler import FFmpegHandler
from src.logger import Logger
from src.processor import VideoProcessor
from src.scene_detector import SceneDetector
from src.utils import (
    create_output_dir,
    format_duration,
    progress_bar,
    validate_video_file,
)


# ---------------------------------------------------------------------------
class PerfectCropPipeline:
    """End-to-end detection → analysis → crop → encode pipeline."""

    def __init__(self, config_path: Optional[str] = None) -> None:
        self.cfg_manager = ConfigManager(config_path)
        self.cfg = self.cfg_manager.config

    # ------------------------------------------------------------------
    def process_video(
        self,
        video_path: str,
        output_path: str,
        export_metadata: bool = True,
    ) -> Dict:
        start = time.time()
        stem = os.path.splitext(os.path.basename(video_path))[0]
        out_dir = os.path.dirname(os.path.abspath(output_path))
        create_output_dir(out_dir)
        create_output_dir("logs")

        logger = Logger(stem, log_dir="logs", level=self.cfg.processing.log_level)
        logger.info(f"Starting PerfectCrop pipeline for: {video_path}")

        # ── Validate ────────────────────────────────────────────────────
        if not validate_video_file(video_path):
            raise FileNotFoundError(f"Video not found or unsupported: {video_path}")

        if not FFmpegHandler.check_ffmpeg():
            raise EnvironmentError("FFmpeg is not installed or not on PATH.")

        # ── Load video metadata ─────────────────────────────────────────
        processor = VideoProcessor(video_path)
        meta = processor.get_metadata()
        logger.info(
            f"Video: {meta['width']}×{meta['height']} @ {meta['fps']} fps "
            f"| {meta['total_frames']} frames | {format_duration(meta['duration'])}"
        )

        # ── Detect ──────────────────────────────────────────────────────
        det_cfg = self.cfg.detection
        logger.info(f"Loading YOLO model: {det_cfg.model} on {det_cfg.device}")
        detector = YOLODetector(model_name=det_cfg.model, device=det_cfg.device)
        detector.load_model()

        logger.info("Running detection on all frames …")
        total = meta["total_frames"]

        def _progress(cur: int, tot: int) -> None:
            progress_bar(cur, tot, prefix="Detecting")

        detections = detector.detect_video(
            video_path,
            confidence=det_cfg.confidence,
            target_classes=det_cfg.classes,
            progress_callback=_progress,
        )

        detected = sum(1 for v in detections.values() if v)
        logger.info(f"Detected objects in {detected}/{total} frames")

        if detected == 0:
            logger.warning("No objects detected — output will be uncropped centre crop.")

        # ── Crop bounds ─────────────────────────────────────────────────
        crop_cfg = self.cfg.cropping
        crop_size = tuple(crop_cfg.output_size)  # (w, h)
        cropper = VideoCropper(
            detections,
            crop_size=crop_size,
            padding=crop_cfg.padding,
        )
        x1, y1, x2, y2 = cropper.get_crop_bounds(meta["width"], meta["height"])
        cx, cy = cropper.get_center()
        logger.info(
            f"Crop window: ({x1},{y1})→({x2},{y2})  centre=({cx:.1f},{cy:.1f})"
        )

        # ── Write cropped frames to temp dir ────────────────────────────
        out_cfg = self.cfg.output
        fps = out_cfg.fps or meta["fps"]

        with tempfile.TemporaryDirectory(prefix="perfectcrop_") as tmp:
            frame_count = 0
            logger.info("Writing cropped frames …")
            for fid, frame in processor.get_frames_iterator():
                cropped = cropper.crop_frame(frame, x1, y1, x2, y2)
                frame_path = os.path.join(tmp, f"frame_{fid:06d}.jpg")
                import cv2
                cv2.imwrite(frame_path, cropped, [cv2.IMWRITE_JPEG_QUALITY, 95])
                frame_count += 1
                progress_bar(fid + 1, total, prefix="Cropping ")

            processor.close()
            logger.info(f"Encoded {frame_count} frames")

            # ── Encode ──────────────────────────────────────────────────
            no_audio_path = output_path
            if out_cfg.include_audio:
                no_audio_path = output_path.replace(".mp4", "_noaudio.mp4")

            pattern = os.path.join(tmp, "frame_%06d.jpg")
            logger.info(f"Encoding video with {out_cfg.codec} CRF={out_cfg.crf} …")
            FFmpegHandler.write_video_from_frames(
                pattern,
                no_audio_path,
                fps=fps,
                codec=out_cfg.codec,
                crf=out_cfg.crf,
                preset=out_cfg.preset,
            )

        # ── Mux audio ───────────────────────────────────────────────────
        if out_cfg.include_audio:
            try:
                FFmpegHandler.mux_audio(no_audio_path, video_path, output_path)
                os.remove(no_audio_path)
                logger.info("Audio muxed successfully")
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"Audio mux failed ({exc}), keeping video-only output")
                os.rename(no_audio_path, output_path)

        elapsed = round(time.time() - start, 2)
        logger.info(f"Done in {format_duration(elapsed)}  →  {output_path}")

        # ── Export metadata ─────────────────────────────────────────────
        metrics = {
            "video": meta,
            "crop": {
                "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                "center_x": round(cx, 2),
                "center_y": round(cy, 2),
                "output_size": list(crop_size),
            },
            "detection": {
                "model": det_cfg.model,
                "confidence": det_cfg.confidence,
                "total_frames": total,
                "detected_frames": detected,
            },
            "elapsed_seconds": elapsed,
        }

        if export_metadata:
            base = os.path.splitext(output_path)[0]
            det_path = f"{base}_detections.json"
            meta_path = f"{base}_metadata.json"
            detector.save_detections(detections, det_path)
            logger.set_report_data(metrics)
            logger.save_report(meta_path)
            logger.info(f"Detections → {det_path}")
            logger.info(f"Metadata   → {meta_path}")

        return {
            "success": True,
            "output_path": output_path,
            "elapsed_time": elapsed,
            "metrics": metrics,
        }


# ---------------------------------------------------------------------------
def _cmd_crop(args: argparse.Namespace) -> None:
    pipeline = PerfectCropPipeline(args.config)
    result = pipeline.process_video(
        args.video,
        args.output,
        export_metadata=not args.no_metadata,
    )
    print(f"\n✅  Output: {result['output_path']}  ({result['elapsed_time']}s)")


def _cmd_detect(args: argparse.Namespace) -> None:
    cfg = ConfigManager(args.config).config.detection
    detector = YOLODetector(model_name=cfg.model, device=cfg.device)
    detector.load_model()
    detections = detector.detect_video(
        args.video,
        confidence=args.confidence or cfg.confidence,
        progress_callback=lambda c, t: progress_bar(c, t, "Detecting"),
    )
    output = args.output or (os.path.splitext(args.video)[0] + "_detections.json")
    detector.save_detections(detections, output)
    print(f"\n✅  Detections saved → {output}")


def _cmd_scenes(args: argparse.Namespace) -> None:
    sd = SceneDetector(args.video, threshold=args.threshold)
    scenes = sd.detect_scenes()
    output = args.output or (os.path.splitext(args.video)[0] + "_scenes.json")
    with open(output, "w", encoding="utf-8") as fh:
        json.dump(scenes, fh, indent=2)
    print(f"\n✅  {len(scenes)} scenes detected → {output}")


def _cmd_config(args: argparse.Namespace) -> None:
    ConfigManager().save_default_config(args.output)
    print(f"✅  Default config written → {args.output}")


# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="perfectcrop",
        description="PerfectCrop — YOLO-powered video auto-cropping",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # crop
    p_crop = sub.add_parser("crop", help="Detect objects and crop video")
    p_crop.add_argument("video", help="Input video path")
    p_crop.add_argument("--output", "-o", required=True, help="Output video path")
    p_crop.add_argument("--confidence", "-c", type=float, help="Detection confidence")
    p_crop.add_argument("--size", nargs=2, type=int, metavar=("W", "H"), help="Crop size")
    p_crop.add_argument("--config", help="Path to YAML config file")
    p_crop.add_argument("--no-metadata", action="store_true", help="Skip metadata export")
    p_crop.set_defaults(func=_cmd_crop)

    # detect
    p_det = sub.add_parser("detect", help="Run detection only (no crop)")
    p_det.add_argument("video", help="Input video path")
    p_det.add_argument("--output", "-o", help="Output JSON path")
    p_det.add_argument("--confidence", "-c", type=float, help="Detection confidence")
    p_det.add_argument("--config", help="Path to YAML config file")
    p_det.set_defaults(func=_cmd_detect)

    # scenes
    p_sc = sub.add_parser("scenes", help="Detect scene changes")
    p_sc.add_argument("video", help="Input video path")
    p_sc.add_argument("--output", "-o", help="Output JSON path")
    p_sc.add_argument("--threshold", type=float, default=20.0, help="Scene change threshold")
    p_sc.set_defaults(func=_cmd_scenes)

    # config
    p_cfg = sub.add_parser("config", help="Generate default config file")
    p_cfg.add_argument("--output", "-o", default="config.yaml", help="Output YAML path")
    p_cfg.set_defaults(func=_cmd_config)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
