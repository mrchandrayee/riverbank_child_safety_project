import cv2
import numpy as np

def scale_polygon(points, width, height):
    return [(int(float(x) * width), int(float(y) * height)) for x, y in points]

def anchor_xy(box, anchor="bottom"):
    x1, y1, x2, y2 = box
    if anchor == "center":
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
    if anchor == "top":
        return ((x1 + x2) / 2.0, float(y1))
    return ((x1 + x2) / 2.0, float(y2))

def point_in_polygon(point, polygon):
    if len(polygon) < 3:
        return False
    contour = np.asarray(polygon, dtype=np.int32)
    return cv2.pointPolygonTest(contour, (float(point[0]), float(point[1])), False) >= 0

def draw_level_polygon(frame, polygon, color, alert=False, thickness=2, blink_hz=2.0):
    if len(polygon) < 3:
        return frame
    now_on = (cv2.getTickCount() / cv2.getTickFrequency() * max(.5, blink_hz)) % 1.0 < .5
    overlay = frame.copy()
    if alert and now_on:
        fill_alpha, line_color, line_width = .38, color, max(3, thickness + 1)
    else:
        fill_alpha, line_color, line_width = .12, tuple(int(c * .55) for c in color), thickness
    cv2.fillPoly(overlay, [np.asarray(polygon, dtype=np.int32)], color)
    cv2.addWeighted(overlay, fill_alpha, frame, 1-fill_alpha, 0, frame)
    cv2.polylines(frame, [np.asarray(polygon, dtype=np.int32)], True, line_color, line_width, cv2.LINE_AA)
    return frame
