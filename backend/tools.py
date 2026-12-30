"""The four tools the agent uses."""
import math
from pathlib import Path
from ultralytics import YOLO

MODEL = YOLO(Path(__file__).parent / "models" / "best.pt")
CONF = 0.25    # boxes below this are ignored
CLEAR = 0.40   # if the best box is below this, ask for a clearer photo
WEIGHTS = {"pothole": 1.0, "alligator_crack": 0.8, "transverse_crack": 0.5, "longitudinal_crack": 0.4}


def detect_damage(image):
    b = MODEL.predict(image, conf=CONF, iou=0.3, imgsz=640, verbose=False)[0].boxes
    return [{"class": MODEL.names[int(c)], "confidence": round(float(s), 2),
             "box": [round(float(v)) for v in xyxy]}
            for xyxy, s, c in zip(b.xyxy, b.conf, b.cls)]


def calculate_severity(detections, width, height):
    """Our own heuristic, not an engineering standard."""
    scores = []
    for d in detections:
        x1, y1, x2, y2 = d["box"]
        area = (x2 - x1) * (y2 - y1) / (width * height)
        scores.append(WEIGHTS.get(d["class"], 0.5) * (0.5 + 0.5 * min(area / 0.10, 1)))
    priority = round(min(1, max(scores) + 0.05 * (len(scores) - 1)), 2)
    level = "High" if priority >= 0.7 else "Medium" if priority >= 0.4 else "Low"
    return level, priority


def distance_m(lat1, lng1, lat2, lng2):
    """Haversine distance in metres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(a))


def find_nearby_reports(reports, lat, lng, detections, radius=20):
    classes = {d["class"] for d in detections}
    found = []
    for r in reports:
        d = distance_m(lat, lng, r["latitude"], r["longitude"])
        same = classes & {x["class"] for x in r["detections"]}
        if r["status"] != "Fixed" and d <= radius and same:
            found.append({"report_id": r["id"], "distance_m": round(d)})
    return found


def draft_complaint(detections, severity, lat, lng):
    kinds = ", ".join(sorted({d["class"].replace("_", " ") for d in detections}))
    place = f"at coordinates {lat:.5f}, {lng:.5f}" if lat is not None else "(location not yet added)"
    return (f"Road damage was detected {place}. Type: {kinds}. Areas marked: {len(detections)}. "
            f"Estimated priority: {severity}. Please inspect and repair.")
