"""封面模板定义。

每套模板 = 一组渲染参数。想加新版式，往 TEMPLATES 里加一条即可，
界面会自动出现，不需要改 UI 代码。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Template:
    key: str
    name: str
    desc: str = ""

    # ---------- 背景 ----------
    # none / bottom / top / full / band
    overlay: str = "bottom"
    overlay_color: tuple = (0, 0, 0)
    overlay_strength: float = 0.85
    # 纯色/渐变底（无主图时使用）
    bg_top: tuple = (24, 26, 32)
    bg_bottom: tuple = (8, 9, 12)
    # none / top / bottom —— 实心面板
    panel: str = "none"
    panel_color: tuple = (255, 255, 255)
    panel_ratio: float = 0.38

    # ---------- 主标题 ----------
    title_size: int = 110
    title_color: str = "#FFFFFF"
    title_stroke: int = 0
    title_stroke_color: str = "#000000"
    title_shadow: bool = True
    title_align: str = "center"       # left / center
    title_valign: str = "bottom"      # top / center / bottom / panel
    title_max_lines: int = 3
    title_line_spacing: float = 1.18
    title_band: bool = False          # 每行背后加半透明色带
    title_band_color: tuple = (0, 0, 0, 170)
    title_band_pad: int = 26

    # ---------- 副标题 ----------
    subtitle_size: int = 46
    subtitle_color: str = "#EDEDED"
    subtitle_stroke: int = 0
    subtitle_stroke_color: str = "#000000"
    subtitle_band: bool = False
    subtitle_band_color: tuple = (255, 255, 255, 235)
    subtitle_max_lines: int = 2

    # ---------- 角标 ----------
    corner_size: int = 36
    corner_bg: str = "#F2352B"
    corner_fg: str = "#FFFFFF"
    corner_pos: str = "top-left"      # top-left / top-right

    # ---------- 装饰 ----------
    accent_color: str = "#FFD24A"
    accent_bar: bool = False          # 标题下方短横线

    # ---------- 版面 ----------
    margin_x: int = 78
    margin_top: int = 260
    margin_bottom: int = 300
    gap: int = 34
    photo_default: str = "cover"      # cover / blur


TEMPLATES: dict[str, Template] = {}


def _reg(t: Template) -> Template:
    TEMPLATES[t.key] = t
    return t


# 1. 黑金大字：底层压暗 + 金色主标题，最稳的转化向版式
_reg(Template(
    key="black_gold",
    name="黑金大字",
    desc="底部压暗，金色主标题 + 白色副标题",
    overlay="bottom",
    overlay_strength=0.9,
    title_size=116,
    title_color="#FFD24A",
    title_stroke=6,
    title_stroke_color="#12100A",
    title_valign="bottom",
    title_max_lines=3,
    subtitle_size=44,
    subtitle_color="#FFFFFF",
    subtitle_stroke=4,
    subtitle_stroke_color="#12100A",
    accent_color="#FFD24A",
    accent_bar=True,
))

# 2. 白顶黑字：信息流里最跳，适合干货/教程类
_reg(Template(
    key="white_top",
    name="白顶黑字",
    desc="顶部白色面板，黑色大字，干净利落",
    overlay="none",
    panel="top",
    panel_color=(255, 255, 255),
    panel_ratio=0.44,
    title_size=104,
    title_color="#111111",
    title_stroke=0,
    title_shadow=False,
    title_valign="panel",
    title_max_lines=3,
    margin_top=270,
    subtitle_size=44,
    subtitle_color="#666666",
    subtitle_band=False,
    accent_color="#F2352B",
    accent_bar=True,
    corner_pos="top-right",
))

# 3. 描边冲击：满屏图不遮，全靠粗描边保证可读
_reg(Template(
    key="outline",
    name="描边冲击",
    desc="满屏画面，白字黑粗描边，冲击力强",
    overlay="none",
    title_size=124,
    title_color="#FFFFFF",
    title_stroke=12,
    title_stroke_color="#000000",
    title_shadow=False,
    title_valign="bottom",
    title_max_lines=3,
    title_line_spacing=1.12,
    subtitle_size=46,
    subtitle_color="#FFFFFF",
    subtitle_stroke=7,
    subtitle_stroke_color="#000000",
    accent_color="#FFE14D",
    margin_bottom=340,
))

# 4. 色块大字报：每行压黑条，信息密度高，适合观点/吐槽
_reg(Template(
    key="block_poster",
    name="色块大字报",
    desc="逐行黑色色带 + 白字，信息密度最高",
    overlay="full",
    overlay_strength=0.35,
    title_size=112,
    title_color="#FFFFFF",
    title_stroke=0,
    title_shadow=False,
    title_valign="center",
    title_max_lines=4,
    title_line_spacing=1.34,
    title_band=True,
    title_band_color=(10, 10, 12, 190),
    title_band_pad=30,
    subtitle_size=46,
    subtitle_color="#FFD24A",
    subtitle_stroke=0,
    accent_color="#FFD24A",
))

# 5. 极简纯色：没有主图时的兜底，也适合语录/金句
_reg(Template(
    key="minimal",
    name="极简纯色",
    desc="无图纯色渐变，适合金句和口播",
    overlay="none",
    bg_top=(30, 34, 44),
    bg_bottom=(10, 11, 15),
    title_size=108,
    title_color="#FFFFFF",
    title_stroke=0,
    title_shadow=False,
    title_valign="center",
    title_max_lines=4,
    title_line_spacing=1.32,
    subtitle_size=44,
    subtitle_color="#8FA3BF",
    accent_color="#4D9FFF",
    accent_bar=True,
))


def get(key: str) -> Template:
    return TEMPLATES.get(key) or TEMPLATES["black_gold"]


def to_dict(t: Template) -> dict:
    return asdict(t)