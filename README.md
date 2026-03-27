# Tulius

离线桌面图片管理系统，支持 10 万+ 图片、离线 AI 自动分类、用户自定义中文标签。

**Tech Stack:** Tauri 2 + React 18 + Python FastAPI + SQLite + CLIP ONNX

## Recommended IDE Setup

- [VS Code](https://code.visualstudio.com/) + [Tauri](https://marketplace.visualstudio.com/items?itemName=tauri-apps.tauri-vscode) + [rust-analyzer](https://marketplace.visualstudio.com/items?itemName=rust-lang.rust-analyzer)

## Development

```bash
# Install frontend deps
npm install

# Install Python backend deps
pip install -r backend/requirements.txt

# Run in dev mode
npm run tauri dev
```

## Testing

```bash
python -m pytest tests/backend/ -v
```
