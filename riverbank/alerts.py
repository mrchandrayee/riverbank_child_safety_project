import os,time,requests
class TelegramAlerter:
    def __init__(self,cfg):
        self.enabled=bool(cfg.get("enabled",False)); self.cooldown=float(cfg.get("cooldown_seconds",20))
        self.send_photo=bool(cfg.get("send_photo",True)); self.token=os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat=os.getenv("TELEGRAM_CHAT_ID"); self.last={}
    def send_event(self,event,frame):
        if not self.enabled: return
        if not self.token or not self.chat:
            print("[telegram] Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID"); return
        key=f"{event.level}:{event.track_id}:{event.kind}"; now=time.time()
        if now-self.last.get(key,0)<self.cooldown: return
        msg=f"RIVERBANK {event.level.upper()} {event.kind.upper()} | ID {event.track_id} | {event.class_name} | loiter {event.loiter_seconds:.1f}s"
        url=f"https://api.telegram.org/bot{self.token}/"
        try:
            if self.send_photo and frame is not None:
                import cv2
                ok,buf=cv2.imencode(".jpg",frame)
                if ok: requests.post(url+"sendPhoto",data={"chat_id":self.chat,"caption":msg},
                    files={"photo":("event.jpg",buf.tobytes(),"image/jpeg")},timeout=20).raise_for_status()
            else:
                requests.post(url+"sendMessage",data={"chat_id":self.chat,"text":msg},timeout=20).raise_for_status()
            self.last[key]=now
        except requests.RequestException as exc: print("[telegram]",exc)
