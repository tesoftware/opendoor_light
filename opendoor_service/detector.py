from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DetectionBox:
    class_name: str
    confidence: float


@dataclass(frozen=True)
class DetectionResult:
    has_person: bool
    person_count: int
    max_confidence: float
    detections: list[DetectionBox]
    annotated_frame: np.ndarray | None


class PersonDetector:
    def __init__(self, model_path: str, confidence: float, image_size: int) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "缺少 ultralytics 依赖，请先执行: pip install -r requirements.txt"
            ) from exc

        self.model = YOLO(model_path)
        self.confidence = confidence
        self.image_size = image_size

    def detect(self, frame: np.ndarray) -> DetectionResult:
        results = self.model.predict(
            frame,
            conf=self.confidence,
            imgsz=self.image_size,
            verbose=False,
            device="cpu",
        )
        person_count = 0
        max_confidence = 0.0
        detections: list[DetectionBox] = []
        annotated_frame: np.ndarray | None = None

        for result in results:
            names = result.names or {}
            boxes = result.boxes
            if annotated_frame is None:
                annotated_frame = result.plot()
            if boxes is None:
                continue

            for box in boxes:
                class_id = int(box.cls[0])
                class_name = names.get(class_id, str(class_id))
                confidence = float(box.conf[0])
                detections.append(
                    DetectionBox(class_name=class_name, confidence=confidence)
                )
                if class_name == "person":
                    person_count += 1
                    max_confidence = max(max_confidence, confidence)

        return DetectionResult(
            has_person=person_count > 0,
            person_count=person_count,
            max_confidence=max_confidence,
            detections=detections,
            annotated_frame=annotated_frame,
        )

