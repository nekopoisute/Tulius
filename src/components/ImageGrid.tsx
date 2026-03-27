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
  const [containerHeight, setContainerHeight] = useState(600);
  const [fullscreenPath, setFullscreenPath] = useState<string | null>(null);

  useEffect(() => {
    const obs = new ResizeObserver(([e]) => {
      setContainerWidth(e.contentRect.width);
      setContainerHeight(e.contentRect.height);
    });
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
          height={containerHeight}
        >
          {Cell}
        </FixedSizeGrid>
      )}
      {fullscreenPath && <FullscreenViewer path={fullscreenPath} onClose={() => setFullscreenPath(null)} />}
    </div>
  );
}
