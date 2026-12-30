# RoadSense

Agentic road-damage detection and repair prioritization prototype.

## Current state

- `backend/app`: FastAPI API, SQLite storage, fixed-order offline agent, YOLO11 detector wrapper.
- `backend/models/best.pt`: Stage A YOLO11s checkpoint.
- Frontend and ML scripts are not present yet in this workspace.

### Backend quick start

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

See `backend/README.md` for API details.