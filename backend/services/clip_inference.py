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
