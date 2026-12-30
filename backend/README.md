# RoadSense Backend

FastAPI backend for the RoadSense road-damage project.

## Run locally

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs` for the interactive API docs.

## Endpoints

- `POST /api/analyze` - upload `image` (JPG/PNG) and optional `lat` + `lng`; returns detections, severity, agent steps, and mode `offline`. Does not save a report.
- `POST /api/reports` - save an analyzed result using `analysis_id` and edited `complaint_text`; optional `duplicate_of`.
- `GET /api/reports` - list reports sorted by priority.
- `PATCH /api/reports/{id}` - set `status` to `New`, `In progress`, or `Fixed`.
- `GET /api/health` - model loading status.

The detector loads `backend/models/best.pt`. When the `ultralytics` package is installed it uses Ultralytics; this workspace also includes a plain-torch fallback so the Stage A checkpoint can run on the current machine.

The agent currently always uses the fixed offline tool order: `detect_damage`, `calculate_severity`, `find_nearby_reports`, `draft_complaint`.

Set `ROADSENSE_DB` to override the SQLite database path; the default is `backend/data/roadsense.db`.