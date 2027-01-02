"""RoadSense Streamlit app. Run from the project folder: streamlit run app.py"""
import sys
import uuid
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageOps
from streamlit_geolocation import streamlit_geolocation

BACKEND = Path(__file__).parent / "backend"
sys.path.insert(0, str(BACKEND))

import db      # noqa: E402  (database from the backend)
import tools   # noqa: E402  (detector and severity tools)
from agent import run_agent  # noqa: E402
from ultralytics import YOLO  # noqa: E402

UPLOADS = BACKEND / "uploads"
UPLOADS.mkdir(exist_ok=True)
NAMES = {0: "longitudinal_crack", 1: "transverse_crack", 2: "alligator_crack", 3: "pothole"}
MODELS = {"RoadSense (our YOLO11s)": "best.pt",
          "Pretrained Japan + India (YOLOv8s, third party)": "pretrained.pt"}
ACTIONS = {"High": "URGENT: repair within 48 hours.",
           "Medium": "Repair within 2 weeks.",
           "Low": "Monitor the area."}
COLOURS = {"High": "red", "Medium": "orange", "Low": "green"}


@st.cache_resource
def load_model(filename):
    model = YOLO(BACKEND / "models" / filename)
    model.model.names = NAMES  # same class names for both models
    return model


def draw_boxes(picture, detections):
    image = picture.copy()
    pen = ImageDraw.Draw(image)
    thick = max(image.width // 200, 3)
    for number, d in enumerate(detections, 1):
        level, _ = tools.calculate_severity([d], image.width, image.height)
        pen.rectangle(d["box"], outline=COLOURS[level], width=thick)
        pen.text((d["box"][0] + thick, d["box"][1] + thick), str(number), fill=COLOURS[level],
                 font_size=max(image.width // 30, 16))
    return image


st.set_page_config(page_title="RoadSense", page_icon="🛣️")
st.title("🛣️ RoadSense")
st.caption("Road damage detection and repair priority")
analyze_tab, reports_tab = st.tabs(["New report", "Saved reports"])

with analyze_tab:
    has_pretrained = (BACKEND / "models" / "pretrained.pt").exists()
    choice = st.selectbox("Model", list(MODELS), index=1 if has_pretrained else 0)

    st.write("**Location**: press the button, or type the values.")
    gps = streamlit_geolocation() or {}
    left, right = st.columns(2)
    lat = left.number_input("Latitude", -90.0, 90.0, gps.get("latitude"), format="%.6f")
    lng = right.number_input("Longitude", -180.0, 180.0, gps.get("longitude"), format="%.6f")

    photo = st.file_uploader("Road photo", type=["jpg", "jpeg", "png"])

    if st.button("Analyze", type="primary", disabled=photo is None):
        if not (BACKEND / "models" / MODELS[choice]).exists():
            st.error(f"Model file missing: backend/models/{MODELS[choice]}")
        else:
            picture = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
            tools.MODEL = load_model(MODELS[choice])
            with st.spinner("Checking the road..."):
                result = run_agent(picture, lat, lng, db.list_reports())
            st.session_state.analysis = (result, picture, lat, lng, choice, uuid.uuid4().hex)
            st.session_state.pop("saved", None)

    if "analysis" in st.session_state:
        result, picture, a_lat, a_lng, used, key = st.session_state.analysis
        st.divider()
        st.caption(f"Result from: {used}. Agent mode: offline (fixed tool order)")
        st.image(draw_boxes(picture, result["detections"]))

        if result["detections"]:
            rows = []
            for number, d in enumerate(result["detections"], 1):
                level, _ = tools.calculate_severity([d], picture.width, picture.height)
                rows.append({"No.": number, "Damage": d["class"].replace("_", " "),
                             "Confidence": d["confidence"], "Severity": level})
            st.dataframe(rows, hide_index=True)

        with st.expander("Agent steps"):
            for step in result["agent_steps"]:
                st.write(f"`{step['tool']}`: {step['summary']}")

        if result["status"] == "no_damage":
            st.success("Road clear: no supported damage detected. No report needed.")
        elif result["status"] == "unclear":
            st.warning(result["explanation"])
        else:
            level = result["severity"]
            st.subheader(f":{COLOURS[level]}[{level} priority] ({result['priority_score']})")
            st.write(ACTIONS[level])
            text = st.text_area("Complaint (you can edit it)",
                                f"{result['complaint_draft']} {ACTIONS[level]}", key=key)
            st.download_button("Download report", text, "road_complaint.txt")

            duplicate = None
            if result["duplicates"]:
                near = result["duplicates"][0]
                st.info(f"Report #{near['report_id']} is {near['distance_m']} m away.")
                if st.checkbox("This is the same damage", key=f"dup{key}"):
                    duplicate = near["report_id"]

            if st.session_state.get("saved"):
                st.success("Report saved.")
            elif st.button("Save report"):
                if duplicate:
                    db.confirm(duplicate)
                elif a_lat is None or a_lng is None:
                    st.error("Add the location, then press Analyze again.")
                    st.stop()
                else:
                    picture.save(UPLOADS / f"{key}.jpg")  # saved copy has no EXIF data
                    result["image_path"] = f"/uploads/{key}.jpg"
                    db.add_report(result, a_lat, a_lng, text)
                st.session_state.saved = True
                st.rerun()

with reports_tab:
    reports = db.list_reports()
    if not reports:
        st.info("No reports yet.")
    else:
        st.map(reports, latitude="latitude", longitude="longitude")
    for r in reports:
        with st.expander(f"#{r['id']}: {r['severity']} ({r['priority_score']}), {r['status']}"):
            file = UPLOADS / Path(r["image_path"]).name
            if file.exists():
                st.image(str(file), width=300)
            st.write(r["complaint_text"])
            st.caption(f"Confirmations: {r['confirmations']}")
            options = ["New", "In progress", "Fixed"]
            status = st.selectbox("Status", options, options.index(r["status"]), key=f"s{r['id']}")
            if status != r["status"]:
                db.set_status(r["id"], status)
                st.rerun()
