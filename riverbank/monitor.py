import logging, math
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple, List
from .geometry import anchor_xy, point_in_polygon
from .events import RiverbankEvent

logger = logging.getLogger(__name__)
LEVEL_NEAR = "near"
LEVEL_DANGER = "danger"

@dataclass
class RiverbankMonitor:
    near_polygon: list
    danger_polygon: list
    classes: tuple = ("person",)
    fps: float = 10.0
    near_seconds: float = 3.0
    danger_seconds: float = 1.0
    max_speed_px_s: float = 46.0
    loiter_radius_px: float = 260.0
    grace_frames: int = 15
    anchor: str = "bottom"
    near_since: Dict[int, int] = field(default_factory=dict)
    danger_since: Dict[int, int] = field(default_factory=dict)
    grace_near: Dict[int, int] = field(default_factory=dict)
    grace_danger: Dict[int, int] = field(default_factory=dict)
    loiter_near: Dict[int, float] = field(default_factory=dict)
    loiter_danger: Dict[int, float] = field(default_factory=dict)
    home_near: Dict[int, tuple] = field(default_factory=dict)
    home_danger: Dict[int, tuple] = field(default_factory=dict)
    centers: Dict[int, tuple] = field(default_factory=dict)
    prev_now: Optional[float] = None
    alerted_near: set = field(default_factory=set)
    alerted_danger: set = field(default_factory=set)
    last_track: Dict[int, dict] = field(default_factory=dict)
    labels: Dict[int, str] = field(default_factory=dict)
    remaining: Dict[int, float] = field(default_factory=dict)
    speeds: Dict[int, float] = field(default_factory=dict)

    def update(self, tracks, now=None, frame_index=None):
        if frame_index is None:
            frame_index = 1 if not self.last_track else max(self.last_track.values(), key=lambda x:x.get("frame_index",0)).get("frame_index",0)+1
        if now is None:
            now = frame_index / max(1.0, self.fps)
        dt = 1.0 / max(1.0, self.fps) if self.prev_now is None else max(1e-3, float(now)-self.prev_now)
        self.prev_now = float(now)
        present_near, present_danger = {}, {}
        events = []
        for track in tracks:
            tid = int(track["track_id"])
            if track.get("class_name", "person") not in self.classes:
                continue
            self.last_track[tid] = {**track, "frame_index": frame_index}
            center = anchor_xy(track["bbox"], "center")
            prev = self.centers.get(tid)
            speed = 0.0 if prev is None else math.hypot(center[0]-prev[0], center[1]-prev[1]) / dt
            self.centers[tid] = center
            self.speeds[tid] = speed
            anchor = anchor_xy(track["bbox"], self.anchor)
            if point_in_polygon(anchor, self.near_polygon):
                present_near[tid] = track
            if point_in_polygon(anchor, self.danger_polygon):
                present_danger[tid] = track
        for tid, track in present_near.items():
            if tid not in present_danger:
                elapsed, playing = self._accumulate(tid, track, speed=self.speeds.get(tid,0),
                    dt=dt, loiter=self.loiter_near, home=self.home_near)
                self._tick_level(tid, track, LEVEL_NEAR, elapsed, playing, self.near_seconds, frame_index, events)
            else:
                self._drop_near(tid)
        for tid, track in present_danger.items():
            elapsed, playing = self._accumulate(tid, track, speed=self.speeds.get(tid,0),
                dt=dt, loiter=self.loiter_danger, home=self.home_danger)
            self._tick_level(tid, track, LEVEL_DANGER, elapsed, playing, self.danger_seconds, frame_index, events)
            self._drop_near(tid)
        events.extend(self._tick_missing(self.last_track, present_near, present_danger, frame_index))
        return events

    def _accumulate(self, tid, track, speed, dt, loiter, home):
        center = anchor_xy(track["bbox"], "center")
        if speed > self.max_speed_px_s:
            loiter[tid] = 0.0
            home.pop(tid, None)
            return 0.0, False
        spot = home.get(tid)
        if spot is None:
            home[tid] = center
            loiter[tid] = loiter.get(tid, 0.0) + dt
            return loiter[tid], True
        if math.hypot(center[0]-spot[0], center[1]-spot[1]) > self.loiter_radius_px:
            home[tid] = center
            loiter[tid] = 0.0
            return 0.0, True
        loiter[tid] = loiter.get(tid, 0.0) + dt
        return loiter[tid], True

    def _tick_level(self, tid, track, level, elapsed, playing, threshold, frame_index, events):
        alerted = self.alerted_near if level == LEVEL_NEAR else self.alerted_danger
        if playing and elapsed >= threshold and tid not in alerted:
            alerted.add(tid)
            kind = "enter"
            logger.info("riverbank %s enter track=%s loiter=%.1fs speed=%.1f", level, tid, elapsed, self.speeds.get(tid,0))
            events.append(self._event(track, kind, level, frame_index, elapsed))
        if tid in alerted:
            self.remaining[tid] = max(0.0, threshold-elapsed)
            self.labels[tid] = "DANGER" if level == LEVEL_DANGER else "NEAR"
        elif playing:
            self.remaining[tid] = max(0.0, threshold-elapsed)
            self.labels[tid] = f"WATCH {level.upper()}"

    def _tick_missing(self, last_tracks, present_near, present_danger, frame_index):
        events=[]
        for tid in list(self.near_since):
            if tid not in present_near:
                self.grace_near[tid]=self.grace_near.get(tid,0)+1
                if self.grace_near[tid] > self.grace_frames:
                    if tid in self.alerted_near:
                        events.append(self._leave(tid, LEVEL_NEAR, frame_index))
                    self._drop_near(tid)
        for tid in list(self.danger_since):
            if tid not in present_danger:
                self.grace_danger[tid]=self.grace_danger.get(tid,0)+1
                if self.grace_danger[tid] > self.grace_frames:
                    if tid in self.alerted_danger:
                        events.append(self._leave(tid, LEVEL_DANGER, frame_index))
                    self._drop_danger(tid)
        return events

    def _leave(self, tid, level, frame_index):
        track=self.last_track.get(tid,{})
        alerted=self.alerted_near if level==LEVEL_NEAR else self.alerted_danger
        alerted.discard(tid)
        logger.info("riverbank %s leave track=%s frame=%s",level,tid,frame_index)
        return self._event(track,"leave",level,frame_index,0.0)

    def _event(self, track, kind, level, frame_index, loiter):
        return RiverbankEvent(track_id=int(track.get("track_id",-1)),kind=kind,level=level,
            frame_index=frame_index,class_id=int(track.get("class_id",0)),
            class_name=str(track.get("class_name","person")),
            confidence=float(track.get("confidence",0)),bbox=tuple(track.get("bbox",(0,0,0,0))),
            loiter_seconds=float(loiter),speed_px_s=float(self.speeds.get(int(track.get("track_id",-1)),0)))

    def _drop_near(self, tid):
        for d in (self.near_since,self.grace_near,self.loiter_near,self.home_near):
            d.pop(tid,None)
        self.remaining.pop(tid,None); self.labels.pop(tid,None); self.alerted_near.discard(tid)

    def _drop_danger(self, tid):
        for d in (self.danger_since,self.grace_danger,self.loiter_danger,self.home_danger):
            d.pop(tid,None)
        self.alerted_danger.discard(tid)

    def status(self):
        near_n=len(self.near_since); danger_n=len(self.danger_since)
        if self.alerted_danger or danger_n: return "danger",near_n,danger_n
        if self.alerted_near or near_n: return "near",near_n,danger_n
        return "clear",0,0

    @property
    def near_ids(self): return set(self.near_since)
    @property
    def danger_ids(self): return set(self.danger_since)
