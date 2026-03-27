// src/store/useAppStore.ts
import { create } from "zustand";
import { Tag, ImageItem, ScanStatus } from "../types";
import { api } from "../api/client";

interface AppState {
  tags: Tag[];
  images: ImageItem[];
  selectedImageId: number | null;
  selectedTagIds: number[];
  filterLogic: "OR" | "AND";
  scanStatus: ScanStatus;

  loadTags: () => Promise<void>;
  loadImages: () => Promise<void>;
  selectImage: (id: number | null) => void;
  toggleTagFilter: (tagId: number) => void;
  setFilterLogic: (logic: "OR" | "AND") => void;
  pollScanStatus: () => void;
}

export const useAppStore = create<AppState>((set, get) => ({
  tags: [],
  images: [],
  selectedImageId: null,
  selectedTagIds: [],
  filterLogic: "OR",
  scanStatus: { running: false, total: 0, processed: 0, current_file: null },

  loadTags: async () => {
    const tags = await api.tags.list();
    set({ tags });
  },

  loadImages: async () => {
    const { selectedTagIds, filterLogic } = get();
    const images = await api.images.list(selectedTagIds, filterLogic);
    set({ images });
  },

  selectImage: (id) => set({ selectedImageId: id }),

  toggleTagFilter: (tagId) => {
    const { selectedTagIds } = get();
    const next = selectedTagIds.includes(tagId)
      ? selectedTagIds.filter((id) => id !== tagId)
      : [...selectedTagIds, tagId];
    set({ selectedTagIds: next });
    get().loadImages();
  },

  setFilterLogic: (logic) => {
    set({ filterLogic: logic });
    get().loadImages();
  },

  pollScanStatus: () => {
    const poll = async () => {
      const status = await api.scan.status();
      set({ scanStatus: status });
      if (status.running) {
        setTimeout(poll, 1000);
      } else {
        get().loadImages();
        get().loadTags();
      }
    };
    poll();
  },
}));
