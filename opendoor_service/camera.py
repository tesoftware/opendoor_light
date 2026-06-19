from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np


class Camera:
    def __init__(
        self,
        rtsp_url: str,
        open_timeout_seconds: int,
        read_retries: int,
        reconnect_each_read: bool,
        logger: logging.Logger,
    ) -> None:
        self.rtsp_url = rtsp_url
        self.open_timeout_seconds = open_timeout_seconds
        self.read_retries = read_retries
        self.reconnect_each_read = reconnect_each_read
        self.logger = logger
        self._capture: cv2.VideoCapture | None = None

    def read_frame(self) -> np.ndarray | None:
        if self.reconnect_each_read:
            self.reconnect()

        capture = self._get_capture()
        if capture is None:
            return None

        for attempt in range(1, self.read_retries + 1):
            ok, frame = capture.read()
            if ok and frame is not None:
                return frame
            self.logger.warning("抓帧失败，尝试重连: %s/%s", attempt, self.read_retries)
            self.reconnect()
            capture = self._get_capture()
            if capture is None:
                return None

        return None

    def save_frame(self, frame: np.ndarray, directory: Path, prefix: str) -> Path | None:
        directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = directory / f"{prefix}_{timestamp}.jpg"
        if not cv2.imwrite(str(path), frame):
            self.logger.warning("截图保存失败: %s", path)
            return None
        self.logger.debug("截图已保存: %s", path)
        return path

    def release(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def reconnect(self) -> None:
        self.release()

    def _get_capture(self) -> cv2.VideoCapture | None:
        if self._capture is not None and self._capture.isOpened():
            return self._capture

        capture = cv2.VideoCapture(self.rtsp_url, cv2.CAP_FFMPEG)
        timeout_ms = self.open_timeout_seconds * 1000
        capture.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout_ms)
        capture.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout_ms)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not capture.isOpened():
            self.logger.error("无法连接摄像机 RTSP")
            capture.release()
            return None

        self._capture = capture
        return self._capture

