from dataclasses import dataclass

@dataclass
class RiverbankEvent:
    track_id: int
    kind: str
    level: str
    frame_index: int
    class_id: int = 0
    class_name: str = "person"
    confidence: float = 0.0
    bbox: tuple = (0.0, 0.0, 0.0, 0.0)
    loiter_seconds: float = 0.0
    speed_px_s: float = 0.0
