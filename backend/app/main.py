
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os, json, time, requests
import docker
from sqlalchemy.orm import Session
# from .db import init_db, SessionLocal
from backend.app.db import init_db, SessionLocal
# from backend.app.routes import router   # if routes.py is also inside backend/app/

# from .db.models import Attempt
# from db import init_db, SessionLocal
# from routes import auth


app = FastAPI(title="LeetCloud Unified (Day2+Day3)")

# DB init
init_db()

# Docker client
client = docker.DockerClient(base_url='unix://var/run/docker.sock')

LABS_DIR = os.path.join(os.path.dirname(__file__), "labs")

def load_labs():
    labs = []
    for lab_id in os.listdir(LABS_DIR):
        lab_path = os.path.join(LABS_DIR, lab_id, "lab.json")
        if os.path.isfile(lab_path):
            with open(lab_path) as f:
                labs.append(json.load(f))
    return labs

class StartRequest(BaseModel):
    lab_id: str

@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/labs")
def labs():
    return load_labs()

@app.post("/attempts/start")
def start_attempt(req: StartRequest):
    labs = {l["id"]: l for l in load_labs()}
    if req.lab_id not in labs:
        raise HTTPException(status_code=404, detail="lab not found")
    lab = labs[req.lab_id]

    db: Session = SessionLocal()
    attempt = Attempt(lab_id=req.lab_id, status="starting")
    db.add(attempt); db.commit(); db.refresh(attempt)

    lab_dir = os.path.join(LABS_DIR, req.lab_id)
    image_tag = f"leetcloud-{req.lab_id}:latest"
    try:
        # Build image
        for _ in client.api.build(path=lab_dir, tag=image_tag, decode=True):
            pass

        if req.lab_id == "hello-world":
            container = client.containers.run(image_tag, detach=True)
            attempt.container_id = container.id
            attempt.status = "running"
            db.commit()
            return {"attempt_id": attempt.id, "lab_id": req.lab_id, "container_id": container.short_id}
        elif req.lab_id == "nginx":
            container = client.containers.run(image_tag, detach=True)
            attempt.container_id = container.id
            attempt.status = "running"
            db.commit()
            return {"attempt_id": attempt.id, "lab_id": req.lab_id, "container_id": container.short_id}
        else:
            attempt.status = "error"; db.commit()
            raise HTTPException(400, "unknown lab")
    except Exception as e:
        attempt.status = "error"; db.commit()
        raise HTTPException(500, f"start failed: {e}")

@app.post("/attempts/{attempt_id}/grade")
def grade_attempt(attempt_id: int):
    db: Session = SessionLocal()
    attempt: Attempt | None = db.query(Attempt).filter(Attempt.id == attempt_id).first()
    if not attempt:
        raise HTTPException(404, "attempt not found")

    labs = {l["id"]: l for l in load_labs()}
    lab = labs.get(attempt.lab_id)
    if not lab:
        raise HTTPException(404, "lab not found")

    try:
        container = client.containers.get(attempt.container_id) if attempt.container_id else None
        if attempt.lab_id == "hello-world":
            if container:
                exit_code = container.wait()["StatusCode"]
                logs = container.logs().decode()
                passed = (lab["expected"] in logs)
                container.remove(force=True)
            else:
                passed = False
                logs = "no container"
            attempt.status = "passed" if passed else "failed"
            db.commit()
            return {"lab_id": attempt.lab_id, "attempt_id": attempt.id, "passed": passed, "logs": logs}

        elif attempt.lab_id == "nginx":
            if not container:
                raise Exception("nginx container missing")
            container.reload()
            networks = container.attrs["NetworkSettings"]["Networks"]
            ip = None
            for net in networks.values():
                if net.get("IPAddress"):
                    ip = net["IPAddress"]; break
            if not ip:
                raise Exception("no container IP found")
            time.sleep(1)
            r = requests.get(f"http://{ip}:80/", timeout=5)
            passed = (lab["expected"] in r.text)
            container.remove(force=True)
            attempt.status = "passed" if passed else "failed"
            db.commit()
            return {"lab_id": attempt.lab_id, "attempt_id": attempt.id, "passed": passed, "http_status": r.status_code}

        else:
            raise Exception("unknown lab")
    except Exception as e:
        attempt.status = "error"; db.commit()
        raise HTTPException(500, f"grade failed: {e}")

# Serve static UI
app.mount("/ui", StaticFiles(directory="frontend", html=True), name="ui")

@app.get("/", response_class=HTMLResponse)
def root_page():
    return "<h3>LeetCloud Backend</h3><p>See <a href='/ui'>UI</a> or <a href='/labs'>/labs</a></p>"
