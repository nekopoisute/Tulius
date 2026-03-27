# backend/label_map.py
LABEL_MAP: dict[str, str] = {
    "cat": "猫", "dog": "狗", "bird": "鸟", "fish": "鱼",
    "food": "食物", "fruit": "水果", "vegetable": "蔬菜",
    "landscape": "风景", "mountain": "山", "ocean": "海洋",
    "forest": "森林", "sky": "天空", "sunset": "日落",
    "city": "城市", "street": "街道", "building": "建筑",
    "architecture": "建筑", "interior": "室内", "room": "房间",
    "portrait": "人像", "person": "人物", "crowd": "人群",
    "baby": "婴儿", "child": "儿童",
    "night": "夜景", "dark": "暗光", "light": "光线",
    "flower": "花卉", "plant": "植物", "tree": "树木",
    "car": "汽车", "vehicle": "交通工具", "airplane": "飞机",
    "boat": "船只", "train": "火车",
    "art": "艺术", "painting": "绘画", "drawing": "插画",
    "screenshot": "截图", "document": "文档",
    "sport": "运动", "game": "游戏",
    "animal": "动物", "nature": "自然",
}

# 用于零样本分类的文本提示（英文，CLIP理解）
CLIP_PROMPTS = [f"a photo of {k}" for k in LABEL_MAP.keys()]
PROMPT_KEYS = list(LABEL_MAP.keys())
