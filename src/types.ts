// src/types.ts
export interface Tag {
  id: number;
  name: string;
  color: string;
  created_by: "user" | "ai";
}

export interface ImageTag {
  id: number;
  name: string;
  color: string;
  created_by: "user" | "ai";
  confidence: number;
}

export interface ImageItem {
  id: number;
  file_path: string;
  width: number | null;
  height: number | null;
  indexed_at: string | null;
  is_missing: boolean;
}

export interface ScanStatus {
  running: boolean;
  total: number;
  processed: number;
  current_file: string | null;
}
