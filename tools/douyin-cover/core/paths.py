"""统一的路径管理。

源码运行时以项目根目录为准；打包成 exe 后以 exe 所在目录为准，
这样 output / presets / fonts 都跟着 exe 走，不会写到临时解压目录里。
"""
from __future__ import annotations

import sys
from pathlib import Path

APP_NAME = "抖音封面生成器"


def app_dir() -> Path:
    """程序根目录（可写）。"""
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后：exe 所在目录
        return Path(sys.executable).resolve().parent
    # 源码运行：core/paths.py -> 项目根
    return Path(__file__).resolve().parent.parent


BASE_DIR = app_dir()
OUTPUT_DIR = BASE_DIR / "output"
PRESET_DIR = BASE_DIR / "presets"
FONT_DIR = BASE_DIR / "fonts"
PRESET_FILE = PRESET_DIR / "user_presets.json"
AI_CONFIG_FILE = PRESET_DIR / "ai_config.json"


def ensure_dirs() -> None:
    """首次运行时补齐必要目录。"""
    for d in (OUTPUT_DIR, PRESET_DIR, FONT_DIR):
        try:
            d.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass