# backend/services/queue.py
import asyncio, logging
from dataclasses import dataclass, field
from backend.services.scanner import scan_directory
from backend.services.classifier import classify_image
from backend.database import get_connection

logger = logging.getLogger(__name__)

@dataclass
class ScanJob:
    directory: str
    total: int = 0
    processed: int = 0
    current_file: str = ""
    running: bool = False
    paused: bool = False
    _queue: asyncio.Queue = field(default_factory=asyncio.Queue)

_active_job: ScanJob | None = None

def get_status() -> dict:
    if _active_job is None:
        return {"running": False, "total": 0, "processed": 0, "current_file": None}
    return {
        "running": _active_job.running,
        "total": _active_job.total,
        "processed": _active_job.processed,
        "current_file": _active_job.current_file,
    }

def pause_scan():
    if _active_job:
        _active_job.paused = True

def resume_scan():
    if _active_job:
        _active_job.paused = False

async def start_scan(directory: str):
    global _active_job
    conn = get_connection()
    new_images = scan_directory(directory, conn)
    job = ScanJob(directory=directory, total=len(new_images), running=True)
    _active_job = job

    for img in new_images:
        while job.paused:
            await asyncio.sleep(0.5)
        job.current_file = img["file_path"]
        try:
            suggestions = classify_image(img["file_path"])
            for s in suggestions:
                zh_label = s["label"]
                conn.execute(
                    "INSERT OR IGNORE INTO tags (name, created_by) VALUES (?, 'ai')",
                    (zh_label,)
                )
                conn.commit()
                tag_row = conn.execute("SELECT id FROM tags WHERE name=?", (zh_label,)).fetchone()
                img_row = conn.execute("SELECT id FROM images WHERE file_path=?", (img["file_path"],)).fetchone()
                if tag_row and img_row:
                    conn.execute(
                        "INSERT OR IGNORE INTO image_tags (image_id, tag_id, confidence) VALUES (?,?,?)",
                        (img_row["id"], tag_row["id"], s["confidence"])
                    )
                    conn.commit()
        except Exception as e:
            logger.warning(f"推理失败 {img['file_path']}: {e}")
        job.processed += 1
        await asyncio.sleep(0)  # 让出事件循环

    job.running = False
    conn.close()
