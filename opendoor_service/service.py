from __future__ import annotations

import logging
import time
from datetime import datetime

import numpy as np

from .action import LightAction
from .brightness import is_low_brightness
from .camera import Camera
from .config import Settings
from .detector import DetectionResult, PersonDetector
from .time_window import is_in_time_window


class OpenDoorService:
    def __init__(
        self,
        settings: Settings,
        camera: Camera,
        detector: PersonDetector,
        light_action: LightAction,
        logger: logging.Logger,
    ) -> None:
        self.settings = settings
        self.camera = camera
        self.detector = detector
        self.light_action = light_action
        self.logger = logger
        self.last_success_at: datetime | None = None
        self.skip_detection_cycles_remaining = 0

    def run(self) -> None:
        self.logger.info("开门识别联动服务启动")
        self.logger.info(
            "检测间隔=%ss, 确认次数=%s, 冷却=%ss, 送达后跳过检测次数=%s, debug=%s, 每次检测重连摄像头=%s",
            self.settings.idle_interval_seconds,
            self.settings.confirm_required_count,
            self.settings.cooldown_seconds,
            self.settings.skip_detection_cycles_after_action,
            self.settings.debug,
            self.settings.camera_reconnect_each_read,
        )
        self.logger.info(
            "开灯脚本配置: path=%s, timeout=%ss",
            self.settings.light_on_script_path,
            self.settings.light_on_timeout_seconds,
        )

        try:
            while True:
                self.run_idle_cycle()
                time.sleep(self.settings.idle_interval_seconds)
        except KeyboardInterrupt:
            self.logger.info("收到退出信号，服务停止")
        finally:
            self.camera.release()

    def run_idle_cycle(self) -> None:
        if not self._is_active_time():
            if self.skip_detection_cycles_remaining > 0:
                self.skip_detection_cycles_remaining = 0
            if self.settings.debug:
                self.logger.debug(
                    "当前不在服务生效时间段内，跳过检测: window=%s-%s",
                    self.settings.active_start,
                    self.settings.active_end,
                )
            return

        if self.skip_detection_cycles_remaining > 0:
            if self.settings.debug:
                self.logger.debug(
                    "开灯指令已送达，跳过本轮检测，剩余跳过次数=%s",
                    self.skip_detection_cycles_remaining,
                )
            self.skip_detection_cycles_remaining -= 1
            return

        frame = self.camera.read_frame()
        if frame is None:
            self.logger.warning("本轮未获取到画面，跳过")
            return

        detection = self._detect_person(frame, "主循环检测")
        if detection is None:
            return

        self.logger.info(
            "主循环检测: has_person=%s, count=%s, confidence=%.3f",
            detection.has_person,
            detection.person_count,
            detection.max_confidence,
        )

        if not detection.has_person:
            return

        if self._is_in_cooldown():
            self.logger.info("当前处于冷却期，跳过本次触发")
            return

        if self.settings.debug:
            self.camera.save_frame(frame, self.settings.pic_dir, "person_detected")

        self._handle_trigger(frame)

    def _handle_trigger(self, initial_frame: np.ndarray) -> None:
        now = datetime.now()
        if not self._is_active_time(now):
            self.logger.info(
                "当前时间不在触发时间段内: now=%s, window=%s-%s",
                now.strftime("%H:%M"),
                self.settings.active_start,
                self.settings.active_end,
            )
            return

        low_brightness, brightness_value = is_low_brightness(
            initial_frame,
            self.settings.brightness_threshold,
        )
        self.logger.info(
            "亮度检测: value=%.2f, threshold=%.2f, low=%s",
            brightness_value,
            self.settings.brightness_threshold,
            low_brightness,
        )

        if self.settings.debug:
            self.camera.save_frame(initial_frame, self.settings.pic_dir, "brightness_check")

        if not low_brightness:
            self.logger.info("高亮度,无需开灯")
            return

        if not self._confirm_consecutive_person():
            self.logger.info("未连续检测到有人，退出触发状态")
            return

        self.logger.info("确认可以发送开灯")
        if self.light_action.turn_on():
            self.last_success_at = datetime.now()
            self.skip_detection_cycles_remaining = (
                self.settings.skip_detection_cycles_after_action
            )

    def _confirm_consecutive_person(self) -> bool:
        for attempt in range(1, self.settings.confirm_required_count + 1):
            if attempt > 1:
                time.sleep(self.settings.confirm_interval_seconds)

            frame = self.camera.read_frame()
            if frame is None:
                self.logger.warning("连续确认第 %s 次抓帧失败", attempt)
                return False

            detection = self._detect_person(frame, f"连续确认 {attempt}/{self.settings.confirm_required_count}")
            if detection is None:
                return False

            self.logger.info(
                "连续确认 %s/%s: has_person=%s, count=%s, confidence=%.3f",
                attempt,
                self.settings.confirm_required_count,
                detection.has_person,
                detection.person_count,
                detection.max_confidence,
            )

            if self.settings.debug:
                self.camera.save_frame(frame, self.settings.pic_dir, f"confirm_{attempt}")

            if not detection.has_person:
                return False

        return True

    def _detect_person(self, frame: np.ndarray, context: str) -> DetectionResult | None:
        try:
            detection = self.detector.detect(frame)
        except Exception:
            self.logger.exception("人形识别失败")
            return None

        if self.settings.debug:
            result_text = "有人" if detection.has_person else "无人"
            detected_objects = self._format_detected_objects(detection)
            self.logger.debug(
                "debug检测结果: context=%s, result=%s, count=%s, confidence=%.3f, objects=%s",
                context,
                result_text,
                detection.person_count,
                detection.max_confidence,
                detected_objects,
            )
            if self.settings.debug_save_detection_frames:
                prefix = context.replace(" ", "_").replace("/", "_")
                self.camera.save_frame(frame, self.settings.pic_dir, f"{prefix}_raw")
                if detection.annotated_frame is not None:
                    self.camera.save_frame(
                        detection.annotated_frame,
                        self.settings.pic_dir,
                        f"{prefix}_annotated",
                    )

        return detection

    def _format_detected_objects(self, detection: DetectionResult) -> str:
        if not detection.detections:
            return "none"

        sorted_detections = sorted(
            detection.detections,
            key=lambda item: item.confidence,
            reverse=True,
        )
        top_items = sorted_detections[:5]
        return ",".join(
            f"{item.class_name}:{item.confidence:.3f}" for item in top_items
        )

    def _is_active_time(self, now: datetime | None = None) -> bool:
        current = now or datetime.now()
        return is_in_time_window(
            current,
            self.settings.active_start,
            self.settings.active_end,
        )

    def _is_in_cooldown(self) -> bool:
        if self.last_success_at is None:
            return False
        elapsed = (datetime.now() - self.last_success_at).total_seconds()
        return elapsed < self.settings.cooldown_seconds

