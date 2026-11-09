import cv2, time
import numpy as np
from .geometry import draw_level_polygon, anchor_xy

NEAR_COLOR=(0,180,255)
DANGER_COLOR=(0,0,255)
CLEAR_COLOR=(40,170,70)

def draw_hud(frame, title, detail, color, blink=False, blink_hz=2.0, height=100, width=728, bright=False):
    h,w=frame.shape[:2]
    bar_h=min(height,h); bar_w=min(width,w)
    x1=(w-bar_w)//2; y1=8; x2=x1+bar_w; y2=min(h-1,y1+bar_h)
    on=(time.monotonic()*max(.5,float(blink_hz)))%1.0 < .5
    alpha=.55 if not blink or on else .30
    draw_color=color if (not blink or on) else tuple(int(c*.45) for c in color)
    overlay=frame.copy()
    cv2.rectangle(overlay,(x1,y1),(x2,y2),draw_color,-1,cv2.LINE_AA)
    cv2.addWeighted(overlay,alpha,frame,1-alpha,0,frame)
    cv2.rectangle(frame,(x1,y1),(x2,y2),(245,245,245),2,cv2.LINE_AA)
    font=cv2.FONT_HERSHEY_SIMPLEX
    scale=.72 if bar_h>=80 else .58
    cv2.putText(frame,title,(x1+14,y1+34),font,scale,(255,255,255),2,cv2.LINE_AA)
    cv2.putText(frame,detail,(x1+14,min(y2-12,y1+68)),font,.52,(255,255,255),1,cv2.LINE_AA)
    return frame

def draw_monitor(frame, monitor, polygons, cfg):
    vis=frame.copy()
    level,near_n,danger_n=monitor.status()
    blink_hz=float(cfg.get("blink_hz",2.0))
    draw_level_polygon(vis,polygons["near"],NEAR_COLOR,alert=(level=="near"),thickness=2,blink_hz=blink_hz)
    draw_level_polygon(vis,polygons["danger"],DANGER_COLOR,alert=(level=="danger"),thickness=2,blink_hz=blink_hz)
    for tid,track in monitor.last_track.items():
        box=track.get("bbox")
        if not box: continue
        x1,y1,x2,y2=map(int,box)
        danger=tid in monitor.alerted_danger or tid in monitor.danger_ids
        near=tid in monitor.alerted_near or tid in monitor.near_ids
        color=DANGER_COLOR if danger else NEAR_COLOR if near else (40,200,70)
        cv2.rectangle(vis,(x1,y1),(x2,y2),color,2)
        label=f'{track.get("class_name","person")} ID:{tid}'
        cv2.putText(vis,label,(x1,max(18,y1-7)),cv2.FONT_HERSHEY_SIMPLEX,.48,color,2,cv2.LINE_AA)
        if tid in monitor.labels:
            cv2.putText(vis,monitor.labels[tid],(x1,max(34,y1-25)),cv2.FONT_HERSHEY_SIMPLEX,.55,color,2,cv2.LINE_AA)
        ax,ay=anchor_xy(box,"bottom")
        cv2.circle(vis,(int(ax),int(ay)),4,color,-1)
    if level=="danger":
        title="DANGER — ON WATER"; detail=f"danger={danger_n}  near={near_n}"; color=DANGER_COLOR; blink=True
    elif level=="near":
        title="NEAR — SIDEWALK"; detail=f"sidewalk={near_n}"; color=NEAR_COLOR; blink=False
    else:
        title="RIVERBANK CLEAR"; detail="No confirmed loitering in monitored zones"; color=CLEAR_COLOR; blink=False
    return draw_hud(vis,title,detail,color,blink,blink_hz,cfg.get("hud_height",100),cfg.get("hud_width",728),level=="danger")
