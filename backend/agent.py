"""Offline mode: runs the tools in a fixed order. An LLM tool-calling loop will replace this."""
import tools


def run_agent(image, lat, lng, reports):
    steps = []

    def log(tool, summary):
        steps.append({"tool": tool, "summary": summary})

    detections = tools.detect_damage(image)
    log("detect_damage", f"{len(detections)} damage area(s) found")
    result = {"status": "ok", "mode": "offline", "needs_location": lat is None or lng is None,
              "image_width": image.width, "image_height": image.height,
              "detections": detections, "severity": None, "priority_score": None,
              "duplicates": [], "complaint_draft": None, "agent_steps": steps}

    if not detections:
        result.update(status="no_damage", explanation="No supported damage detected.")
    elif max(d["confidence"] for d in detections) < tools.CLEAR:
        result.update(status="unclear", explanation="Confidence is low. Please take a clearer photo.")
    else:
        level, score = tools.calculate_severity(detections, image.width, image.height)
        log("calculate_severity", f"{level} ({score})")
        if not result["needs_location"]:
            result["duplicates"] = tools.find_nearby_reports(reports, lat, lng, detections)
            log("find_nearby_reports", f"{len(result['duplicates'])} nearby report(s)")
        result.update(severity=level, priority_score=score,
                      complaint_draft=tools.draft_complaint(detections, level, lat, lng),
                      explanation=f"{level} priority, based on damage type, size and count.")
        log("draft_complaint", "Draft ready for your review")
    return result
