# tests/backend/test_scanner.py
import sqlite3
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
