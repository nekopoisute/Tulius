# backend/services/scanner.py
import hashlib, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from typing import Generator
from PIL import Image as PILImage

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".heic"}

def compute_hash(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def get_image_files(directory: str) -> Generator[str, None, None]:
    for p in Path(directory).rglob("*"):
        if p.suffix.lower() in IMAGE_EXTS and p.is_file():
            yield str(p)

def scan_directory(directory: str, conn: sqlite3.Connection) -> list[dict]:
    """扫描目录，返回新增图片列表（跳过已有 hash 的图片）"""
    existing_hashes = {
        row[0] for row in conn.execute("SELECT file_hash FROM images")
    }
    new_images = []
    for path in get_image_files(directory):
        file_hash = compute_hash(path)
        if file_hash in existing_hashes:
            continue
        try:
            with PILImage.open(path) as im:
                width, height = im.size
        except Exception:
            width, height = None, None
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT OR IGNORE INTO images (file_path, file_hash, width, height, created_at) VALUES (?, ?, ?, ?, ?)",
            (path, file_hash, width, height, now)
        )
        conn.commit()
        new_images.append({"file_path": path, "file_hash": file_hash})
        existing_hashes.add(file_hash)
    return new_images
