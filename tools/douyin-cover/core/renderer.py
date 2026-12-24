"""封面渲染引擎（Pillow）。

支持多种画布尺寸（抖音 9:16、小红书 3:4、方图、横版、A4 印刷等），
由 spec.size 决定，具体换算见 core/sizes.py。
调用入口：render(spec) -> PIL.Image
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, replace
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from . import sizes as size_mod
from . import templates as tpl_mod
from .fonts import DEFAULT_FONT_NAME
from .textfit import fit_block, measure

# 当前画布。模板参数都按 1080×1920 写，render() 会按 spec.size 重设这几个全局量，
# 函数内部直接读即可。程序是单线程的（批量生成也是同步循环），不会有串台问题。
_DEFAULT_CV = size_mod.canvas_for(size_mod.DEFAULT_KEY)
W, H = _DEFAULT_CV.w, _DEFAULT_CV.h
SAFE_TOP, SAFE_BOTTOM = _DEFAULT_CV.safe_top, _DEFAULT_CV.safe_bottom
_S, _SX, _SY = 1.0, 1.0, 1.0
_CV_KEY = _DEFAULT_CV.key


def _use_canvas(cv: size_mod.Canvas) -> None:
    global W, H, SAFE_TOP, SAFE_BOTTOM, _S, _SX, _SY, _CV_KEY
    W, H = cv.w, cv.h
    SAFE_TOP, SAFE_BOTTOM = cv.safe_top, cv.safe_bottom
    _S, _SX, _SY = cv.s, cv.sx, cv.sy
    _CV_KEY = cv.key


def _p(v: float) -> int:
    """按字号比例缩放一个像素值。"""
    return max(1, round(v * _S))


@dataclass
class CoverSpec:
    title: str = ""
    subtitle: str = ""
    corner: str = ""
    image_path: str | None = None
    fill_mode: str = "cover"          # cover / blur
    template: str = "black_gold"
    font: str = DEFAULT_FONT_NAME
    title_scale: float = 1.0          # 字号微调
    subtitle_scale: float = 1.0
    title_color: str | None = None    # 手动覆盖模板配色
    subtitle_color: str | None = None
    title_valign: str | None = None   # 手动指定文字位置：top / center / bottom
    size: str = size_mod.DEFAULT_KEY  # 画布尺寸，见 core/sizes.py


# ---------------------------------------------------------------- 背景

def _vertical_gradient(size: tuple[int, int], top: tuple, bottom: tuple) -> Image.Image:
    w, h = size
    strip = Image.new("RGB", (1, h))
    px = strip.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return strip.resize((w, h), Image.Resampling.BILINEAR)


def _cover_fit(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    w, h = size
    scale = max(w / img.width, h / img.height)
    nw, nh = max(w, round(img.width * scale)), max(h, round(img.height * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return resized.crop((left, top, left + w, top + h))


def _contain_fit(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    w, h = size
    scale = min(w / img.width, h / img.height)
    nw, nh = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def _feather_paste(bg: Image.Image, fg: Image.Image, pos: tuple[int, int],
                   feather: int = 130) -> None:
    """把前景图贴到背景上，上下边缘做羽化过渡。

    横图塞进 9:16 时如果直接硬贴，会留下两条明显的横向色带，
    这里用渐变 alpha 让边缘自然融进模糊背景。
    """
    mask = Image.new("L", fg.size, 255)
    d = ImageDraw.Draw(mask)
    f = max(1, min(feather, fg.height // 3))
    for i in range(f):
        a = int(255 * (i / f))
        d.line([(0, i), (fg.width, i)], fill=a)
        d.line([(0, fg.height - 1 - i), (fg.width, fg.height - 1 - i)], fill=a)
    bg.paste(fg, pos, mask)


def _load_photo(path: str) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)          # 手机竖拍图转正
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (0, 0, 0))
        bg.paste(img, mask=img.split()[-1])
        return bg
    return img.convert("RGB")


def build_background(spec: CoverSpec, tpl: tpl_mod.Template) -> Image.Image:
    if spec.image_path and Path(spec.image_path).exists():
        try:
            photo = _load_photo(spec.image_path)
        except Exception:
            photo = None
        if photo is not None:
            mode = spec.fill_mode or tpl.photo_default
            ratio_src = photo.width / photo.height
            ratio_dst = W / H
            # 宽高比已经很接近 9:16，直接裁切，不做模糊填充
            if mode == "cover" or abs(ratio_src - ratio_dst) < 0.08:
                return _cover_fit(photo, (W, H))

            # blur：背景放大模糊压暗 + 前景羽化贴入
            bg = _cover_fit(photo, (W, H))
            bg = bg.filter(ImageFilter.GaussianBlur(radius=W // 10))
            bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
            fg = _contain_fit(photo, (W, H))
            _feather_paste(bg, fg, ((W - fg.width) // 2, (H - fg.height) // 2),
                           feather=max(1, round(130 * _SY)))
            return bg

    return _vertical_gradient((W, H), tpl.bg_top, tpl.bg_bottom)


def apply_overlay(img: Image.Image, tpl: tpl_mod.Template) -> Image.Image:
    if tpl.overlay == "none" or tpl.overlay_strength <= 0:
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    color = tpl.overlay_color
    s = max(0.0, min(1.0, tpl.overlay_strength))

    if tpl.overlay == "full":
        d.rectangle([0, 0, W, H], fill=color + (int(255 * s),))
    elif tpl.overlay == "bottom":
        start = int(H * 0.40)
        for y in range(start, H):
            t = (y - start) / max(1, H - start)
            d.line([(0, y), (W, y)], fill=color + (int(255 * s * (t ** 1.6)),))
    elif tpl.overlay == "top":
        end = int(H * 0.40)
        for y in range(0, end):
            t = 1 - (y / max(1, end))
            d.line([(0, y), (W, y)], fill=color + (int(255 * s * (t ** 1.6)),))
    elif tpl.overlay == "band":
        y0, y1 = int(H * 0.34), int(H * 0.66)
        d.rectangle([0, y0, W, y1], fill=color + (int(255 * s),))

    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def apply_panel(img: Image.Image, tpl: tpl_mod.Template) -> Image.Image:
    if tpl.panel == "none":
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ph = int(H * tpl.panel_ratio)
    edge = _p(6)
    if tpl.panel == "top":
        d.rectangle([0, 0, W, ph], fill=tpl.panel_color + (255,))
        d.rectangle([0, ph - edge, W, ph], fill=_hex_rgba(tpl.accent_color, 255))
    elif tpl.panel == "bottom":
        d.rectangle([0, H - ph, W, H], fill=tpl.panel_color + (255,))
        d.rectangle([0, H - ph, W, H - ph + edge], fill=_hex_rgba(tpl.accent_color, 255))
    elif tpl.panel == "center":
        y0, y1 = (H - ph) // 2, (H + ph) // 2
        d.rectangle([0, y0, W, y1], fill=tpl.panel_color + (255,))
        d.rectangle([0, y0, W, y0 + edge], fill=_hex_rgba(tpl.accent_color, 255))
        d.rectangle([0, y1 - edge, W, y1], fill=_hex_rgba(tpl.accent_color, 255))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- 工具

def _hex_rgba(color, alpha: int = 255) -> tuple:
    s = color.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), alpha)


def _text_color(value: str | None, fallback: str) -> str:
    return value if value else fallback


# ---------------------------------------------------------------- 文字

def _scaled_tpl(tpl: tpl_mod.Template) -> tpl_mod.Template:
    """把按 1080×1920 设计的模板参数换算到当前画布。

    字号按面积缩放、边距各随各的边，原因见 core/sizes.py 顶部说明。
    """
    if abs(_S - 1.0) < 1e-6 and abs(_SX - 1.0) < 1e-6 and abs(_SY - 1.0) < 1e-6:
        return tpl
    return replace(
        tpl,
        title_size=max(8, round(tpl.title_size * _S)),
        subtitle_size=max(6, round(tpl.subtitle_size * _S)),
        corner_size=max(6, round(tpl.corner_size * _S)),
        title_stroke=max(0, round(tpl.title_stroke * _S)),
        subtitle_stroke=max(0, round(tpl.subtitle_stroke * _S)),
        title_band_pad=max(2, round(tpl.title_band_pad * _S)),
        margin_x=max(4, round(tpl.margin_x * _SX)),
        margin_top=max(4, round(tpl.margin_top * _SY)),
        margin_bottom=max(4, round(tpl.margin_bottom * _SY)),
        gap=max(2, round(tpl.gap * _S)),
    )


def draw_texts(base: Image.Image, spec: CoverSpec, tpl: tpl_mod.Template) -> Image.Image:
    title = (spec.title or "").strip()
    subtitle = (spec.subtitle or "").strip()
    if not title and not subtitle:
        return draw_corner(base, spec, _scaled_tpl(tpl))

    tpl = _scaled_tpl(tpl)
    mx = tpl.margin_x
    # 留 4% 余量：字号刚好撑满会显得贴边，视觉上不呼吸
    max_w = int((W - mx * 2) * 0.96)
    avail_h = H - tpl.margin_top - tpl.margin_bottom

    title_font = lines = None
    line_h = 0
    if title:
        title_budget = int(avail_h * 0.74) if subtitle else avail_h
        title_font, lines, line_h = fit_block(
            title, spec.font,
            max(8, int(tpl.title_size * spec.title_scale)),
            max_w, title_budget, tpl.title_max_lines,
            tpl.title_line_spacing, min_size=_p(44),
        )

    sub_font = sub_lines = None
    sub_h = 0
    if subtitle:
        sub_font, sub_lines, sub_h = fit_block(
            subtitle, spec.font,
            max(6, int(tpl.subtitle_size * spec.subtitle_scale)),
            max_w, int(avail_h * 0.22), tpl.subtitle_max_lines,
            1.34, min_size=_p(28),
        )

    title_block = len(lines) * line_h if lines else 0
    sub_block = len(sub_lines) * sub_h if sub_lines else 0
    accent_h = _p(46) if (tpl.accent_bar and title and subtitle) else 0
    total = title_block + (tpl.gap + sub_block if sub_lines else 0) + accent_h

    # 文字位置：用户手选的上/中/下优先，没选就跟随模板默认
    valign = spec.title_valign or tpl.title_valign
    if tpl.panel != "none":
        # 有面板的模板（白顶等）：文字永远在面板里居中，位置由面板走
        valign = "panel"
    # 白顶这类面板模板本来就该把字放在上半部，用户选「上」时沿用面板居中
    if tpl.title_valign == "panel" and valign == "top":
        valign = "panel"

    if valign == "bottom":
        top = H - tpl.margin_bottom - total
    elif valign == "center":
        top = (H - total) // 2
    elif valign == "panel":
        # 面板模板：文字在面板可视区内垂直居中
        ph = int(H * tpl.panel_ratio) if tpl.panel != "none" else H
        if tpl.panel == "bottom":
            top = H - ph + max(0, (ph - total) // 2)
        elif tpl.panel == "center":
            top = (H - total) // 2
        else:
            top = SAFE_TOP + max(0, (ph - SAFE_TOP - total) // 2)
    else:
        top = tpl.margin_top
    top = max(SAFE_TOP, min(top, H - total - _p(20)))

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    t_color = _text_color(spec.title_color, tpl.title_color)
    s_color = _text_color(spec.subtitle_color, tpl.subtitle_color)

    # ---- 主标题 ----
    y = top
    if lines:
        max_line_w = max(measure(l, title_font) for l in lines)
        for i, ln in enumerate(lines):
            cy = y + i * line_h + line_h // 2
            lw = measure(ln, title_font)
            if tpl.title_align == "center":
                cx = W / 2
                anchor = "mm"
            else:
                cx = mx + lw / 2
                anchor = "mm"

            # 逐行色带（大字报）：每行独立宽度更有参差感，但短行不低于最长行的 58%
            if tpl.title_band and max_line_w > 0:
                pad = tpl.title_band_pad
                bh = int(line_h * 0.84)
                bw = max(lw, max_line_w * 0.75)
                d.rounded_rectangle(
                    [cx - bw / 2 - pad, cy - bh / 2,
                     cx + bw / 2 + pad, cy + bh / 2],
                    radius=_p(10), fill=tpl.title_band_color,
                )

            # 投影
            if tpl.title_shadow and tpl.title_stroke == 0:
                d.text((cx + _p(4), cy + _p(10)), ln, font=title_font,
                       fill=(0, 0, 0, 110), anchor=anchor)
                d.text((cx + _p(2), cy + _p(5)), ln, font=title_font,
                       fill=(0, 0, 0, 70), anchor=anchor)

            # 描边 + 填充
            sw = tpl.title_stroke
            d.text((cx, cy), ln, font=title_font, fill=t_color,
                   stroke_width=sw,
                   stroke_fill=tpl.title_stroke_color if sw else None,
                   anchor=anchor)
        y += title_block

    # ---- 装饰短线 ----
    if accent_h and lines:
        y += tpl.gap // 2
        bar_w = _p(132)
        d.rounded_rectangle(
            [W / 2 - bar_w / 2, y, W / 2 + bar_w / 2, y + _p(9)],
            radius=_p(5), fill=_hex_rgba(tpl.accent_color, 255),
        )
        y += accent_h - tpl.gap // 2

    # ---- 副标题 ----
    if sub_lines:
        y += tpl.gap
        for i, ln in enumerate(sub_lines):
            cy = y + i * sub_h + sub_h // 2
            lw = measure(ln, sub_font)
            cx = W / 2 if tpl.title_align == "center" else mx + lw / 2

            if tpl.subtitle_band:
                pad_x, pad_y = _p(26), _p(12)
                d.rounded_rectangle(
                    [cx - lw / 2 - pad_x, cy - sub_h / 2 - pad_y + _p(4),
                     cx + lw / 2 + pad_x, cy + sub_h / 2 + pad_y - _p(4)],
                    radius=_p(12), fill=tpl.subtitle_band_color,
                )
                d.text((cx, cy), ln, font=sub_font, fill="#1A1A1A", anchor="mm")
            else:
                sw = tpl.subtitle_stroke
                d.text((cx, cy), ln, font=sub_font, fill=s_color,
                       stroke_width=sw,
                       stroke_fill=tpl.subtitle_stroke_color if sw else None,
                       anchor="mm")

    out = Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")
    return draw_corner(out, spec, tpl)


def draw_corner(base: Image.Image, spec: CoverSpec, tpl: tpl_mod.Template) -> Image.Image:
    text = (spec.corner or "").strip()
    if not text:
        return base
    from .fonts import load_font

    f = load_font(spec.font, tpl.corner_size)
    tw = measure(text, f)
    pad_x, pad_y = _p(26), _p(14)
    bw, bh = tw + pad_x * 2, tpl.corner_size + pad_y * 2
    if tpl.corner_pos == "top-right":
        x1 = W - _p(52)
        x0 = x1 - bw
    else:
        x0 = _p(52)
        x1 = x0 + bw
    y0, y1 = _p(62), _p(62) + bh

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x0, y0, x1, y1], radius=_p(12),
                        fill=_hex_rgba(tpl.corner_bg, 255))
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), text, font=f,
           fill=tpl.corner_fg, anchor="mm")
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- 入口

# 背景层缓存：打字时只有文字在变，背景（尤其大图缩放）没必要每帧重算
_BG_CACHE: dict = {}


def _bg_key(spec: CoverSpec, tpl: tpl_mod.Template) -> tuple:
    img = spec.image_path or ""
    try:
        mtime = os.path.getmtime(img) if img else 0
    except OSError:
        mtime = 0
    return (img, mtime, spec.fill_mode, tpl.key, tpl.overlay, tpl.panel)


def _resolve_template(spec: CoverSpec) -> tpl_mod.Template:
    """文字位置一变，遮罩和面板也得跟着走，否则字会浮在亮背景上看不清。"""
    tpl = tpl_mod.get(spec.template)
    valign = spec.title_valign or tpl.title_valign
    if valign == "panel":
        valign = "top"

    if tpl.overlay in ("bottom", "top") and valign in ("top", "bottom") \
            and tpl.overlay != valign:
        tpl = replace(tpl, overlay=valign)
    if tpl.panel in ("top", "bottom") and valign in ("top", "center", "bottom") \
            and tpl.panel != valign:
        tpl = replace(tpl, panel=valign)
    return tpl


def render(spec: CoverSpec) -> Image.Image:
    cv = size_mod.canvas_for(spec.size)
    _use_canvas(cv)
    tpl = _resolve_template(spec)
    key = (cv.key, cv.w, cv.h) + _bg_key(spec, tpl)
    cached = _BG_CACHE.get(key)
    if cached is not None:
        img = cached.copy()
    else:
        img = build_background(spec, tpl)
        img = apply_overlay(img, tpl)
        img = apply_panel(img, tpl)
        _BG_CACHE.clear()          # 只保留最近一张，避免内存涨
        _BG_CACHE[key] = img
        img = img.copy()
    return draw_texts(img, spec, tpl)


_BAD_CHARS = re.compile(r'[\\/:*?"<>|\r\n\t]')


def safe_filename(text: str, fallback: str = "cover") -> str:
    name = _BAD_CHARS.sub("", (text or "").strip())
    name = re.sub(r"\s+", "_", name).strip("._")
    return (name[:40] or fallback)


def save(img: Image.Image, path: str | Path, quality: int = 95,
         dpi: int | None = None) -> Path:
    """保存。dpi 会写进文件元信息，印刷尺寸必须传，否则插到 Word/PS 里
    会被按 72dpi 解释，一张 A4 变成 87cm 宽。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    extra = {"dpi": (dpi, dpi)} if dpi else {}
    if p.suffix.lower() in (".jpg", ".jpeg"):
        img.convert("RGB").save(p, "JPEG", quality=quality, subsampling=0, **extra)
    else:
        img.save(p, "PNG", **extra)
    return p