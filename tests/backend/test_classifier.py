# tests/backend/test_classifier.py
import numpy as np
from unittest.mock import patch
from backend.services.classifier import classify_image

def _mock_img_feat():
    v = np.zeros(512, dtype=np.float32)
    v[0] = 1.0
    return v

def _mock_text_feats():
    from backend.label_map import PROMPT_KEYS
    feats = np.full((len(PROMPT_KEYS), 512), 0.1 / 512, dtype=np.float32)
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
        assert any('\u4e00' <= c <= '\u9fff' for c in r["label"])

def test_classify_threshold_filters():
    with patch("backend.services.classifier.get_image_embedding", return_value=_mock_img_feat()), \
         patch("backend.services.classifier._get_text_features", return_value=_mock_text_feats()):
        results_high = classify_image("fake.jpg", threshold=0.95)
        results_low = classify_image("fake.jpg", threshold=0.01)
    assert len(results_high) < len(results_low)
