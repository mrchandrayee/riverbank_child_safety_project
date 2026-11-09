from riverbank.monitor import RiverbankMonitor

def test_near_loiter_event():
    m=RiverbankMonitor(near_polygon=[(0,0),(100,0),(100,100),(0,100)],
        danger_polygon=[(200,200),(300,200),(300,300),(200,300)],
        fps=10,near_seconds=.2,danger_seconds=.1,max_speed_px_s=1000)
    tr={"track_id":1,"class_id":0,"class_name":"person","confidence":.9,"bbox":(20,20,40,80)}
    assert m.update([tr],frame_index=1)==[]
    events=m.update([tr],frame_index=2)
    assert events and events[0].level=="near"
