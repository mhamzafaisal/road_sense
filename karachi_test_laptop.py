"""Test the current model on the Karachi photos (pothole vs crack). Run from the roadSense folder."""
import random
from pathlib import Path
import torch
from PIL import Image, ImageDraw, ImageOps
from torchmetrics.detection import MeanAveragePrecision
from torchvision.ops import batched_nms, box_iou
from ultralytics import YOLO

SRC = Path.home() / "Desktop" / "karachi_own"
OUT = Path.cwd() / "karachi_eval"
OUT.mkdir(exist_ok=True)
NAMES = ["crack", "pothole"]
CONF = 0.2  # chosen on the India validation data
model = YOLO("backend/models/best.pt")

# the dataset's class list: line number = class id
listing = next(f for f in SRC.rglob("*.txt") if "pothole" in f.read_text().split())
theirs = listing.read_text().lower().split()
print("Karachi classes:", theirs)

preds, gts, samples = [], [], []
for p in sorted(SRC.rglob("*")):
    label = p.parent.parent / "labels" / (p.stem + ".txt")
    if p.parent.name != "images" or p.suffix.lower() not in (".jpg", ".jpeg", ".png") or not label.exists():
        continue
    r = model.predict(p, conf=0.001, device="cpu", verbose=False)[0]
    h, w = r.orig_shape
    boxes, labels = [], []
    for line in label.read_text().splitlines():
        if not line.strip():
            continue
        c, *xywh = line.split()[:5]
        x, y, bw, bh = (float(v) for v in xywh)
        boxes.append([(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h])
        labels.append(NAMES.index(theirs[int(c)]))
    gts.append({"boxes": torch.tensor(boxes).reshape(-1, 4), "labels": torch.tensor(labels, dtype=torch.int64)})
    # our three crack types all count as "crack"
    ours = torch.tensor([int(model.names[int(c)] == "pothole") for c in r.boxes.cls], dtype=torch.int64)
    xyxy, scores = r.boxes.xyxy.cpu(), r.boxes.conf.cpu()
    keep = batched_nms(xyxy, scores, ours, 0.7)  # remove overlaps created by merging; sorts by score
    preds.append({"boxes": xyxy[keep], "scores": scores[keep], "labels": ours[keep]})
    samples.append((p, boxes, labels))

metric = MeanAveragePrecision(iou_thresholds=[0.5], class_metrics=True)
metric.update(preds, gts)
res = metric.compute()
ap = dict(zip(res["classes"].reshape(-1).tolist(), res["map_per_class"].reshape(-1).tolist()))

print(f"\nKarachi photos: {len(gts)}")
for k, name in enumerate(NAMES):
    tp = found = total = 0
    for pred, gt in zip(preds, gts):
        pb = pred["boxes"][(pred["labels"] == k) & (pred["scores"] >= CONF)]
        gb = gt["boxes"][gt["labels"] == k]
        found, total, used = found + len(pb), total + len(gb), []
        if len(pb) and len(gb):
            for row in box_iou(pb, gb):
                row[used] = 0
                j = int(row.argmax())
                if row[j] >= 0.5:
                    used.append(j)
        tp += len(used)
    print(f"{name:8s} boxes {total:3d}  AP50 {ap.get(k, 0):.3f}  "
          f"precision {tp / max(found, 1):.3f}  recall {tp / max(total, 1):.3f}")

# check.jpg: left two photos should be cracks, right two potholes, with red boxes on them
sheet = Image.new("RGB", (1600, 700))
for k, offset in ((0, 0), (1, 800)):
    group = [s for s in samples if k in s[2]]
    for i, (p, boxes, _) in enumerate(random.sample(group, min(2, len(group)))):
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        d = ImageDraw.Draw(im)
        for box in boxes:
            d.rectangle(box, outline="red", width=max(im.width // 100, 3))
        im.thumbnail((400, 700))
        sheet.paste(im, (offset + i * 400, 0))
sheet.save(OUT / "check.jpg")
