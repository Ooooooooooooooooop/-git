"""AI 生图接口（预留）。

当前版本不接任何平台，按钮在界面里置灰。
后续要启用，只需要：
  1. 在 presets/ai_config.json 里填 api_base / api_key / model
  2. 在下方 generate() 里补上真实的 HTTP 调用
接口按 OpenAI Images 兼容格式预留，换成火山方舟、即梦、通义等都能适配。
"""
from __future__ import annotations

import json

from .paths import AI_CONFIG_FILE as CONFIG_FILE

DEFAULT_CONFIG = {
    "enabled": False,
    "api_base": "",
    "api_key": "",
    "model": "",
    "note": "填写后重启程序即可启用 AI 生图按钮",
}


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(
            json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return dict(DEFAULT_CONFIG)
    try:
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return {**DEFAULT_CONFIG, **cfg}
    except Exception:
        return dict(DEFAULT_CONFIG)


def is_ready() -> bool:
    cfg = load_config()
    return bool(cfg.get("enabled") and cfg.get("api_base") and cfg.get("api_key"))


def generate(prompt: str, size: tuple[int, int] = (1080, 1920)) -> str:
    """生成背景图并返回本地路径。当前为占位实现。"""
    if not is_ready():
        raise RuntimeError("AI 生图未配置：请先在 presets/ai_config.json 填写 api_base 与 api_key")
    raise NotImplementedError("AI 生图接口已预留，待接入具体平台后启用")