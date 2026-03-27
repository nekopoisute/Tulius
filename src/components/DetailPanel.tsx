// src/components/DetailPanel.tsx
import { useEffect, useState } from "react";
import { useAppStore } from "../store/useAppStore";
import { ImageTag } from "../types";
import { api } from "../api/client";

export function DetailPanel() {
  const { selectedImageId, images, tags } = useAppStore();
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

      {/* 尺寸信息 */}
      <div style={{ marginTop: 8, color: "#9ca3af", fontSize: 11 }}>
        {selectedImage.width && selectedImage.height && <div>{selectedImage.width} × {selectedImage.height}</div>}
      </div>
    </div>
  );
}
