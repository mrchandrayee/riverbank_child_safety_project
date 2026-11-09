import argparse,logging
from pathlib import Path
import cv2
from .config import load_config,validate_config
from .pipeline import RiverbankPipeline

def main():
    ap=argparse.ArgumentParser(description="Riverbank Child Safety AI Monitor")
    ap.add_argument("--source",default=None,help="video path, webcam index, or RTSP URL")
    ap.add_argument("--config",default="configs/default.yaml")
    args=ap.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg=validate_config(load_config(args.config))
    source=args.source if args.source is not None else "0"
    source=int(source) if str(source).isdigit() else source
    cap=cv2.VideoCapture(source)
    if not cap.isOpened(): raise SystemExit(f"Cannot open video source: {source}")
    ok,frame=cap.read()
    if not ok: raise SystemExit("No frame received from video source")
    h,w=frame.shape[:2]; pipeline=RiverbankPipeline(cfg,(w,h))
    fps=cap.get(cv2.CAP_PROP_FPS) or 25
    out=None
    if cfg.get("save_video",True):
        folder=Path(cfg.get("output_dir","runs")); folder.mkdir(parents=True,exist_ok=True)
        out=cv2.VideoWriter(str(folder/"riverbank_annotated.mp4"),cv2.VideoWriter_fourcc(*"mp4v"),fps,(w,h))
    try:
        while ok:
            annotated=pipeline.process(frame)
            if out: out.write(annotated)
            if cfg.get("display",True):
                cv2.imshow("Riverbank Child Safety",annotated)
                if cv2.waitKey(1)&0xFF==ord("q"): break
            ok,frame=cap.read()
    finally:
        cap.release()
        if out: out.release()
        cv2.destroyAllWindows()
if __name__=="__main__": main()
