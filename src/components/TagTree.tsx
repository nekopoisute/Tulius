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
