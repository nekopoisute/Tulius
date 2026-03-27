# backend/services/classifier.py
import numpy as np
from backend.label_map import LABEL_MAP, CLIP_PROMPTS, PROMPT_KEYS
from backend.services.clip_inference import get_image_embedding

_text_features: np.ndarray | None = None

def _get_text_features() -> np.ndarray:
    """预计算所有类别文本向量（启动时调用一次）"""
    global _text_features
    if _text_features is None:
        import clip, torch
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
