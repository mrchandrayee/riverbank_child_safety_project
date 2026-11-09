from ultralytics import YOLO

class PersonTracker:
    def __init__(self, model, confidence=.35, iou=.5, image_size=640,
                 device="auto", classes=(0,), tracker="bytetrack.yaml"):
        self.model = YOLO(model)
        self.confidence = confidence
        self.iou = iou
        self.image_size = image_size
        self.device = device
        self.classes = list(classes) if classes is not None else None
        self.tracker = tracker

    def update(self, frame):
        kwargs = dict(source=frame, conf=self.confidence, iou=self.iou,
                      imgsz=self.image_size, persist=True, verbose=False,
                      tracker=self.tracker)
        if self.device != "auto":
            kwargs["device"] = self.device
        if self.classes is not None:
            kwargs["classes"] = self.classes
        result = self.model.track(**kwargs)[0]
        tracks = []
        if result.boxes is None:
            return tracks
        for box in result.boxes:
            if box.id is None:
                continue
            cls_id = int(box.cls[0])
            tracks.append({
                "track_id": int(box.id[0]),
                "class_id": cls_id,
                "class_name": str(result.names.get(cls_id, cls_id)),
                "confidence": float(box.conf[0]),
                "bbox": tuple(float(v) for v in box.xyxy[0].tolist())
            })
        return tracks
