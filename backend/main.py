import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel

import db
import tools
from agent import run_agent

UPLOADS = Path(__file__).parent / "uploads"
UPLOADS.mkdir(exist_ok=True)
ANALYSES = {}  # kept on the server so the client cannot change the severity

app = FastAPI(title="RoadSense")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["*"], allow_headers=["*"])
app.mount("/uploads", StaticFiles(directory=UPLOADS), name="uploads")


class NewReport(BaseModel):
    analysis_id: str
    complaint_text: str
    latitude: float | None = None
    longitude: float | None = None
    duplicate_of: int | None = None


class Status(BaseModel):
    status: Literal["New", "In progress", "Fixed"]


@app.get("/api/health")
def health():
    return {"status": "ok", "classes": list(tools.MODEL.names.values())}


@app.post("/api/analyze")
def analyze(image: UploadFile = File(...), lat: float | None = Form(None), lng: float | None = Form(None)):
    try:
        # exif_transpose fixes rotated phone photos; re-saving removes GPS metadata
        picture = ImageOps.exif_transpose(Image.open(image.file)).convert("RGB")
    except Exception:
        raise HTTPException(400, "Please upload a valid image")
    analysis_id = uuid.uuid4().hex
    picture.save(UPLOADS / f"{analysis_id}.jpg")
    result = run_agent(picture, lat, lng, db.list_reports())
    result.update(analysis_id=analysis_id, image_path=f"/uploads/{analysis_id}.jpg",
                  latitude=lat, longitude=lng)
    ANALYSES[analysis_id] = result
    return result


@app.post("/api/reports")
def save_report(body: NewReport):
    a = ANALYSES.get(body.analysis_id)
    if not a:
        raise HTTPException(400, "Please take the photo again")
    if body.duplicate_of is not None:
        if not db.confirm(body.duplicate_of):
            raise HTTPException(404, "Report not found")
        report_id = body.duplicate_of
    else:
        lat = body.latitude if body.latitude is not None else a["latitude"]
        lng = body.longitude if body.longitude is not None else a["longitude"]
        if lat is None or lng is None:
            raise HTTPException(400, "Location is required")
        saved = {**a, "severity": a["severity"] or "Needs review", "priority_score": a["priority_score"] or 0}
        report_id = db.add_report(saved, lat, lng, body.complaint_text)
    ANALYSES.pop(body.analysis_id)
    return {"id": report_id}


@app.get("/api/reports")
def reports():
    return db.list_reports()


@app.patch("/api/reports/{report_id}")
def update_status(report_id: int, body: Status):
    if not db.set_status(report_id, body.status):
        raise HTTPException(404, "Report not found")
    return {"id": report_id, "status": body.status}


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent.parent / "frontend" / "index.html")
