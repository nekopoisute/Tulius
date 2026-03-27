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
