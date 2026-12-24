"""字体发现与加载。

优先使用系统自带中文字体，同时扫描工具 fonts/ 目录，用户把任意
.ttf / .ttc / .otf 丢进去即可出现在字体下拉列表里。
"""
from __future__ import annotations

from pathlib import Path

from PIL import ImageFont

from .paths import FONT_DIR as USER_FONT_DIR

WIN_FONT_DIR = Path("C:/Windows/Fonts")

# (文件名, 显示名) —— 按优先级排列，排在前面的作为默认字体
BUILTIN = [
    ("msyhbd.ttc", "微软雅黑 粗"),
    ("msyh.ttc", "微软雅黑"),
    ("Dengb.ttf", "等线 粗"),
    ("Deng.ttf", "等线"),
    ("simhei.ttf", "黑体"),
    ("msyhbd.ttc", "微软雅黑 粗"),
]

DEFAULT_FONT_NAME = "微软雅黑 粗"

_FONTS: dict[str, tuple[str, int]] = {}
_LOADED: dict[tuple[str, int, int], ImageFont.FreeTypeFont] = {}


def _scan() -> dict[str, tuple[str, int]]:
    fonts: dict[str, tuple[str, int]] = {}
    for fname, label in BUILTIN:
        p = WIN_FONT_DIR / fname
        if p.exists() and label not in fonts:
            fonts[label] = (str(p), 0)

    # 用户字体目录
    if USER_FONT_DIR.exists():
        for p in sorted(USER_FONT_DIR.iterdir()):
            if p.suffix.lower() in (".ttf", ".otf", ".ttc"):
                label = p.stem
                if label in fonts:
                    label = f"{label}(自定义)"
                fonts[label] = (str(p), 0)

    if not fonts:
        # 极端兜底：Pillow 内置位图字体无法排中文，这里直接报清楚
        raise RuntimeError("未找到任何可用字体，请把 .ttf 字体文件放入 fonts 目录")
    return fonts


def list_fonts() -> dict[str, tuple[str, int]]:
    """{显示名: (字体文件路径, 在 ttc 内的序号)}"""
    global _FONTS
    if not _FONTS:
        _FONTS = _scan()
    return _FONTS


def font_path(name: str) -> tuple[str, int]:
    fonts = list_fonts()
    if name in fonts:
        return fonts[name]
    return fonts[DEFAULT_FONT_NAME]


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """带缓存的字体加载。"""
    path, index = font_path(name)
    size = max(8, int(size))
    key = (path, index, size)
    cached = _LOADED.get(key)
    if cached is None:
        try:
            cached = ImageFont.truetype(path, size, index=index)
        except OSError:
            cached = ImageFont.truetype(path, size)
        _LOADED[key] = cached
    return cached


def refresh() -> None:
    """用户新放了字体后调用，重新扫描。"""
    global _FONTS
    _FONTS = {}
    _LOADED.clear()