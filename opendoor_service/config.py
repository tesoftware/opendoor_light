from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: str | Path = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ[key] = value


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


@dataclass(frozen=True)
class Settings:
    rtsp_url: str
    debug: bool
    pic_dir: Path
    log_dir: Path
    model_path: str
    person_confidence: float
    yolo_image_size: int
    debug_save_detection_frames: bool
    brightness_threshold: float
    idle_interval_seconds: int
    confirm_interval_seconds: int
    confirm_required_count: int
    cooldown_seconds: int
    active_start: str
    active_end: str
    camera_open_timeout_seconds: int
    frame_read_retries: int
    camera_reconnect_each_read: bool
    light_on_script_path: str
    light_on_timeout_seconds: int
    skip_detection_cycles_after_action: int

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            rtsp_url=os.getenv(
                "RTSP_URL",
                "rtsp://admin:123456@192.168.3.91:554/stream",
            ),
            debug=_get_bool("DEBUG", False),
            pic_dir=Path(os.getenv("PIC_DIR", "./pic")),
            log_dir=Path(os.getenv("LOG_DIR", "./log")),
            model_path=os.getenv("MODEL_PATH", "yolov8n.pt"),
            person_confidence=_get_float("PERSON_CONFIDENCE", 0.5),
            yolo_image_size=_get_int("YOLO_IMAGE_SIZE", 640),
            debug_save_detection_frames=_get_bool("DEBUG_SAVE_DETECTION_FRAMES", True),
            brightness_threshold=_get_float("BRIGHTNESS_THRESHOLD", 80.0),
            idle_interval_seconds=_get_int("IDLE_INTERVAL_SECONDS", 10),
            confirm_interval_seconds=_get_int("CONFIRM_INTERVAL_SECONDS", 1),
            confirm_required_count=_get_int("CONFIRM_REQUIRED_COUNT", 3),
            cooldown_seconds=_get_int("COOLDOWN_SECONDS", 60),
            active_start=os.getenv("ACTIVE_START", "17:00"),
            active_end=os.getenv("ACTIVE_END", "20:00"),
            camera_open_timeout_seconds=_get_int("CAMERA_OPEN_TIMEOUT_SECONDS", 10),
            frame_read_retries=_get_int("FRAME_READ_RETRIES", 3),
            camera_reconnect_each_read=_get_bool("CAMERA_RECONNECT_EACH_READ", True),
            light_on_script_path=os.getenv(
                "LIGHT_ON_SCRIPT_PATH",
                "./opendoor_service/light_on.py",
            ),
            light_on_timeout_seconds=_get_int("LIGHT_ON_TIMEOUT_SECONDS", 120),
            skip_detection_cycles_after_action=_get_int(
                "SKIP_DETECTION_CYCLES_AFTER_ACTION",
                100,
            ),
        )

