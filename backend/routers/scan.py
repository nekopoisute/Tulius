# backend/routers/scan.py
from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from backend.services.queue import start_scan, get_status, pause_scan, resume_scan

router = APIRouter(prefix="/scan", tags=["scan"])

class ScanRequest(BaseModel):
    directory: str

@router.post("/start")
async def start(body: ScanRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(start_scan, body.directory)
    return {"ok": True}

@router.get("/status")
def status():
    return get_status()

@router.post("/pause")
def pause():
    pause_scan()
    return {"ok": True}

@router.post("/resume")
def resume():
    resume_scan()
    return {"ok": True}
