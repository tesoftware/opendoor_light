import logging
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from opendoor_service.action import LightAction
from opendoor_service.config import Settings


def quiet_logger() -> logging.Logger:
    logger = logging.getLogger("test-light-action")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    logger.propagate = False
    return logger


class LightActionTest(unittest.TestCase):
    def test_turn_on_runs_light_on_script(self) -> None:
        settings = Settings(
            rtsp_url="rtsp://example",
            debug=False,
            pic_dir=Path("./pic"),
            log_dir=Path("./log"),
            model_path="yolov8n.pt",
            person_confidence=0.5,
            yolo_image_size=640,
            debug_save_detection_frames=False,
            brightness_threshold=80,
            idle_interval_seconds=10,
            confirm_interval_seconds=1,
            confirm_required_count=3,
            cooldown_seconds=60,
            active_start="17:00",
            active_end="20:00",
            camera_open_timeout_seconds=10,
            frame_read_retries=3,
            camera_reconnect_each_read=True,
            light_on_script_path="./opendoor_service/light_on.py",
            light_on_timeout_seconds=120,
            skip_detection_cycles_after_action=100,
        )
        completed = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"code": 200, "message": "ok"}',
            stderr="",
        )

        with patch("opendoor_service.action.subprocess.run", return_value=completed) as run:
            action = LightAction(settings, quiet_logger())
            self.assertTrue(action.turn_on())

        run.assert_called_once()
        args = run.call_args.args[0]
        self.assertTrue(args[1].endswith("opendoor_service/light_on.py"))

    def test_turn_on_fails_when_script_returns_error(self) -> None:
        settings = Settings(
            rtsp_url="rtsp://example",
            debug=False,
            pic_dir=Path("./pic"),
            log_dir=Path("./log"),
            model_path="yolov8n.pt",
            person_confidence=0.5,
            yolo_image_size=640,
            debug_save_detection_frames=False,
            brightness_threshold=80,
            idle_interval_seconds=10,
            confirm_interval_seconds=1,
            confirm_required_count=3,
            cooldown_seconds=60,
            active_start="17:00",
            active_end="20:00",
            camera_open_timeout_seconds=10,
            frame_read_retries=3,
            camera_reconnect_each_read=True,
            light_on_script_path="./opendoor_service/light_on.py",
            light_on_timeout_seconds=120,
            skip_detection_cycles_after_action=100,
        )
        completed = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="failed",
        )

        with patch("opendoor_service.action.subprocess.run", return_value=completed):
            action = LightAction(settings, quiet_logger())
            self.assertFalse(action.turn_on())


if __name__ == "__main__":
    unittest.main()

