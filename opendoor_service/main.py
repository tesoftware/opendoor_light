from __future__ import annotations

from .action import LightAction
from .camera import Camera
from .config import Settings
from .detector import PersonDetector
from .logging_setup import setup_logging
from .service import OpenDoorService


def main() -> None:
    settings = Settings.from_env()
    logger = setup_logging(settings.debug, settings.log_dir)

    camera = Camera(
        rtsp_url=settings.rtsp_url,
        open_timeout_seconds=settings.camera_open_timeout_seconds,
        read_retries=settings.frame_read_retries,
        reconnect_each_read=settings.camera_reconnect_each_read,
        logger=logger,
    )
    detector = PersonDetector(
        model_path=settings.model_path,
        confidence=settings.person_confidence,
        image_size=settings.yolo_image_size,
    )
    light_action = LightAction(settings=settings, logger=logger)
    service = OpenDoorService(
        settings=settings,
        camera=camera,
        detector=detector,
        light_action=light_action,
        logger=logger,
    )
    service.run()


if __name__ == "__main__":
    main()

