import cv2, logging
from .tracking import PersonTracker
from .monitor import RiverbankMonitor
from .geometry import scale_polygon
from .visualizer import draw_monitor
from .alerts import TelegramAlerter

logger=logging.getLogger(__name__)

class RiverbankPipeline:
    def __init__(self,cfg,frame_size):
        self.cfg=cfg; w,h=frame_size
        self.polygons={name:scale_polygon(cfg["zones"][name]["polygon"],w,h) for name in ("near","danger")}
        m=cfg.get("monitor",{})
        self.tracker=PersonTracker(cfg.get("model","yolo11n.pt"),cfg.get("confidence",.35),
            cfg.get("iou",.5),cfg.get("image_size",640),cfg.get("device","auto"),
            cfg.get("classes",[0]),cfg.get("tracker","bytetrack.yaml"))
        self.monitor=RiverbankMonitor(near_polygon=self.polygons["near"],danger_polygon=self.polygons["danger"],
            classes=tuple(m.get("classes",["person"])),fps=float(m.get("fps",10)),
            near_seconds=float(m.get("near_seconds",3)),danger_seconds=float(m.get("danger_seconds",1)),
            max_speed_px_s=float(m.get("max_speed_px_s",46)),loiter_radius_px=float(m.get("loiter_radius_px",260)),
            grace_frames=int(m.get("grace_frames",15)),anchor=m.get("anchor","bottom"))
        self.alerter=TelegramAlerter(cfg.get("alerts",{}).get("telegram",{}))
        self.frame_index=0; self.last_events=[]
    def process(self,frame):
        self.frame_index+=1
        tracks=self.tracker.update(frame)
        events=self.monitor.update(tracks,frame_index=self.frame_index)
        vis=draw_monitor(frame,self.monitor,self.polygons,self.cfg.get("monitor",{}))
        for event in events:
            logger.warning("Riverbank %s %s track=%s loiter=%.1fs speed=%.1f",
                event.level,event.kind,event.track_id,event.loiter_seconds,event.speed_px_s)
            self.alerter.send_event(event,vis)
        self.last_events=events
        return vis
