# backend/main.py
import os, socket
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import init_db
from backend.routers import images, tags, scan

app = FastAPI(title="SuperImageEngine Backend")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(images.router)
app.include_router(tags.router)
app.include_router(scan.router)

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
    uvicorn.run("backend.main:app", host="127.0.0.1", port=port)
