# CLAUDE.md: RoadSense

**RoadSense: Agentic Road Damage Detection and Repair Prioritization.**
ML semester project, National Textile University. Submission: about 2 January 2027.

A user uploads a road photo with a location. A detector finds damage, an LLM agent decides the next steps, and the user reviews a draft complaint before saving it. Saved reports appear on a map, ranked by priority.

## Do this first
The team has already done some work. Before writing any code:
1. Read the whole repository.
2. Report what exists, what works, what is broken and what is missing from the Status list below.
3. Do not delete or rewrite existing work without asking. Adapt this plan to the existing code where it is reasonable.

## Working rules
- Every member is examined on every part in a viva. Keep code simple. After each task, explain in plain words what changed and why.
- Do one small task at a time, run it, and show that it works.
- Never invent metrics, results or screenshots. Result tables stay empty until a script produces them.
- Each member commits their own work from their own GitHub account, in small commits.
- Never commit datasets, `.env`, or photos showing faces, number plates or GPS data.
- Update the Status list when a task is finished.

## Team
| Member | Owns |
|---|---|
| Muhammad Ahmed | Data, training, baseline, evaluation |
| Muhammad Hamza Faisal | Next.js interface and map |
| Muhammad Haseeb | FastAPI backend and agent |

Everyone collects and labels local photos and writes the report.

## Stack
- ML: Python, Ultralytics YOLO11, torchvision, torchmetrics, Google Colab GPU
- Backend: FastAPI, SQLite, any LLM API with tool calling (key in `.env`)
- Frontend: Next.js (App Router), TypeScript, Tailwind, react-leaflet with OpenStreetMap tiles (keep the attribution)

## Folder structure
```
roadsense/
  CLAUDE.md  README.md  requirements.txt  .gitignore  .env.example
  ml/        prepare_data.py  train.ipynb  evaluate.py  results/   (data/ is ignored)
  backend/   app/{main,detector,agent,tools,severity,db,schemas}.py  models/best.pt  tests/
  frontend/  app/{page.tsx, map/, reports/}  components/  lib/api.ts
  report/
```

## 1. Data
Classes: `D00` longitudinal crack, `D10` transverse crack, `D20` alligator crack, `D40` pothole.

**Public: RDD2022** (figshare article 21431547). A redistributed copy lists CC BY-SA 4.0; confirm on the official page.
- Start with the India set. Use only its labelled `train` folder and make our own splits.
- Annotations are Pascal VOC XML. `prepare_data.py` converts them to YOLO format and keeps only the 4 classes.
- Print class counts first. `D10` is likely very rare in the India set; if so, add `D10` images from another RDD2022 country.
- Use 3,000 to 5,000 images, including some with no damage. Split 70/15/15 with a fixed seed.

**Local:** 200 to 300 photos of Pakistani roads, labelled in Roboflow or CVAT with the same classes.
- Split by street, not by photo: 60% train, 10% validation, 30% test.
- Add 20 to 30 unpaved or under-construction road photos with no boxes.
- The local test set is never used for training or tuning.

## 2. Models
**Main: YOLO11s**, pretrained on COCO (use YOLO11n if too slow). The detection head is replaced automatically for our 4 classes.

Stage A, public data:
```
yolo detect train model=yolo11s.pt data=public.yaml imgsz=640 epochs=50 patience=10 batch=16 project=/content/drive/MyDrive/roadsense name=stage_a
```
Stage B, fine-tune on local training photos plus a few hundred public images, so the model does not forget:
```
yolo detect train model=<stage_a best.pt> data=local.yaml imgsz=640 epochs=20 freeze=10 optimizer=AdamW lr0=0.001 perspective=0.0005 project=/content/drive/MyDrive/roadsense name=stage_b
```
- With `optimizer=auto`, Ultralytics ignores `lr0`, so set the optimizer.
- No vertical flips. If Colab disconnects, continue with `resume=True`.

**Baseline:** `ssdlite320_mobilenet_v3_large` from torchvision, pretrained backbone, `num_classes=5` (4 plus background), same data splits. Its input is 320 px against 640 for YOLO; state this in the report.

**Evaluation (`evaluate.py`, same code for both models):**
- mAP@0.5 and mAP@0.5:0.95
- Per-class precision, recall and F1 at IoU 0.5
- Milliseconds per image on the same machine
- Results on public test and local test, and local test before and after Stage B
- Error analysis: 20 worst cases grouped into missed damage, shadows, water, road markings and class confusion
- Choose confidence thresholds on validation data only

## 3. Backend
| Endpoint | Purpose |
|---|---|
| `POST /api/analyze` | image plus optional lat/lng; runs the agent; saves no report |
| `POST /api/reports` | `analysis_id`, edited complaint, optional `duplicate_of` |
| `GET /api/reports` | list sorted by priority |
| `PATCH /api/reports/{id}` | status: New, In progress, Fixed |
| `GET /api/health` | model loaded and LLM reachable |

Response of `/api/analyze` (agree on this before coding; the frontend starts with a mock of it):
```json
{
  "analysis_id": "a1b2",
  "status": "ok | no_damage | unclear",
  "needs_location": false,
  "image_width": 1280, "image_height": 960,
  "detections": [{"class": "D40", "label": "Pothole", "confidence": 0.82, "box": [100, 200, 300, 380]}],
  "severity": "High", "priority_score": 0.86,
  "explanation": "...",
  "duplicates": [{"report_id": 4, "distance_m": 12}],
  "complaint_draft": "...",
  "agent_steps": [{"tool": "detect_damage", "summary": "1 pothole, 0.82"}],
  "mode": "agent | offline"
}
```
Table `reports`: id, image_path, latitude, longitude, detections_json, severity, priority_score, complaint_text, status, confirmations, created_at.

The server keeps each analysis by `analysis_id`, so the client cannot change the severity.

## 4. Agent
Write a plain tool-calling loop (maximum 6 steps), so that it is easy to explain.

Tools: `detect_damage`, `calculate_severity`, `find_nearby_reports` (haversine, 20 m, same damage type), `draft_complaint`.

Behaviour:
- No detections: show "No supported damage detected". No complaint.
- Highest confidence below the chosen threshold (start at 0.40): ask for a clearer photo.
- No location: ask for it before saving.
- Duplicate found: the user chooses to confirm the old report or create a new one.
- The LLM never invents numbers. It only uses tool results.
- A complaint is never sent anywhere automatically.
- If the LLM API fails, run the tools in fixed order and label the screen "Offline mode".

Severity (our own heuristic, not an engineering standard):
```
weight: D40=1.0, D20=0.8, D10=0.5, D00=0.4
box_score = weight * (0.5 + 0.5 * min(box_area / image_area / 0.10, 1))
priority  = min(1, max(box_score) + 0.05 * (number_of_boxes - 1))
High >= 0.70, Medium >= 0.40, otherwise Low
```

## 5. Interface (mobile first)
1. **Upload and result:** camera or file input, location (GPS or drop a pin), boxes drawn over the photo, confidence, severity, agent steps, editable complaint, Submit.
2. **Map:** pins coloured by severity; tap for photo and details.
3. **Reports:** priority list with status control.

- Design theme: asphalt dark and lane-marking yellow. One clear main action per screen.
- Severity: red High, amber Medium, green Low, always with a text label.
- Include loading, empty and error states.
- Load Leaflet with a dynamic import and `ssr: false`.
- Proxy `/api` to FastAPI with a Next.js rewrite, to avoid CORS problems.
- Browser GPS needs HTTPS or localhost. For a phone demo use an HTTPS tunnel, and keep the pin drop as a fallback.

## 6. Schedule
| Date | Ahmed | Hamza | Haseeb |
|---|---|---|---|
| 29 Dec | Prepare data, start Stage A and baseline | Upload screen with mock data | API skeleton, database |
| 30 Dec | Label local photos, first results | Result view with boxes | `/analyze` with real model |
| 31 Dec | Stage B, evaluation | Map and reports screens | Agent loop |
| 1 Jan | Error analysis, charts | Connect to API, test on phone | Tests, offline mode, README setup |
| 2 Jan | Report, rehearsal, submit. No new features | | |

If behind, cut in this order: status control, duplicate handling, design extras. Never cut the baseline, error analysis or agent.

## 7. Report (6 to 10 pages)
Problem; dataset and licenses; models and what was changed; results; error analysis; system design and agent; limitations (paved roads only, small local set, heuristic severity, no government integration); contributions; references.

## Licenses and privacy
- Ultralytics YOLO is AGPL-3.0; license the public repository to match.
- Blur faces and number plates, and strip EXIF data, before publishing any photo.

## Status
- [x] Existing work reviewed
- [ ] Public data prepared
- [ ] Local photos collected and labelled
- [ ] Baseline trained
- [ ] YOLO Stage A and Stage B trained
- [ ] Evaluation and error analysis
- [x] API and database
- [x] Agent (offline fixed-order loop)
- [ ] Three screens
- [ ] README with architecture diagram, results, screenshots, limitations; app runs in a few commands
- [ ] Report
- [ ] Demo rehearsed; every member can explain every part

## Definition of done
A fresh clone runs by following the README, a phone photo becomes a saved pin on the map, and every number in the report comes from `evaluate.py`.
