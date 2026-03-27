// src/components/ScanProgress.tsx
import { useAppStore } from "../store/useAppStore";
import { api } from "../api/client";
import { open } from "@tauri-apps/plugin-dialog";

export function ScanProgress() {
  const { scanStatus, pollScanStatus } = useAppStore();

  const startScan = async () => {
    const dir = await open({ directory: true });
    if (!dir) return;
    await api.scan.start(dir as string);
    pollScanStatus();
  };

  const percent = scanStatus.total > 0 ? Math.round((scanStatus.processed / scanStatus.total) * 100) : 0;

  return (
    <div style={{ padding: "6px 10px", borderBottom: "1px solid #e5e7eb", display: "flex", alignItems: "center", gap: 8 }}>
      <button onClick={startScan} style={{ fontSize: 12, padding: "4px 10px", background: "#6366f1", color: "#fff", border: "none", borderRadius: 4, cursor: "pointer" }}>
        扫描目录
      </button>

      {scanStatus.running && (
        <>
          <div style={{ flex: 1, background: "#e5e7eb", borderRadius: 4, height: 6, overflow: "hidden" }}>
            <div style={{ width: `${percent}%`, background: "#6366f1", height: "100%", transition: "width 0.3s" }} />
          </div>
          <span style={{ fontSize: 11, color: "#6b7280" }}>{scanStatus.processed}/{scanStatus.total}</span>
          <button onClick={() => api.scan.pause()} style={{ fontSize: 11, padding: "2px 8px", cursor: "pointer" }}>暂停</button>
        </>
      )}
    </div>
  );
}
