// src/api/client.ts
import { Tag, ImageItem, ImageTag, ScanStatus } from "../types";

async function getBaseUrl(): Promise<string> {
  // 读取 Python 后端写入的端口文件
  const { readTextFile, BaseDirectory } = await import("@tauri-apps/plugin-fs");
  const port = await readTextFile(".sie/port", { baseDir: BaseDirectory.Home }).catch(() => "8000");
  return `http://127.0.0.1:${port.trim()}`;
}

let _baseUrl: string | null = null;
async function baseUrl() {
  if (!_baseUrl) _baseUrl = await getBaseUrl();
  return _baseUrl;
}

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${await baseUrl()}${path}`);
  return r.json();
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${await baseUrl()}${path}`, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  return r.json();
}

async function del(path: string) {
  await fetch(`${await baseUrl()}${path}`, { method: "DELETE" });
}

export const api = {
  tags: {
    list: () => get<Tag[]>("/tags/"),
    create: (name: string, color: string) => post<Tag>("/tags/", { name, color }),
    delete: (id: number) => del(`/tags/${id}`),
  },
  images: {
    list: (tagIds: number[] = [], logic: "OR" | "AND" = "OR", offset = 0, limit = 200) => {
      const params = new URLSearchParams();
      tagIds.forEach((id) => params.append("tag_ids", String(id)));
      params.set("logic", logic);
      params.set("offset", String(offset));
      params.set("limit", String(limit));
      return get<ImageItem[]>(`/images/?${params}`);
    },
    getTags: (imageId: number) => get<ImageTag[]>(`/images/${imageId}/tags`),
    addTag: (imageId: number, tagId: number) => post(`/images/${imageId}/tags/${tagId}`),
    removeTag: (imageId: number, tagId: number) => del(`/images/${imageId}/tags/${tagId}`),
  },
  scan: {
    start: (directory: string) => post("/scan/start", { directory }),
    status: () => get<ScanStatus>("/scan/status"),
    pause: () => post("/scan/pause"),
    resume: () => post("/scan/resume"),
  },
};
