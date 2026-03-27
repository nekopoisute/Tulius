# backend/routers/tags.py
from fastapi import APIRouter, HTTPException
from backend.database import get_connection
from backend.models import TagOut, TagCreate

router = APIRouter(prefix="/tags", tags=["tags"])

@router.get("/", response_model=list[TagOut])
def list_tags():
    conn = get_connection()
    rows = conn.execute("SELECT id, name, color, created_by FROM tags ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/", response_model=TagOut)
def create_tag(body: TagCreate):
    conn = get_connection()
    try:
        conn.execute("INSERT INTO tags (name, color, created_by) VALUES (?, ?, 'user')", (body.name, body.color))
        conn.commit()
        row = conn.execute("SELECT id, name, color, created_by FROM tags WHERE name=?", (body.name,)).fetchone()
        return dict(row)
    except Exception:
        raise HTTPException(status_code=409, detail="标签已存在")
    finally:
        conn.close()

@router.delete("/{tag_id}")
def delete_tag(tag_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM tags WHERE id=?", (tag_id,))
    conn.commit()
    conn.close()
    return {"ok": True}
