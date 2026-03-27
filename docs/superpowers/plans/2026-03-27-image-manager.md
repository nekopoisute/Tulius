# 离线图片管理系统 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个支持10万+图片、离线 AI 自动分类、用户自定义中文标签的桌面图片管理系统。

**Architecture:** Tauri 作为桌面壳，启动时拉起 Python FastAPI sidecar 进程；前端 React 通过 HTTP 与后端通信；SQLite + sqlite-vec 存储数据和 CLIP 向量；CLIP ONNX 模型在后台队列中批量推理，结果翻译为中文标签建议给用户。

**Tech Stack:** Tauri 2, React 18, react-window, Python 3.11, FastAPI, SQLite, sqlite-vec, ONNX Runtime, CLIP (clip-vit-base-patch32)

---

## 文件结构

```
SuperImageEnergine/
├── src-tauri/                  # Tauri 配置与壳
│   ├── src/
│   │   ├── main.rs             # Tauri 入口，启动 Python sidecar
│   │   └── lib.rs              # Tauri commands
│   ├── Cargo.toml
│   └── tauri.conf.json         # sidecar 配置，随机端口
│
├── backend/                    # Python FastAPI 后端
│   ├── main.py                 # FastAPI 入口，端口写入临时文件
│   ├── database.py             # SQLite 连接、建表、迁移
│   ├── models.py               # Pydantic 数据模型
│   ├── routers/
│   │   ├── images.py           # /images 路由（列表、详情、扫描）
│   │   ├── tags.py             # /tags 路由（CRUD）
│   │   └── scan.py             # /scan 路由（扫描进度、暂停/恢复）
│   ├── services/
│   │   ├── scanner.py          # 文件扫描、hash 计算、增量检测
│   │   ├── clip_inference.py   # CLIP ONNX 推理、向量生成
│   │   ├── classifier.py       # 零样本分类、英文→中文映射
│   │   └── queue.py            # 后台推理队列（asyncio）
│   ├── label_map.py            # 英文→中文标签映射表
│   └── requirements.txt
│
├── src/                        # React 前端
│   ├── main.tsx                # React 入口
│   ├── App.tsx                 # 根组件，三栏布局
│   ├── api/
│   │   └── client.ts           # HTTP 客户端，读取后端端口
│   ├── components/
│   │   ├── TagTree.tsx         # 左栏：标签树 + 过滤
│   │   ├── ImageGrid.tsx       # 中栏：虚拟列表图片网格
│   │   ├── DetailPanel.tsx     # 右栏：详情面板（220px）
│   │   ├── FullscreenViewer.tsx# 全屏预览
│   │   └── ScanProgress.tsx    # 扫描进度条
│   ├── store/
│   │   └── useAppStore.ts      # Zustand 全局状态
│   └── types.ts                # 前端类型定义
│
├── tests/
│   ├── backend/
│   │   ├── test_database.py
│   │   ├── test_scanner.py
│   │   ├── test_classifier.py
│   │   └── test_api.py
│   └── frontend/               # (vitest)
│       └── ImageGrid.test.tsx
│
└── package.json                # 前端依赖
```

---

## Task 1: Python 后端项目初始化

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/main.py`
- Create: `backend/database.py`
- Create: `backend/models.py`

- [ ] **Step 1: 创建 requirements.txt**

```
fastapi==0.111.0
uvicorn==0.29.0
sqlalchemy==2.0.30
onnxruntime==1.18.0
Pillow==10.3.0
numpy==1.26.4
httpx==0.27.0
pytest==8.2.0
pytest-asyncio==0.23.7
```

- [ ] **Step 2: 安装依赖**

```bash
cd backend
pip install -r requirements.txt
```

预期输出：`Successfully installed fastapi-0.111.0 uvicorn-0.29.0 ...`

- [ ] **Step 3: 写 database.py**

```python
# backend/database.py
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(os.environ.get("SIE_DB_PATH", "~/.sie/library.db")).expanduser()

def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL UNIQUE,
            file_hash TEXT NOT NULL,
            width INTEGER,
            height INTEGER,
            created_at TEXT,
            indexed_at TEXT,
            is_missing INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            color TEXT NOT NULL DEFAULT '#6366f1',
            created_by TEXT NOT NULL DEFAULT 'user'
        );

        CREATE TABLE IF NOT EXISTS image_tags (
            image_id INTEGER NOT NULL REFERENCES images(id) ON DELETE CASCADE,
            tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
            confidence REAL NOT NULL DEFAULT 1.0,
            PRIMARY KEY (image_id, tag_id)
        );

        CREATE TABLE IF NOT EXISTS embeddings (
            image_id INTEGER PRIMARY KEY REFERENCES images(id) ON DELETE CASCADE,
            vector BLOB NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_images_hash ON images(file_hash);
        CREATE INDEX IF NOT EXISTS idx_image_tags_tag ON image_tags(tag_id);
    """)
    conn.commit()
    conn.close()
```

- [ ] **Step 4: 写 models.py**

```python
# backend/models.py
from pydantic import BaseModel
from typing import Optional

class TagOut(BaseModel):
    id: int
    name: str
    color: str
    created_by: str

class TagCreate(BaseModel):
    name: str
    color: str = "#6366f1"

class ImageTagOut(BaseModel):
    tag: TagOut
    confidence: float

class ImageOut(BaseModel):
    id: int
    file_path: str
    width: Optional[int]
    height: Optional[int]
    indexed_at: Optional[str]
    is_missing: bool
    tags: list[ImageTagOut] = []

class ScanStatus(BaseModel):
    running: bool
    total: int
    processed: int
    current_file: Optional[str]
```

- [ ] **Step 5: 写 main.py**

```python
# backend/main.py
import os, sys, socket
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db

app = FastAPI(title="SuperImageEngine Backend")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    port_file = Path(os.environ.get("SIE_PORT_FILE", "~/.sie/port")).expanduser()
    port_file.parent.mkdir(parents=True, exist_ok=True)
    port_file.write_text(str(port))
    uvicorn.run(app, host="127.0.0.1", port=port)
```

- [ ] **Step 6: 验证后端启动**

```bash
cd backend
python main.py &
sleep 2
curl http://127.0.0.1:$(cat ~/.sie/port)/health
```

预期输出：`{"status":"ok"}`

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat: init Python FastAPI backend with SQLite schema"
```

---

## Task 2: 文件扫描器

**Files:**
- Create: `backend/services/scanner.py`
- Create: `tests/backend/test_scanner.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/backend/test_scanner.py
import os, tempfile, hashlib
from pathlib import Path
from backend.services.scanner import compute_hash, scan_directory, get_image_files

def test_compute_hash_consistent(tmp_path):
    f = tmp_path / "test.jpg"
    f.write_bytes(b"fake image data")
    h1 = compute_hash(str(f))
    h2 = compute_hash(str(f))
    assert h1 == h2
    assert len(h1) == 64  # sha256 hex

def test_get_image_files_finds_images(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"")
    (tmp_path / "b.png").write_bytes(b"")
    (tmp_path / "c.txt").write_bytes(b"")
    results = get_image_files(str(tmp_path))
    names = {Path(r).name for r in results}
    assert "a.jpg" in names
    assert "b.png" in names
    assert "c.txt" not in names

def test_scan_directory_skips_duplicates(tmp_path):
    img = tmp_path / "img.jpg"
    img.write_bytes(b"image")
    import sqlite3
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("""CREATE TABLE images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_path TEXT UNIQUE, file_hash TEXT,
        width INTEGER, height INTEGER,
        created_at TEXT, indexed_at TEXT, is_missing INTEGER DEFAULT 0
    )""")
    conn.commit()
    results1 = scan_directory(str(tmp_path), conn)
    results2 = scan_directory(str(tmp_path), conn)
    assert len(results1) == 1
    assert len(results2) == 0  # 第二次扫描跳过已有的
    conn.close()
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd backend
pytest ../tests/backend/test_scanner.py -v
```

预期：`ImportError: cannot import name 'compute_hash' from 'backend.services.scanner'`

- [ ] **Step 3: 写 scanner.py**

```python
# backend/services/scanner.py
import hashlib, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from typing import Generator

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
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT OR IGNORE INTO images (file_path, file_hash, created_at) VALUES (?, ?, ?)",
            (path, file_hash, now)
        )
        conn.commit()
        new_images.append({"file_path": path, "file_hash": file_hash})
        existing_hashes.add(file_hash)
    return new_images
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest ../tests/backend/test_scanner.py -v
```

预期：`3 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/services/scanner.py tests/backend/test_scanner.py
git commit -m "feat: add file scanner with dedup by hash"
```

---

## Task 3: CLIP 推理 + 英文→中文分类器

**Files:**
- Create: `backend/label_map.py`
- Create: `backend/services/clip_inference.py`
- Create: `backend/services/classifier.py`
- Create: `tests/backend/test_classifier.py`

- [ ] **Step 1: 下载 CLIP ONNX 模型**

```bash
pip install git+https://github.com/openai/CLIP.git
python -c "
import clip, torch
model, _ = clip.load('ViT-B/32', device='cpu')
# 导出 visual encoder 为 ONNX
import torch.onnx
dummy = torch.zeros(1, 3, 224, 224)
torch.onnx.export(model.visual, dummy, 'backend/clip_visual.onnx',
    input_names=['image'], output_names=['embedding'],
    dynamic_axes={'image': {0: 'batch'}, 'embedding': {0: 'batch'}},
    opset_version=14)
print('导出成功')
"
```

预期输出：`导出成功`，生成 `backend/clip_visual.onnx`（约 350MB）

- [ ] **Step 2: 写 label_map.py**

```python
# backend/label_map.py
LABEL_MAP: dict[str, str] = {
    "cat": "猫", "dog": "狗", "bird": "鸟", "fish": "鱼",
    "food": "食物", "fruit": "水果", "vegetable": "蔬菜",
    "landscape": "风景", "mountain": "山", "ocean": "海洋",
    "forest": "森林", "sky": "天空", "sunset": "日落",
    "city": "城市", "street": "街道", "building": "建筑",
    "architecture": "建筑", "interior": "室内", "room": "房间",
    "portrait": "人像", "person": "人物", "crowd": "人群",
    "baby": "婴儿", "child": "儿童",
    "night": "夜景", "dark": "暗光", "light": "光线",
    "flower": "花卉", "plant": "植物", "tree": "树木",
    "car": "汽车", "vehicle": "交通工具", "airplane": "飞机",
    "boat": "船只", "train": "火车",
    "art": "艺术", "painting": "绘画", "drawing": "插画",
    "screenshot": "截图", "document": "文档",
    "sport": "运动", "game": "游戏",
    "animal": "动物", "nature": "自然",
}

# 用于零样本分类的文本提示（英文，CLIP理解）
CLIP_PROMPTS = [f"a photo of {k}" for k in LABEL_MAP.keys()]
PROMPT_KEYS = list(LABEL_MAP.keys())
```

- [ ] **Step 3: 写 clip_inference.py**

```python
# backend/services/clip_inference.py
import numpy as np
import onnxruntime as ort
from PIL import Image
from pathlib import Path

MODEL_PATH = Path(__file__).parent.parent / "clip_visual.onnx"
_session: ort.InferenceSession | None = None

def _get_session() -> ort.InferenceSession:
    global _session
    if _session is None:
        _session = ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])
    return _session

def preprocess_image(image_path: str) -> np.ndarray:
    """将图片预处理为 CLIP 输入格式 (1, 3, 224, 224) float32"""
    img = Image.open(image_path).convert("RGB").resize((224, 224))
    arr = np.array(img, dtype=np.float32) / 255.0
    mean = np.array([0.48145466, 0.4578275, 0.40821073])
    std = np.array([0.26862954, 0.26130258, 0.27577711])
    arr = (arr - mean) / std
    return arr.transpose(2, 0, 1)[np.newaxis]  # (1, 3, 224, 224)

def get_image_embedding(image_path: str) -> np.ndarray:
    """返回 L2 归一化的 CLIP 图像向量 (512,)"""
    sess = _get_session()
    inp = preprocess_image(image_path)
    embedding = sess.run(["embedding"], {"image": inp})[0][0]
    norm = np.linalg.norm(embedding)
    return (embedding / norm).astype(np.float32)
```

- [ ] **Step 4: 写 classifier.py**

```python
# backend/services/classifier.py
import numpy as np
import clip
import torch
from backend.label_map import LABEL_MAP, CLIP_PROMPTS, PROMPT_KEYS
from backend.services.clip_inference import get_image_embedding

_text_features: np.ndarray | None = None

def _get_text_features() -> np.ndarray:
    """预计算所有类别文本向量（启动时调用一次）"""
    global _text_features
    if _text_features is None:
        model, _ = clip.load("ViT-B/32", device="cpu")
        tokens = clip.tokenize(CLIP_PROMPTS)
        with torch.no_grad():
            feats = model.encode_text(tokens).float()
            feats /= feats.norm(dim=-1, keepdim=True)
        _text_features = feats.numpy()
    return _text_features

def classify_image(image_path: str, threshold: float = 0.22) -> list[dict]:
    """
    返回置信度超过阈值的中文标签列表。
    [{"label": "猫", "confidence": 0.87}, ...]
    """
    img_feat = get_image_embedding(image_path)           # (512,)
    txt_feats = _get_text_features()                     # (N, 512)
    similarities = txt_feats @ img_feat                  # (N,)
    results = []
    for i, score in enumerate(similarities):
        if float(score) >= threshold:
            en_key = PROMPT_KEYS[i]
            zh_label = LABEL_MAP[en_key]
            results.append({"label": zh_label, "confidence": round(float(score), 4)})
    results.sort(key=lambda x: x["confidence"], reverse=True)
    return results
```

- [ ] **Step 5: 写失败测试**

```python
# tests/backend/test_classifier.py
import numpy as np
from unittest.mock import patch, MagicMock
from backend.services.classifier import classify_image

def _mock_img_feat():
    v = np.zeros(512, dtype=np.float32)
    v[0] = 1.0
    return v

def _mock_text_feats():
    # 构造使第0个类别相似度=0.9，其余=0.1
    feats = np.full((len(__import__('backend.label_map', fromlist=['PROMPT_KEYS']).PROMPT_KEYS), 512), 0.1 / 512, dtype=np.float32)
    feats[0][0] = 0.9
    return feats

def test_classify_returns_chinese_labels():
    with patch("backend.services.classifier.get_image_embedding", return_value=_mock_img_feat()), \
         patch("backend.services.classifier._get_text_features", return_value=_mock_text_feats()):
        results = classify_image("fake_path.jpg", threshold=0.05)
    assert len(results) > 0
    for r in results:
        assert "label" in r
        assert "confidence" in r
        # 验证是中文标签
        assert any('\u4e00' <= c <= '\u9fff' for c in r["label"])

def test_classify_threshold_filters():
    with patch("backend.services.classifier.get_image_embedding", return_value=_mock_img_feat()), \
         patch("backend.services.classifier._get_text_features", return_value=_mock_text_feats()):
        results_high = classify_image("fake.jpg", threshold=0.95)
        results_low = classify_image("fake.jpg", threshold=0.01)
    assert len(results_high) < len(results_low)
```

- [ ] **Step 6: 运行测试确认通过**

```bash
pytest ../tests/backend/test_classifier.py -v
```

预期：`2 passed`

- [ ] **Step 7: Commit**

```bash
git add backend/label_map.py backend/services/clip_inference.py backend/services/classifier.py tests/backend/test_classifier.py
git commit -m "feat: add CLIP ONNX inference and Chinese label classifier"
```

---

## Task 4: 后台推理队列

**Files:**
- Create: `backend/services/queue.py`

- [ ] **Step 1: 写 queue.py**

```python
# backend/services/queue.py
import asyncio, logging
from dataclasses import dataclass, field
from typing import Callable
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
            # 写入 AI 建议标签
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
```

- [ ] **Step 2: Commit**

```bash
git add backend/services/queue.py
git commit -m "feat: add async background inference queue with pause/resume"
```

---

## Task 5: API 路由

**Files:**
- Create: `backend/routers/images.py`
- Create: `backend/routers/tags.py`
- Create: `backend/routers/scan.py`
- Modify: `backend/main.py`
- Create: `tests/backend/test_api.py`

- [ ] **Step 1: 写 tags.py 路由**

```python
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
```

- [ ] **Step 2: 写 images.py 路由**

```python
# backend/routers/images.py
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
```

- [ ] **Step 3: 写 scan.py 路由**

```python
# backend/routers/scan.py
import asyncio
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
```

- [ ] **Step 4: 注册路由到 main.py**

在 `backend/main.py` 的 `startup` 函数后，`health` 路由前添加：

```python
from backend.routers import images, tags, scan
app.include_router(images.router)
app.include_router(tags.router)
app.include_router(scan.router)
```

- [ ] **Step 5: 写 API 集成测试**

```python
# tests/backend/test_api.py
import pytest
from fastapi.testclient import TestClient
import os

os.environ["SIE_DB_PATH"] = "/tmp/test_sie.db"

from backend.main import app
client = TestClient(app)

def setup_function():
    from backend.database import init_db
    import sqlite3
    try:
        os.remove("/tmp/test_sie.db")
    except FileNotFoundError:
        pass
    init_db()

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_create_and_list_tags():
    r = client.post("/tags/", json={"name": "测试标签", "color": "#ff0000"})
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "测试标签"
    assert data["created_by"] == "user"

    r2 = client.get("/tags/")
    names = [t["name"] for t in r2.json()]
    assert "测试标签" in names

def test_duplicate_tag_returns_409():
    client.post("/tags/", json={"name": "重复标签"})
    r = client.post("/tags/", json={"name": "重复标签"})
    assert r.status_code == 409

def test_list_images_empty():
    r = client.get("/images/")
    assert r.status_code == 200
    assert r.json() == []
```

- [ ] **Step 6: 运行测试**

```bash
pytest ../tests/backend/test_api.py -v
```

预期：`4 passed`

- [ ] **Step 7: Commit**

```bash
git add backend/routers/ backend/main.py tests/backend/test_api.py
git commit -m "feat: add REST API routes for images, tags, and scan"
```

---

## Task 6: Tauri 项目初始化 + Python sidecar

**Files:**
- Create: `src-tauri/tauri.conf.json`（由 create-tauri-app 生成后修改）
- Modify: `src-tauri/src/main.rs`

- [ ] **Step 1: 初始化 Tauri + React 项目**

```bash
cd D:/SuperImageEnergine
npm create tauri-app@latest . -- --template react-ts --manager npm
npm install
```

预期：生成 `src/`, `src-tauri/`, `package.json`

- [ ] **Step 2: 安装前端依赖**

```bash
npm install react-window @types/react-window zustand
npm install -D @types/react @types/react-dom
```

- [ ] **Step 3: 配置 sidecar（tauri.conf.json）**

在 `src-tauri/tauri.conf.json` 的 `bundle.resources` 中加入 Python 后端，并配置 sidecar：

```json
{
  "app": {
    "security": {
      "csp": null
    }
  },
  "bundle": {
    "resources": {
      "backend/**/*": "backend/",
      "backend/clip_visual.onnx": "clip_visual.onnx"
    },
    "externalBin": []
  }
}
```

- [ ] **Step 4: 修改 main.rs 启动 Python sidecar**

```rust
// src-tauri/src/main.rs
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::Command;
use std::path::PathBuf;

fn main() {
    let backend_dir = if cfg!(debug_assertions) {
        PathBuf::from("backend")
    } else {
        tauri::utils::platform::resource_dir(
            &tauri::utils::config::PackageInfo { name: "sie".into(), version: "0.1.0".parse().unwrap(), authors: "", description: "" },
            &std::env::var("TAURI_RESOURCE_DIR").unwrap_or_default().into()
        ).unwrap_or_default().join("backend")
    };

    let _child = Command::new("python")
        .arg(backend_dir.join("main.py"))
        .spawn()
        .expect("无法启动 Python 后端");

    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
```

- [ ] **Step 5: 验证开发模式启动**

```bash
npm run tauri dev
```

预期：Tauri 窗口打开，React 默认页面显示

- [ ] **Step 6: Commit**

```bash
git add src-tauri/ src/ package.json package-lock.json
git commit -m "feat: init Tauri + React project with Python sidecar"
```

---

## Task 7: 前端 API 客户端 + 全局状态

**Files:**
- Create: `src/api/client.ts`
- Create: `src/store/useAppStore.ts`
- Create: `src/types.ts`

- [ ] **Step 1: 写 types.ts**

```typescript
// src/types.ts
export interface Tag {
  id: number;
  name: string;
  color: string;
  created_by: "user" | "ai";
}

export interface ImageTag {
  id: number;
  name: string;
  color: string;
  created_by: "user" | "ai";
  confidence: number;
}

export interface ImageItem {
  id: number;
  file_path: string;
  width: number | null;
  height: number | null;
  indexed_at: string | null;
  is_missing: boolean;
}

export interface ScanStatus {
  running: boolean;
  total: number;
  processed: number;
  current_file: string | null;
}
```

- [ ] **Step 2: 写 client.ts**

```typescript
// src/api/client.ts
import { Tag, ImageItem, ImageTag, ScanStatus } from "../types";

async function getBaseUrl(): Promise<string> {
  // 读取 Python 后端写入的端口文件
  const { readTextFile, BaseDirectory } = await import("@tauri-apps/plugin-fs");
  const port = await readTextFile("port", { baseDir: BaseDirectory.Home }).catch(() => "8000");
  return `http://127.0.0.1:${port.trim()}`;
}

let _baseUrl: string | null = null;
async function baseUrl() {
  if (!_baseUrl) _baseUrl = await getBaseUrl();
  return _baseUrl;
}

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${await baseUrl()}${path}`);
  return r.json();
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${await baseUrl()}${path}`, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  return r.json();
}

async function del(path: string) {
  await fetch(`${await baseUrl()}${path}`, { method: "DELETE" });
}

export const api = {
  tags: {
    list: () => get<Tag[]>("/tags/"),
    create: (name: string, color: string) => post<Tag>("/tags/", { name, color }),
    delete: (id: number) => del(`/tags/${id}`),
  },
  images: {
    list: (tagIds: number[] = [], logic: "OR" | "AND" = "OR", offset = 0, limit = 200) => {
      const params = new URLSearchParams();
      tagIds.forEach((id) => params.append("tag_ids", String(id)));
      params.set("logic", logic);
      params.set("offset", String(offset));
      params.set("limit", String(limit));
      return get<ImageItem[]>(`/images/?${params}`);
    },
    getTags: (imageId: number) => get<ImageTag[]>(`/images/${imageId}/tags`),
    addTag: (imageId: number, tagId: number) => post(`/images/${imageId}/tags/${tagId}`),
    removeTag: (imageId: number, tagId: number) => del(`/images/${imageId}/tags/${tagId}`),
  },
  scan: {
    start: (directory: string) => post("/scan/start", { directory }),
    status: () => get<ScanStatus>("/scan/status"),
    pause: () => post("/scan/pause"),
    resume: () => post("/scan/resume"),
  },
};
```

- [ ] **Step 3: 写 useAppStore.ts**

```typescript
// src/store/useAppStore.ts
import { create } from "zustand";
import { Tag, ImageItem, ScanStatus } from "../types";
import { api } from "../api/client";

interface AppState {
  tags: Tag[];
  images: ImageItem[];
  selectedImageId: number | null;
  selectedTagIds: number[];
  filterLogic: "OR" | "AND";
  scanStatus: ScanStatus;

  loadTags: () => Promise<void>;
  loadImages: () => Promise<void>;
  selectImage: (id: number | null) => void;
  toggleTagFilter: (tagId: number) => void;
  setFilterLogic: (logic: "OR" | "AND") => void;
  pollScanStatus: () => void;
}

export const useAppStore = create<AppState>((set, get) => ({
  tags: [],
  images: [],
  selectedImageId: null,
  selectedTagIds: [],
  filterLogic: "OR",
  scanStatus: { running: false, total: 0, processed: 0, current_file: null },

  loadTags: async () => {
    const tags = await api.tags.list();
    set({ tags });
  },

  loadImages: async () => {
    const { selectedTagIds, filterLogic } = get();
    const images = await api.images.list(selectedTagIds, filterLogic);
    set({ images });
  },

  selectImage: (id) => set({ selectedImageId: id }),

  toggleTagFilter: (tagId) => {
    const { selectedTagIds } = get();
    const next = selectedTagIds.includes(tagId)
      ? selectedTagIds.filter((id) => id !== tagId)
      : [...selectedTagIds, tagId];
    set({ selectedTagIds: next });
    get().loadImages();
  },

  setFilterLogic: (logic) => {
    set({ filterLogic: logic });
    get().loadImages();
  },

  pollScanStatus: () => {
    const poll = async () => {
      const status = await api.scan.status();
      set({ scanStatus: status });
      if (status.running) {
        setTimeout(poll, 1000);
      } else {
        get().loadImages();
        get().loadTags();
      }
    };
    poll();
  },
}));
```

- [ ] **Step 4: Commit**

```bash
git add src/types.ts src/api/client.ts src/store/useAppStore.ts
git commit -m "feat: add frontend API client and Zustand store"
```

---

## Task 8: 前端三栏布局 + 组件

**Files:**
- Modify: `src/App.tsx`
- Create: `src/components/TagTree.tsx`
- Create: `src/components/ImageGrid.tsx`
- Create: `src/components/DetailPanel.tsx`
- Create: `src/components/ScanProgress.tsx`
- Create: `src/components/FullscreenViewer.tsx`

- [ ] **Step 1: 写 App.tsx 三栏布局**

```tsx
// src/App.tsx
import { useEffect } from "react";
import { TagTree } from "./components/TagTree";
import { ImageGrid } from "./components/ImageGrid";
import { DetailPanel } from "./components/DetailPanel";
import { ScanProgress } from "./components/ScanProgress";
import { useAppStore } from "./store/useAppStore";

export default function App() {
  const { loadTags, loadImages } = useAppStore();

  useEffect(() => {
    loadTags();
    loadImages();
  }, []);

  return (
    <div style={{ display: "flex", height: "100vh", overflow: "hidden", fontFamily: "system-ui" }}>
      {/* 左栏：标签树 180px */}
      <div style={{ width: 180, flexShrink: 0, borderRight: "1px solid #e5e7eb", overflow: "auto" }}>
        <TagTree />
      </div>

      {/* 中栏：图片网格，flex:1 */}
      <div style={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column" }}>
        <ScanProgress />
        <ImageGrid />
      </div>

      {/* 右栏：详情面板 220px */}
      <div style={{ width: 220, flexShrink: 0, borderLeft: "1px solid #e5e7eb", overflow: "auto" }}>
        <DetailPanel />
      </div>
    </div>
  );
}
```

- [ ] **Step 2: 写 TagTree.tsx**

```tsx
// src/components/TagTree.tsx
import { useState } from "react";
import { useAppStore } from "../store/useAppStore";
import { api } from "../api/client";

export function TagTree() {
  const { tags, selectedTagIds, filterLogic, toggleTagFilter, setFilterLogic, loadTags } = useAppStore();
  const [newTagName, setNewTagName] = useState("");

  const handleCreate = async () => {
    if (!newTagName.trim()) return;
    await api.tags.create(newTagName.trim(), "#6366f1");
    setNewTagName("");
    loadTags();
  };

  return (
    <div style={{ padding: 8 }}>
      <div style={{ fontSize: 11, color: "#6b7280", marginBottom: 4 }}>标签过滤</div>

      {/* AND/OR 切换 */}
      <div style={{ display: "flex", gap: 4, marginBottom: 8 }}>
        {(["OR", "AND"] as const).map((l) => (
          <button
            key={l}
            onClick={() => setFilterLogic(l)}
            style={{
              flex: 1, fontSize: 11, padding: "2px 0", cursor: "pointer",
              background: filterLogic === l ? "#6366f1" : "#f3f4f6",
              color: filterLogic === l ? "#fff" : "#374151",
              border: "none", borderRadius: 4,
            }}
          >
            {l}
          </button>
        ))}
      </div>

      {/* 标签列表 */}
      {tags.map((tag) => (
        <div
          key={tag.id}
          onClick={() => toggleTagFilter(tag.id)}
          style={{
            padding: "4px 6px", borderRadius: 4, cursor: "pointer", marginBottom: 2,
            background: selectedTagIds.includes(tag.id) ? "#ede9fe" : "transparent",
            display: "flex", alignItems: "center", gap: 6,
          }}
        >
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: tag.color, flexShrink: 0 }} />
          <span style={{ fontSize: 13, color: "#111827", flex: 1 }}>{tag.name}</span>
          {tag.created_by === "ai" && (
            <span style={{ fontSize: 10, color: "#9ca3af" }}>AI</span>
          )}
        </div>
      ))}

      {/* 新建标签 */}
      <div style={{ marginTop: 8 }}>
        <input
          value={newTagName}
          onChange={(e) => setNewTagName(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleCreate()}
          placeholder="新建标签..."
          style={{ width: "100%", fontSize: 12, padding: "4px 6px", border: "1px solid #e5e7eb", borderRadius: 4, boxSizing: "border-box" }}
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 3: 写 ImageGrid.tsx（虚拟列表）**

```tsx
// src/components/ImageGrid.tsx
import { useRef, useState, useCallback, useEffect } from "react";
import { FixedSizeGrid } from "react-window";
import { useAppStore } from "../store/useAppStore";
import { FullscreenViewer } from "./FullscreenViewer";
import { convertFileSrc } from "@tauri-apps/api/core";

const ITEM_SIZE = 160;
const GAP = 4;

export function ImageGrid() {
  const { images, selectImage } = useAppStore();
  const containerRef = useRef<HTMLDivElement>(null);
  const [containerWidth, setContainerWidth] = useState(800);
  const [fullscreenPath, setFullscreenPath] = useState<string | null>(null);

  useEffect(() => {
    const obs = new ResizeObserver(([e]) => setContainerWidth(e.contentRect.width));
    if (containerRef.current) obs.observe(containerRef.current);
    return () => obs.disconnect();
  }, []);

  const colCount = Math.max(1, Math.floor(containerWidth / (ITEM_SIZE + GAP)));
  const rowCount = Math.ceil(images.length / colCount);

  const Cell = useCallback(({ columnIndex, rowIndex, style }: { columnIndex: number; rowIndex: number; style: React.CSSProperties }) => {
    const idx = rowIndex * colCount + columnIndex;
    if (idx >= images.length) return null;
    const img = images[idx];
    const src = img.is_missing ? "" : convertFileSrc(img.file_path);
    return (
      <div
        style={{ ...style, padding: GAP / 2 }}
        onClick={() => { selectImage(img.id); }}
        onDoubleClick={() => setFullscreenPath(img.file_path)}
      >
        <div style={{ width: "100%", height: "100%", background: "#f3f4f6", borderRadius: 6, overflow: "hidden", position: "relative" }}>
          {img.is_missing ? (
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#9ca3af", fontSize: 12 }}>失效</div>
          ) : (
            <img src={src} style={{ width: "100%", height: "100%", objectFit: "cover" }} loading="lazy" />
          )}
        </div>
      </div>
    );
  }, [images, colCount, selectImage]);

  return (
    <div ref={containerRef} style={{ flex: 1, overflow: "hidden" }}>
      {images.length === 0 ? (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#9ca3af" }}>
          暂无图片，请先扫描目录
        </div>
      ) : (
        <FixedSizeGrid
          columnCount={colCount}
          columnWidth={ITEM_SIZE + GAP}
          rowCount={rowCount}
          rowHeight={ITEM_SIZE + GAP}
          width={containerWidth}
          height={600}
        >
          {Cell}
        </FixedSizeGrid>
      )}
      {fullscreenPath && <FullscreenViewer path={fullscreenPath} onClose={() => setFullscreenPath(null)} />}
    </div>
  );
}
```

- [ ] **Step 4: 写 DetailPanel.tsx**

```tsx
// src/components/DetailPanel.tsx
import { useEffect, useState } from "react";
import { useAppStore } from "../store/useAppStore";
import { ImageTag } from "../types";
import { api } from "../api/client";

export function DetailPanel() {
  const { selectedImageId, images, tags, loadImages, loadTags } = useAppStore();
  const [imageTags, setImageTags] = useState<ImageTag[]>([]);

  const selectedImage = images.find((i) => i.id === selectedImageId);

  useEffect(() => {
    if (selectedImageId) {
      api.images.getTags(selectedImageId).then(setImageTags);
    } else {
      setImageTags([]);
    }
  }, [selectedImageId]);

  if (!selectedImage) {
    return <div style={{ padding: 12, color: "#9ca3af", fontSize: 12 }}>点击图片查看详情</div>;
  }

  const aiSuggestions = imageTags.filter((t) => t.created_by === "ai" && t.confidence < 1.0);
  const confirmedTags = imageTags.filter((t) => t.confidence === 1.0 || t.created_by === "user");

  const confirmTag = async (tag: ImageTag) => {
    await api.images.removeTag(selectedImageId!, tag.id);
    await api.images.addTag(selectedImageId!, tag.id);
    const updated = await api.images.getTags(selectedImageId!);
    setImageTags(updated);
  };

  const removeTag = async (tag: ImageTag) => {
    await api.images.removeTag(selectedImageId!, tag.id);
    setImageTags((prev) => prev.filter((t) => t.id !== tag.id));
  };

  const addTagManually = async (tagId: number) => {
    await api.images.addTag(selectedImageId!, tagId);
    const updated = await api.images.getTags(selectedImageId!);
    setImageTags(updated);
  };

  const availableTags = tags.filter((t) => !imageTags.find((it) => it.id === t.id));

  return (
    <div style={{ padding: 10, fontSize: 12 }}>
      {/* 已有标签 */}
      <div style={{ color: "#6b7280", marginBottom: 4 }}>标签</div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginBottom: 8 }}>
        {confirmedTags.map((t) => (
          <span key={t.id} style={{ background: t.color + "22", color: t.color, padding: "2px 6px", borderRadius: 4, display: "flex", alignItems: "center", gap: 4 }}>
            {t.name}
            <span onClick={() => removeTag(t)} style={{ cursor: "pointer", color: "#9ca3af" }}>×</span>
          </span>
        ))}
      </div>

      {/* AI 建议 */}
      {aiSuggestions.length > 0 && (
        <>
          <div style={{ color: "#6b7280", marginBottom: 4 }}>AI 建议</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginBottom: 8 }}>
            {aiSuggestions.map((t) => (
              <span key={t.id} style={{ background: "#f3f4f6", color: "#374151", padding: "2px 6px", borderRadius: 4, display: "flex", alignItems: "center", gap: 4 }}>
                {t.name}
                <span onClick={() => confirmTag(t)} style={{ cursor: "pointer", color: "#6366f1" }}>✓</span>
                <span onClick={() => removeTag(t)} style={{ cursor: "pointer", color: "#9ca3af" }}>×</span>
              </span>
            ))}
          </div>
        </>
      )}

      {/* 添加标签 */}
      {availableTags.length > 0 && (
        <>
          <div style={{ color: "#6b7280", marginBottom: 4 }}>添加标签</div>
          <select onChange={(e) => e.target.value && addTagManually(Number(e.target.value))} value="" style={{ width: "100%", fontSize: 11, padding: "3px 4px" }}>
            <option value="">选择标签...</option>
            {availableTags.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        </>
      )}

      {/* EXIF */}
      <div style={{ marginTop: 8, color: "#9ca3af", fontSize: 11 }}>
        {selectedImage.width && selectedImage.height && <div>{selectedImage.width} × {selectedImage.height}</div>}
      </div>
    </div>
  );
}
```

- [ ] **Step 5: 写 ScanProgress.tsx**

```tsx
// src/components/ScanProgress.tsx
import { useState } from "react";
import { useAppStore } from "../store/useAppStore";
import { api } from "../api/client";
import { open } from "@tauri-apps/plugin-dialog";

export function ScanProgress() {
  const { scanStatus, pollScanStatus } = useAppStore();

  const startScan = async () => {
    const dir = await open({ directory: true });
    if (!dir) return;
    await api.scan.start(dir as string);
    pollScanStatus();
  };

  const percent = scanStatus.total > 0 ? Math.round((scanStatus.processed / scanStatus.total) * 100) : 0;

  return (
    <div style={{ padding: "6px 10px", borderBottom: "1px solid #e5e7eb", display: "flex", alignItems: "center", gap: 8 }}>
      <button onClick={startScan} style={{ fontSize: 12, padding: "4px 10px", background: "#6366f1", color: "#fff", border: "none", borderRadius: 4, cursor: "pointer" }}>
        扫描目录
      </button>

      {scanStatus.running && (
        <>
          <div style={{ flex: 1, background: "#e5e7eb", borderRadius: 4, height: 6, overflow: "hidden" }}>
            <div style={{ width: `${percent}%`, background: "#6366f1", height: "100%", transition: "width 0.3s" }} />
          </div>
          <span style={{ fontSize: 11, color: "#6b7280" }}>{scanStatus.processed}/{scanStatus.total}</span>
          <button onClick={() => api.scan.pause()} style={{ fontSize: 11, padding: "2px 8px", cursor: "pointer" }}>暂停</button>
        </>
      )}
    </div>
  );
}
```

- [ ] **Step 6: 写 FullscreenViewer.tsx**

```tsx
// src/components/FullscreenViewer.tsx
import { convertFileSrc } from "@tauri-apps/api/core";

export function FullscreenViewer({ path, onClose }: { path: string; onClose: () => void }) {
  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed", inset: 0, background: "rgba(0,0,0,0.9)",
        display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000,
      }}
    >
      <img
        src={convertFileSrc(path)}
        style={{ maxWidth: "95vw", maxHeight: "95vh", objectFit: "contain" }}
        onClick={(e) => e.stopPropagation()}
      />
    </div>
  );
}
```

- [ ] **Step 7: 运行开发服务器验证**

```bash
npm run tauri dev
```

预期：三栏布局正常渲染，「扫描目录」按钮可用

- [ ] **Step 8: Commit**

```bash
git add src/
git commit -m "feat: add three-panel UI with virtual grid, tag tree, detail panel"
```

---

## Task 9: 图片宽高写入 + 失效检测

**Files:**
- Modify: `backend/services/scanner.py`
- Modify: `backend/services/queue.py`

- [ ] **Step 1: 更新 scanner.py 写入宽高**

在 `scan_directory` 函数的 `INSERT` 语句中加入宽高：

```python
# backend/services/scanner.py（在 scan_directory 的循环中替换 INSERT）
from PIL import Image as PILImage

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
```

- [ ] **Step 2: 添加失效检测路由**

在 `backend/routers/images.py` 末尾添加：

```python
@router.post("/check-missing")
def check_missing():
    """检查所有图片路径是否仍然存在，标记失效图片"""
    import os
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
```

- [ ] **Step 3: Commit**

```bash
git add backend/services/scanner.py backend/routers/images.py
git commit -m "feat: store image dimensions and add missing-file detection"
```

---

## Task 10: 端到端验证

- [ ] **Step 1: 启动完整应用**

```bash
npm run tauri dev
```

- [ ] **Step 2: 扫描一个包含图片的目录**

点击「扫描目录」，选择一个有图片的文件夹，观察进度条推进

- [ ] **Step 3: 验证图片网格**

扫描完成后图片应显示在网格中

- [ ] **Step 4: 验证 AI 标签建议**

点击一张图片，右侧详情面板应显示 AI 建议的中文标签

- [ ] **Step 5: 验证手动标签**

在左栏「新建标签」输入中文标签名，回车创建；点击图片后在详情面板添加标签

- [ ] **Step 6: 验证过滤**

在左栏点击标签，图片网格应只显示含该标签的图片

- [ ] **Step 7: 最终 Commit**

```bash
git add .
git commit -m "feat: complete offline image manager v1.0"
```
