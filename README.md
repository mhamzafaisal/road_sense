# RoadSense

Agentic road damage detection and repair prioritization. Machine Learning semester project, National Textile University.

Upload a road photo with a location. RoadSense detects damage, estimates priority, drafts a complaint for you to review, and shows saved reports on a map.

## Screenshots
<!-- Save the images in docs/ with these names -->
![Detection result](docs/result.png)
![Saved reports map](docs/reports.png)

## Architecture
```mermaid
flowchart LR
  U[Photo + location] --> S[Streamlit app] --> A[Agent]
  A --> D[detect_damage: YOLO]
  D -->|no damage| C[Road clear]
  D -->|low confidence| R[Ask for clearer photo]
  D --> V[calculate_severity] --> N[find_nearby_reports] --> T[draft_complaint]
  T --> H[User reviews] --> DB[(SQLite)] --> M[Map]
```
The agent follows fixed rules and a fixed tool order. It does not use a language model.

## Results (India test set, same evaluation code)
| Metric | SSDLite (baseline) | YOLO11s |
|---|---|---|
| mAP50 | 0.190 | 0.371 |
| mAP50-95 | 0.070 | 0.144 |
| ms per image | 25.1 | 15.6 |
| AP alligator crack | 0.506 | 0.613 |
| AP pothole | 0.121 | 0.440 |
| AP longitudinal crack | 0.133 | 0.343 |
| AP transverse crack | 0.001 | 0.090 |

Local fine-tuning (Stage B): Karachi pothole mAP50 went from 0.060 to 0.293. India mAP50 on a rebuilt split went from 0.434 to 0.390.

## Run
```powershell
pip install -r requirements.txt
python -m streamlit run app.py
```
Models go in `backend/models/`:
- `best.pt`: our fine-tuned YOLO11s
- `pretrained.pt`: optional third-party YOLOv8s (Japan + India), not trained by us and not included in this repo. The app uses it by default when present. Source: TODO (link and license)

The `frontend/` folder is our earlier Next.js prototype; the current interface is `app.py`.

## Dataset
RDD2022 (figshare article 21431547), India set plus 738 China MotorBike images, and our own Karachi photos. License: TODO (confirm on the official page).

## Limitations
- On 5 local photos our model found nothing at confidence 0.25 (best scores 0.06 to 0.11); the third-party model found potholes in 2 of the 5.
- Small local test set.
- Weak on transverse cracks.
- Severity is our own heuristic, not an engineering standard.
- Reports are not sent to any authority.

## License
Ultralytics YOLO is AGPL-3.0, so this project is released under AGPL-3.0.

## Team
Muhammad Ahmed (23-NTU-CS-1060), Muhammad Hamza Faisal (23-NTU-CS-1066), Muhammad Haseeb (23-NTU-CS-1069)
