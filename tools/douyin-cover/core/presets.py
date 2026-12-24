"""用户预设：把「模板 + 字体 + 字号 + 配色 + 填充方式」存成一套，下次一键复用。"""
from __future__ import annotations

import json

from .paths import BASE_DIR, PRESET_FILE  # noqa: F401  (BASE_DIR 供外部引用)

FIELDS = ("template", "font", "title_scale", "subtitle_scale",
          "title_color", "subtitle_color", "fill_mode", "title_valign", "size")


def _load_raw() -> dict:
    if not PRESET_FILE.exists():
        return {}
    try:
        return json.loads(PRESET_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_raw(data: dict) -> None:
    PRESET_FILE.parent.mkdir(parents=True, exist_ok=True)
    PRESET_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def list_presets() -> dict:
    """{预设名: {template, font, ...}}"""
    return _load_raw()


def save_preset(name: str, values: dict) -> None:
    name = (name or "").strip()
    if not name:
        raise ValueError("预设名不能为空")
    data = _load_raw()
    data[name] = {k: values.get(k) for k in FIELDS if k in values}
    _save_raw(data)


def delete_preset(name: str) -> None:
    data = _load_raw()
    if name in data:
        del data[name]
        _save_raw(data)