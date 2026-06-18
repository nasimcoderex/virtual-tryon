"""Logging system for PerfectCrop."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict


class Logger:
    """File + console logger with JSON report export."""

    def __init__(
        self,
        name: str,
        log_dir: str = "logs",
        level: str = "INFO",
    ) -> None:
        self.name = name
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"{name}_{timestamp}.log")

        self._logger = logging.getLogger(f"perfectcrop.{name}.{timestamp}")
        self._logger.setLevel(getattr(logging, level.upper(), logging.INFO))
        self._logger.propagate = False

        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )

        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(fmt)
        self._logger.addHandler(fh)

        ch = logging.StreamHandler()
        ch.setFormatter(fmt)
        self._logger.addHandler(ch)

        self._log_file = log_file
        self._report_data: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    def info(self, msg: str) -> None:
        self._logger.info(msg)

    def warning(self, msg: str) -> None:
        self._logger.warning(msg)

    def error(self, msg: str) -> None:
        self._logger.error(msg)

    def debug(self, msg: str) -> None:
        self._logger.debug(msg)

    # ------------------------------------------------------------------
    def set_report_data(self, data: Dict[str, Any]) -> None:
        self._report_data.update(data)

    def save_report(self, output_path: str) -> None:
        """Export collected metadata as a JSON file."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        report = {
            "generated_at": datetime.now().isoformat(),
            "log_file": self._log_file,
            **self._report_data,
        }
        with open(output_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, default=str)
        self.info(f"Report saved → {output_path}")
