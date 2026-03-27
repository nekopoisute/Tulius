# backend/routers/images.py
import os
from fastapi import APIRouter, Query
from backend.database import get_connection

router = APIRouter(prefix="/images", tags=["images"])

@router.get("/")
def list_images(
    tag_ids: list[int] = Query(default=[]),
    logic: str = Query(default="OR"),
    offset: int = 0,
    limit: int = 100,
):
    conn = get_connection()
    if not tag_ids:
        rows = conn.execute(
            "SELECT id, file_path, width, height, indexed_at, is_missing FROM images LIMIT ? OFFSET ?",
            (limit, offset)
        ).fetchall()
    elif logic == "AND":
        placeholders = ",".join("?" * len(tag_ids))
        rows = conn.execute(f"""
            SELECT i.id, i.file_path, i.width, i.height, i.indexed_at, i.is_missing
            FROM images i
            JOIN image_tags it ON it.image_id = i.id
            WHERE it.tag_id IN ({placeholders})
            GROUP BY i.id HAVING COUNT(DISTINCT it.tag_id) = ?
            LIMIT ? OFFSET ?
        """, (*tag_ids, len(tag_ids), limit, offset)).fetchall()
    else:  # OR
        placeholders = ",".join("?" * len(tag_ids))
        rows = conn.execute(f"""
            SELECT DISTINCT i.id, i.file_path, i.width, i.height, i.indexed_at, i.is_missing
            FROM images i
            JOIN image_tags it ON it.image_id = i.id
            WHERE it.tag_id IN ({placeholders})
            LIMIT ? OFFSET ?
        """, (*tag_ids, limit, offset)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/{image_id}/tags")
def get_image_tags(image_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.id, t.name, t.color, t.created_by, it.confidence
        FROM image_tags it JOIN tags t ON t.id = it.tag_id
        WHERE it.image_id = ?
    """, (image_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/{image_id}/tags/{tag_id}")
def add_image_tag(image_id: int, tag_id: int):
    conn = get_connection()
    conn.execute(
        "INSERT OR IGNORE INTO image_tags (image_id, tag_id, confidence) VALUES (?, ?, 1.0)",
        (image_id, tag_id)
    )
    conn.commit()
    conn.close()
    return {"ok": True}

@router.delete("/{image_id}/tags/{tag_id}")
def remove_image_tag(image_id: int, tag_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM image_tags WHERE image_id=? AND tag_id=?", (image_id, tag_id))
    conn.commit()
    conn.close()
    return {"ok": True}

@router.post("/check-missing")
def check_missing():
    """检查所有图片路径是否仍然存在，标记失效图片"""
    conn = get_connection()
    rows = conn.execute("SELECT id, file_path FROM images WHERE is_missing=0").fetchall()
    updated = 0
    for row in rows:
        if not os.path.exists(row["file_path"]):
            conn.execute("UPDATE images SET is_missing=1 WHERE id=?", (row["id"],))
            updated += 1
    conn.commit()
    conn.close()
    return {"marked_missing": updated}
