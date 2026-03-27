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
