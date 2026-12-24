"""画布尺寸预设。

程序最初只出抖音 9:16（1080×1920），后来要加 A4 和一批常用尺寸。
所有模板参数（字号、边距、描边、内边距）都是按 1080×1920 写死的，
换画布时必须换算，否则 2480 宽的 A4 上字小得像芝麻、1920 宽的横版上
上下边距又被撑爆。

换算用两种比例，不能混：
  - 字号/线宽/圆角：按「面积开方」缩放。这样横版 1920×1080、方图、A4
    上的字看起来和 1080×1920 一样大。
  - 边距：上下跟高度比、左右跟宽度比。边距必须各随各的边，
    否则横版会把上下边距按 1.78 倍放大，直接把画面吃光。
"""
from __future__ import annotations

from dataclasses import dataclass
from math import gcd

BASE_W, BASE_H = 1080, 1920
DEFAULT_KEY = "douyin"


@dataclass(frozen=True)
class Size:
    key: str
    name: str
    w: int
    h: int
    group: str = ""
    note: str = ""
    # 关键内容安全区（按高度比例）。抖音主页只显示中间 3:4，所以上下各让 12.5%
    safe_top: float = 0.0
    safe_bottom: float = 1.0
    # 输出时写进文件的 DPI。印刷尺寸必须写，否则插到 Word/PS 里会按 72dpi
    # 解释成 87cm 宽，白白浪费 300dpi 的像素
    dpi: int = 72

    @property
    def label(self) -> str:
        return f"{self.name} {self.w}×{self.h}"


SIZES: list[Size] = [
    # ---------------- 竖屏视频 ----------------
    Size("douyin", "抖音竖版 9:16", 1080, 1920, "竖屏视频",
         "抖音/快手/视频号竖版，主页只显示中间 3:4",
         safe_top=0.125, safe_bottom=0.875),

    # ---------------- 社交图文 ----------------
    Size("xhs", "小红书 3:4", 1080, 1440, "社交图文",
         "小红书笔记封面，信息流占满一屏"),
    Size("square", "方图 1:1", 1080, 1080, "社交图文",
         "头像、九宫格、商品主图"),
    Size("moments", "朋友圈 4:5", 1080, 1350, "社交图文",
         "朋友圈、微博配图"),

    # ---------------- 横版 ----------------
    Size("hd", "横版 16:9", 1920, 1080, "横版",
         "B 站/YouTube 封面、PPT 配图"),
    Size("gzh", "公众号首图 2.35:1", 900, 383, "横版",
         "公众号文章头图"),

    # ---------------- 印刷 / 文档 ----------------
    Size("a4", "A4 竖版 300dpi", 2480, 3508, "印刷 / 文档",
         "A4 打印、简历/方案封面（21×29.7cm）", dpi=300),
    Size("a4l", "A4 横版 300dpi", 3508, 2480, "印刷 / 文档",
         "横版 A4、证书、展板（29.7×21cm）", dpi=300),
    Size("a5", "A5 竖版 300dpi", 1748, 2480, "印刷 / 文档",
         "A5 小册子、单页传单（14.8×21cm）", dpi=300),
]

_BY_KEY = {s.key: s for s in SIZES}


@dataclass(frozen=True)
class Canvas:
    key: str
    name: str
    w: int
    h: int
    safe_top: int
    safe_bottom: int
    s: float      # 字号 / 线宽 / 圆角 / 间距
    sx: float     # 横向边距
    sy: float     # 纵向边距
    dpi: int = 72

    @property
    def has_safe_area(self) -> bool:
        return self.safe_top > 0 or self.safe_bottom < self.h

    @property
    def ratio(self) -> str:
        g = gcd(self.w, self.h) or 1
        rw, rh = self.w // g, self.h // g
        if rw <= 40 and rh <= 40:
            return f"{rw}:{rh}"
        return f"{self.w / self.h:.2f}:1"

    def px(self, v: float) -> int:
        return max(1, round(v * self.s))

    def px_x(self, v: float) -> int:
        return max(1, round(v * self.sx))

    def px_y(self, v: float) -> int:
        return max(1, round(v * self.sy))


def get(key: str | None) -> Size:
    return _BY_KEY.get(key or "") or _BY_KEY[DEFAULT_KEY]


def canvas_for(key: str | None) -> Canvas:
    sz = get(key)
    sx = sz.w / BASE_W
    sy = sz.h / BASE_H
    return Canvas(
        key=sz.key, name=sz.name, w=sz.w, h=sz.h,
        safe_top=round(sz.safe_top * sz.h),
        safe_bottom=round(sz.safe_bottom * sz.h),
        s=(sx * sy) ** 0.5, sx=sx, sy=sy, dpi=sz.dpi,
    )


def groups() -> list[tuple[str, list[Size]]]:
    """按分组返回，界面下拉用。"""
    out: list[tuple[str, list[Size]]] = []
    for sz in SIZES:
        if out and out[-1][0] == sz.group:
            out[-1][1].append(sz)
        else:
            out.append((sz.group, [sz]))
    return out