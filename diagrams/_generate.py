"""Generates two .excalidraw files for the prescreen-ai project.

Diagram 1: hld_5_stage_flow.excalidraw — the User → Web app → Backend → Agent → Output flow
Diagram 2: data_model.excalidraw       — campaigns / candidates / calls / extractions schema

Standard library only. No subprocess, no network, no env access.
Generates JSON to /Users/rmittal/Desktop/projects/prescreen-ai/diagrams/.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

OUT_DIR = Path("/Users/rmittal/Desktop/projects/prescreen-ai/diagrams")

# --- Color palette (component-type strategy from skill) ---
C_USER_BG, C_USER_STROKE = "#e7f5ff", "#1971c2"
C_FE_BG, C_FE_STROKE = "#a5d8ff", "#1971c2"
C_BE_BG, C_BE_STROKE = "#d0bfff", "#7048e8"
C_AI_BG, C_AI_STROKE = "#e599f7", "#9c36b5"
C_EXT_BG, C_EXT_STROKE = "#ffc9c9", "#e03131"
C_DB_BG, C_DB_STROKE = "#b2f2bb", "#2f9e44"
C_DARK = "#1e1e1e"
C_GREEN = "#2f9e44"
C_GRAY = "#868e96"


def base_props(seed: int) -> dict:
    return {
        "angle": 0,
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "seed": seed,
        "version": 1,
        "versionNonce": seed * 31 + 7,
        "isDeleted": False,
        "updated": 1700000000000,
        "link": None,
        "locked": False,
    }


def make_rect(rid, x, y, w, h, bg, stroke, *, stroke_style="solid", roundness_value=16, seed=None):
    seed = seed or (hash(rid) & 0xFFFFFF)
    return {
        "id": rid,
        "type": "rectangle",
        "x": x, "y": y, "width": w, "height": h,
        "strokeColor": stroke,
        "backgroundColor": bg,
        "roundness": {"type": 3, "value": roundness_value},
        "boundElements": [{"type": "text", "id": f"{rid}-text"}],
        "strokeStyle": stroke_style,
        **{k: v for k, v in base_props(seed).items() if k not in ("strokeStyle",)},
    }


def make_ellipse(rid, x, y, w, h, bg, stroke, seed=None):
    seed = seed or (hash(rid) & 0xFFFFFF)
    elem = {
        "id": rid,
        "type": "ellipse",
        "x": x, "y": y, "width": w, "height": h,
        "strokeColor": stroke,
        "backgroundColor": bg,
        "roundness": {"type": 2},
        "boundElements": [{"type": "text", "id": f"{rid}-text"}],
        **base_props(seed),
    }
    return elem


def make_contained_text(parent_id, parent_x, parent_y, parent_w, parent_h, text, *, font_size=18, seed=None):
    seed = seed or (hash(f"{parent_id}-text") & 0xFFFFFF)
    n_lines = text.count("\n") + 1
    line_h = font_size * 1.25
    text_h = line_h * n_lines
    return {
        "id": f"{parent_id}-text",
        "type": "text",
        "x": parent_x + 5,
        "y": parent_y + (parent_h - text_h) / 2,
        "width": parent_w - 10,
        "height": text_h,
        "strokeColor": C_DARK,
        "backgroundColor": "transparent",
        "text": text,
        "rawText": text,
        "fontSize": font_size,
        "fontFamily": 5,
        "textAlign": "center",
        "verticalAlign": "middle",
        "containerId": parent_id,
        "originalText": text,
        "autoResize": True,
        "lineHeight": 1.25,
        "baseline": int(font_size * 0.9),
        "roundness": None,
        **base_props(seed),
    }


def make_standalone_text(tid, x, y, text, *, font_size=18, color=C_DARK, bg="transparent", w=None, align="left", seed=None):
    seed = seed or (hash(tid) & 0xFFFFFF)
    n_lines = text.count("\n") + 1
    line_h = font_size * 1.25
    height = int(line_h * n_lines)
    width = w or int(max(len(line) * font_size * 0.6 for line in text.split("\n")))
    return {
        "id": tid,
        "type": "text",
        "x": x, "y": y,
        "width": width, "height": height,
        "strokeColor": color,
        "backgroundColor": bg,
        "text": text,
        "rawText": text,
        "fontSize": font_size,
        "fontFamily": 5,
        "textAlign": align,
        "verticalAlign": "top",
        "containerId": None,
        "originalText": text,
        "autoResize": True,
        "lineHeight": 1.25,
        "baseline": int(font_size * 0.9),
        "roundness": None,
        **base_props(seed),
    }


def edge(shape, edge_name):
    x, y, w, h = shape["x"], shape["y"], shape["width"], shape["height"]
    if edge_name == "top":    return (x + w/2, y)
    if edge_name == "bottom": return (x + w/2, y + h)
    if edge_name == "left":   return (x, y + h/2)
    if edge_name == "right":  return (x + w, y + h/2)
    raise ValueError(edge_name)


def make_arrow(aid, source, source_edge, target, target_edge, *, color=C_DARK, stroke_style="solid",
               start_binding=True, end_binding=True, route="auto", clearance=60, seed=None):
    seed = seed or (hash(aid) & 0xFFFFFF)
    sx, sy = edge(source, source_edge)
    tx, ty = edge(target, target_edge)
    dx, dy = tx - sx, ty - sy

    # Routing
    if route == "auto":
        if source_edge == "right" and target_edge == "left":
            points = [[0, 0], [dx, 0]] if abs(dy) < 5 else [[0, 0], [dx/2, 0], [dx/2, dy], [dx, dy]]
        elif source_edge == "left" and target_edge == "right":
            points = [[0, 0], [dx, 0]] if abs(dy) < 5 else [[0, 0], [dx/2, 0], [dx/2, dy], [dx, dy]]
        elif source_edge == "bottom" and target_edge == "top":
            points = [[0, 0], [0, dy]] if abs(dx) < 5 else [[0, 0], [0, dy/2], [dx, dy/2], [dx, dy]]
        elif source_edge == "top" and target_edge == "bottom":
            points = [[0, 0], [0, dy]] if abs(dx) < 5 else [[0, 0], [0, dy/2], [dx, dy/2], [dx, dy]]
        elif source_edge == "bottom" and target_edge == "left":
            points = [[0, 0], [0, dy], [dx, dy]]
        elif source_edge == "right" and target_edge == "top":
            points = [[0, 0], [dx, 0], [dx, dy]]
        elif source_edge == "right" and target_edge == "bottom":
            # Loop back arrow: go right from source, up around, left to target
            points = [[0, 0], [clearance, 0], [clearance, dy - clearance], [dx, dy - clearance], [dx, dy]]
        elif source_edge == "top" and target_edge == "top":
            # Loop back upward then over
            points = [[0, 0], [0, -clearance], [dx, -clearance], [dx, dy]]
        elif source_edge == "bottom" and target_edge == "right":
            points = [[0, 0], [0, dy], [dx, dy]]
        else:
            points = [[0, 0], [dx, 0], [dx, dy]]
    else:
        points = route

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)

    arrow = {
        "id": aid,
        "type": "arrow",
        "x": sx, "y": sy,
        "width": width, "height": height,
        "strokeColor": color,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": stroke_style,
        "roughness": 0,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "roundness": None,
        "seed": seed,
        "version": 1,
        "versionNonce": seed * 7 + 11,
        "isDeleted": False,
        "boundElements": [],
        "updated": 1700000000000,
        "link": None,
        "locked": False,
        "elbowed": True,
        "points": points,
        "lastCommittedPoint": None,
        "startArrowhead": None,
        "endArrowhead": "arrow",
    }
    if start_binding:
        arrow["startBinding"] = {
            "elementId": source["id"],
            "focus": 0,
            "gap": 1,
        }
    if end_binding:
        arrow["endBinding"] = {
            "elementId": target["id"],
            "focus": 0,
            "gap": 1,
        }
    return arrow


def emit_excalidraw(path: Path, elements):
    doc = {
        "type": "excalidraw",
        "version": 2,
        "source": "claude-code-styled-excalidraw",
        "elements": elements,
        "appState": {"gridSize": 20, "viewBackgroundColor": "#ffffff"},
        "files": {},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2))


# =====================================================================
# DIAGRAM 1 — HLD 5-stage flow
# =====================================================================

def build_hld():
    elements = []

    # Title
    elements.append(make_standalone_text(
        "title", x=120, y=40,
        text="prescreen-ai · End-to-End Flow",
        font_size=28, color=C_DARK, align="left",
    ))
    elements.append(make_standalone_text(
        "subtitle", x=120, y=80,
        text="User → Web app → Backend → Voice agent → Output",
        font_size=16, color=C_GRAY, align="left",
    ))

    # Stage labels (above each box)
    stage_info = [
        ("stage-1", 120, "STAGE 1"),
        ("stage-2", 360, "STAGE 2"),
        ("stage-3", 660, "STAGE 3"),
        ("stage-4", 970, "STAGE 4"),
        ("stage-5", 1280, "STAGE 5"),
    ]
    for sid, x, label in stage_info:
        elements.append(make_standalone_text(
            sid, x=x, y=160,
            text=label, font_size=14, color="#1971c2", align="left",
        ))

    # Top row of components (y=200)
    user = make_ellipse("user", 100, 200, 180, 100, C_USER_BG, C_USER_STROKE)
    elements.append(user)
    elements.append(make_contained_text("user", 100, 200, 180, 100, "Recruiter\n(browser)", font_size=18))

    webapp = make_rect("webapp", 340, 210, 240, 90, C_FE_BG, C_FE_STROKE)
    elements.append(webapp)
    elements.append(make_contained_text("webapp", 340, 210, 240, 90, "Web App (Vercel)\nVite + React + TS", font_size=16))

    backend = make_rect("backend", 640, 210, 280, 90, C_BE_BG, C_BE_STROKE)
    elements.append(backend)
    elements.append(make_contained_text("backend", 640, 210, 280, 90, "Backend (HF Spaces)\nFastAPI + Python 3.12", font_size=16))

    voice = make_rect("voice", 970, 210, 280, 90, C_EXT_BG, C_EXT_STROKE)
    elements.append(voice)
    elements.append(make_contained_text("voice", 970, 210, 280, 90, "Voice Agent\nBolna + Twilio (PSTN)", font_size=16))

    phone = make_ellipse("phone", 1310, 200, 180, 100, C_USER_BG, C_USER_STROKE)
    elements.append(phone)
    elements.append(make_contained_text("phone", 1310, 200, 180, 100, "Candidate's\nphone", font_size=18))

    # Bottom row — post-call processing (y=440)
    openai = make_rect("openai", 640, 440, 280, 90, C_AI_BG, C_AI_STROKE)
    elements.append(openai)
    elements.append(make_contained_text("openai", 640, 440, 280, 90, "OpenAI gpt-4o-mini\nstructured extraction", font_size=15))

    scoring = make_rect("scoring", 970, 440, 280, 90, C_DB_BG, C_DB_STROKE)
    elements.append(scoring)
    elements.append(make_contained_text("scoring", 970, 440, 280, 90, "Scoring engine\n+ SQLite persist", font_size=15))

    # Arrows (top row left to right)
    elements.append(make_arrow("a-user-webapp", user, "right", webapp, "left", color=C_DARK))
    elements.append(make_arrow("a-webapp-backend", webapp, "right", backend, "left", color=C_DARK))
    elements.append(make_arrow("a-backend-voice", backend, "right", voice, "left", color=C_DARK))
    elements.append(make_arrow("a-voice-phone", voice, "right", phone, "left", color=C_DARK))

    # Webhook return arrow: voice -> backend (going BELOW the row)
    # voice.bottom -> backend.bottom (left + up)
    sx, sy = edge(voice, "bottom")
    tx, ty = edge(backend, "bottom")
    # Route: down from voice, left to backend's x, up to backend's bottom
    points = [[0, 0], [0, 60], [tx - sx, 60], [tx - sx, ty - sy]]
    arrow = {
        "id": "a-webhook-return",
        "type": "arrow",
        "x": sx, "y": sy,
        "width": abs(tx - sx),
        "height": 60,
        "strokeColor": C_GREEN,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "dashed",
        "roughness": 0,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "roundness": None,
        "seed": 12345,
        "version": 1, "versionNonce": 86420, "isDeleted": False,
        "boundElements": [], "updated": 1700000000000, "link": None, "locked": False,
        "elbowed": True,
        "points": points,
        "lastCommittedPoint": None,
        "startArrowhead": None, "endArrowhead": "arrow",
        "startBinding": {"elementId": "voice", "focus": 0, "gap": 1},
        "endBinding": {"elementId": "backend", "focus": 0, "gap": 1},
    }
    elements.append(arrow)
    # Webhook label
    elements.append(make_standalone_text(
        "webhook-label",
        x=int((sx + tx) / 2 - 70),
        y=int(sy + 30),
        text="webhook (call data)",
        font_size=13, color=C_GREEN, bg="#ffffff", align="left",
    ))

    # Backend → OpenAI (down)
    elements.append(make_arrow("a-be-openai", backend, "bottom", openai, "top", color=C_DARK))
    # OpenAI → Scoring (right)
    elements.append(make_arrow("a-openai-scoring", openai, "right", scoring, "left", color=C_DARK))
    # Scoring → Backend (up via right side of backend)
    sx2, sy2 = edge(scoring, "top")
    tx2, ty2 = edge(backend, "bottom")
    # Route: up from scoring, then left to backend's bottom
    pts2 = [[0, 0], [0, -((sy2 - ty2)/2)], [tx2 - sx2, -((sy2 - ty2)/2)], [tx2 - sx2, ty2 - sy2]]
    elements.append({
        "id": "a-scoring-be",
        "type": "arrow",
        "x": sx2, "y": sy2,
        "width": abs(tx2 - sx2),
        "height": abs(sy2 - ty2),
        "strokeColor": C_GREEN,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "solid",
        "roughness": 0,
        "opacity": 100,
        "groupIds": [], "frameId": None, "roundness": None,
        "seed": 67890, "version": 1, "versionNonce": 13579, "isDeleted": False,
        "boundElements": [], "updated": 1700000000000, "link": None, "locked": False,
        "elbowed": True,
        "points": pts2,
        "lastCommittedPoint": None,
        "startArrowhead": None, "endArrowhead": "arrow",
        "startBinding": {"elementId": "scoring", "focus": 0, "gap": 1},
        "endBinding": {"elementId": "backend", "focus": 0, "gap": 1},
    })
    elements.append(make_standalone_text(
        "score-label",
        x=int((sx2 + tx2) / 2 - 60),
        y=int((sy2 + ty2) / 2 - 25),
        text="fit score → dashboard",
        font_size=13, color=C_GREEN, bg="#ffffff", align="left",
    ))

    # PSTN label on voice -> phone arrow
    elements.append(make_standalone_text(
        "pstn-label",
        x=1255, y=235,
        text="PSTN",
        font_size=12, color=C_DARK, bg="#ffffff", align="center",
    ))

    # Tech stack chip at bottom
    elements.append(make_rect(
        "techstack", 100, 600, 1390, 70, "#fff9db", "#f59f00",
        roundness_value=12,
    ))
    elements.append(make_contained_text(
        "techstack", 100, 600, 1390, 70,
        "Tech stack:  Vite + React + TypeScript + Tailwind  ·  FastAPI + Python 3.12  ·  SQLite (MVP) / Postgres (v1)  ·  Bolna + Twilio  ·  OpenAI gpt-4o-mini",
        font_size=15,
    ))

    # Color legend (top right)
    elements.append(make_standalone_text(
        "legend",
        x=1250, y=80,
        text="Legend:\n🔵 Frontend\n🟣 Backend\n🟢 Scoring/DB\n🔴 External\n🟡 AI/ML",
        font_size=14, color=C_DARK, bg="transparent", align="left",
    ))

    return elements


# =====================================================================
# DIAGRAM 2 — Data model
# =====================================================================

def build_data_model():
    elements = []

    # Title
    elements.append(make_standalone_text(
        "dm-title", x=120, y=40,
        text="prescreen-ai · Data Model",
        font_size=26, color=C_DARK, align="left",
    ))
    elements.append(make_standalone_text(
        "dm-subtitle", x=120, y=75,
        text="4 tables · SQLite for MVP, Postgres for v1 · score + breakdown inlined on candidates (DD-3)",
        font_size=14, color=C_GRAY, align="left",
    ))

    # Helper for tables: header strip + body
    def make_table(rid, x, y, w, h, title, fields):
        # Body rectangle (background)
        body = make_rect(rid, x, y, w, h, "#ffffff", C_DARK, roundness_value=8)
        elements.append(body)

        body_text = title + "\n" + "─" * 28 + "\n" + "\n".join(fields)
        elements.append({
            "id": f"{rid}-text",
            "type": "text",
            "x": x + 12,
            "y": y + 14,
            "width": w - 24,
            "height": h - 28,
            "strokeColor": C_DARK,
            "backgroundColor": "transparent",
            "text": body_text,
            "rawText": body_text,
            "fontSize": 14,
            "fontFamily": 3,  # monospace
            "textAlign": "left",
            "verticalAlign": "top",
            "containerId": rid,
            "originalText": body_text,
            "autoResize": False,
            "lineHeight": 1.4,
            "baseline": 13,
            "roundness": None,
            **base_props(hash(f"{rid}-text") & 0xFFFFFF),
        })
        return body

    # campaigns
    campaigns = make_table(
        "campaigns", 120, 140, 320, 280,
        "campaigns",
        [
            "id            UUID PK",
            "role_title    str",
            "stack_reqs    JSONB",
            "comp_band     JSONB",
            "max_notice_d  int",
            "loc_req       JSONB",
            "work_auth     str",
            "custom_qs     JSONB",
            "created_at    timestamp",
            "updated_at    timestamp",
        ],
    )

    # candidates
    candidates = make_table(
        "candidates", 540, 140, 360, 380,
        "candidates",
        [
            "id              UUID PK",
            "campaign_id     UUID FK ──┐",
            "name            str",
            "phone           str (E.164)",
            "resume_link     str?",
            "state           enum",
            "─── score (inlined per DD-3) ───",
            "fit_score       int 0-100",
            "hard_dq_flag    bool",
            "score_breakdown JSONB",
            "─── decision ───",
            "recruiter_decis str?",
            "recruiter_note  str?",
            "decision_at     timestamp?",
        ],
    )

    # calls
    calls = make_table(
        "calls", 1000, 140, 340, 320,
        "calls",
        [
            "id              UUID PK",
            "candidate_id    UUID FK ──┐",
            "bolna_call_id   str UNIQUE",
            "state           enum",
            "started_at      timestamp?",
            "ended_at        timestamp?",
            "transcript_url  str?",
            "transcript_text text?",
            "recording_url   str?",
            "created_at      timestamp",
            "updated_at      timestamp",
        ],
    )

    # extractions
    extractions = make_table(
        "extractions", 1000, 540, 340, 360,
        "extractions",
        [
            "id              UUID PK",
            "call_id         UUID FK ──┐",
            "current_comp    JSONB",
            "expected_comp   JSONB",
            "notice_period_d int?",
            "loc_pref        JSONB",
            "work_auth       str?",
            "stack_exp       JSONB",
            "interest_level  int 1-5",
            "custom_answers  JSONB",
            "raw_json        JSONB",
            "extracted_at    timestamp",
        ],
    )

    # Cardinality arrows + labels
    elements.append(make_arrow(
        "fk-camp-cand", campaigns, "right", candidates, "left", color=C_DARK,
    ))
    elements.append(make_standalone_text(
        "card-camp-cand", x=460, y=265,
        text="1 — N", font_size=14, color=C_DARK, bg="#ffffff", align="center",
    ))

    elements.append(make_arrow(
        "fk-cand-calls", candidates, "right", calls, "left", color=C_DARK,
    ))
    elements.append(make_standalone_text(
        "card-cand-calls", x=920, y=290,
        text="1 — 1", font_size=14, color=C_DARK, bg="#ffffff", align="center",
    ))

    # calls -> extractions (bottom)
    elements.append(make_arrow(
        "fk-calls-ext", calls, "bottom", extractions, "top", color=C_DARK,
    ))
    elements.append(make_standalone_text(
        "card-calls-ext", x=1180, y=485,
        text="1 — 1", font_size=14, color=C_DARK, bg="#ffffff", align="center",
    ))

    # Note about deferred tables
    elements.append(make_rect(
        "note-deferred", 120, 540, 360, 200, "#fff9db", "#f59f00",
        roundness_value=12, stroke_style="dashed",
    ))
    elements.append(make_contained_text(
        "note-deferred", 120, 540, 360, 200,
        "Out of scope for MVP (§5.7):\n\n· no separate scores table\n  (inlined on candidates)\n· no recruiters / orgs / teams\n· no audit_log\n· no soft-deletes\n· no Alembic migrations\n  (schema from SQLModel)",
        font_size=13,
    ))

    return elements


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    emit_excalidraw(OUT_DIR / "hld_5_stage_flow.excalidraw", build_hld())
    emit_excalidraw(OUT_DIR / "data_model.excalidraw", build_data_model())
    print("OK — wrote diagrams to", OUT_DIR)


if __name__ == "__main__":
    main()
