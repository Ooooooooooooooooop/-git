"""中文文字排版：断行 + 字号自适应。

抖音封面最容易翻车的地方就是标题超框、行数爆炸、把词拆开，这里统一处理：
  - 逐字断行 + 避头尾规则（标点不出现在行首、括号不出现在行尾）
  - 均衡断行：同样行数下让每行宽度尽量接近，避免「最后一行只剩两三个字」
  - 字号从大到小试探，取能塞进「最大宽度 × 最大高度 × 最大行数」的最大值
  - 支持手动断行符 \\n 和全角 ｜
"""
from __future__ import annotations

from PIL import ImageFont

from .fonts import load_font

NO_LINE_START = set("，。、！？；：）】》」』’”%…~·,.;:!?)]}〉")
NO_LINE_END = set("（【《「『‘“([{#@〈")

# 这些字如果跑到行首，通常说明把词拆开了（「走|通」「完成|了」），
# 把上一行末字拉下来一起断，读起来才顺。
STICKY_HEAD = set("了的地得着过们吗呢吧啊通完成掉住人")

BREAK_CHARS = ("\n", "｜")

# 两行标题优先断在这些词之后，读起来的停顿才自然
SOFT_CUTS = ("，", "。", "、", "！", "？", "；", "：", "所以", "但是", "然后",
             "而且", "并且", "如果", "因为", "不过", "还有", "就是", "不是",
             "的", "了", "是", "和", "与", "就", "都", "也", "但", "却")

# 连词放到行首读起来也顺，断在它们「前面」同样是好断点
SOFT_HEAD_CUTS = ("所以", "但是", "然后", "而且", "并且", "因为", "如果",
                  "不过", "可是", "于是", "同时", "还有", "只有", "而是",
                  "或者", "以及", "结果", "其实")


def measure(text: str, font: ImageFont.FreeTypeFont) -> float:
    if not text:
        return 0.0
    return font.getlength(text)


def split_manual(text: str) -> list[str]:
    """先按手动断行符切开。"""
    parts = [text]
    for ch in BREAK_CHARS:
        nxt: list[str] = []
        for p in parts:
            nxt.extend(p.split(ch))
        parts = nxt
    return [p.strip() for p in parts if p.strip() != ""] or [""]


def _greedy_para(para: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    """单段落贪心断行，带避头尾。"""
    lines: list[str] = []
    cur = ""
    for ch in para:
        trial = cur + ch
        # 单字就超宽时强制放入，避免死循环
        if not cur or measure(trial, font) <= max_width:
            cur = trial
            continue

        if ch in NO_LINE_START and len(cur) > 1:
            lines.append(cur[:-1])
            cur = cur[-1] + ch
        elif cur[-1] in NO_LINE_END and len(cur) > 1:
            lines.append(cur[:-1])
            cur = cur[-1] + ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines or [""]


def _fix_sticky_head(lines: list[str]) -> list[str]:
    """把落在行首的黏着字拉回上一行，避免「走/通」「完成/了」这类拆词。"""
    out = list(lines)
    for i in range(1, len(out)):
        guard = 0
        while (out[i] and out[i][0] in STICKY_HEAD
               and len(out[i - 1]) > 2 and guard < 2):
            out[i] = out[i - 1][-1] + out[i]
            out[i - 1] = out[i - 1][:-1]
            guard += 1
    return [ln for ln in out if ln]


def _break_penalty(para: str, i: int) -> float:
    """在第 i 个字符处断行的代价。i 是断点：para[:i] 为行尾，para[i:] 为行首。"""
    if i <= 0 or i >= len(para):
        return 0.0
    head, tail = para[i], para[i - 1]
    if head in NO_LINE_START:      # 标点跑到行首，绝对不能这样断
        return 1e6
    if tail in NO_LINE_END:        # 括号留在行尾
        return 1e6
    if head in STICKY_HEAD:        # 强避：把词拆开
        return 3000.0
    for cut in SOFT_HEAD_CUTS:     # 连词开头，断在它前面也顺
        if para[i:].startswith(cut):
            return 0.0
    for cut in SOFT_CUTS:          # 虚词/标点之后断，最顺
        if para[:i].endswith(cut):
            return 0.0
    return 420.0                   # 普通位置，能用但不理想


def _dp_wrap(
    para: str,
    font: ImageFont.FreeTypeFont,
    max_width: float,
    n_lines: int | None = None,
) -> list[str]:
    """动态规划求最优断行。

    同时权衡两件事：每行宽度尽量均匀 + 断点尽量落在语义停顿处。
    比逐行贪心慢一点，但版面质量完全不是一个档次。
    """
    n = len(para)
    if n <= 1:
        return [para] if para else [""]

    # 逐字宽度前缀和，避免反复测量
    pref = [0.0]
    for ch in para:
        pref.append(pref[-1] + measure(ch, font))

    def width(a: int, b: int) -> float:
        return pref[b] - pref[a]

    if n_lines is None:
        n_lines = len(_greedy_para(para, font, max_width))
    k = max(1, n_lines)
    if k == 1:
        return [para]

    target = pref[n] / k
    INF = float("inf")

    dp = [[INF] * (n + 1) for _ in range(k + 1)]
    prev = [[-1] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0.0

    for j in range(1, k + 1):
        for i in range(1, n + 1):
            for m in range(j - 1, i):
                if dp[j - 1][m] == INF:
                    continue
                w = width(m, i)
                if w > max_width * 1.02:
                    continue
                cost = dp[j - 1][m] + (w - target) ** 2 / 500.0
                if i < n:
                    cost += _break_penalty(para, i)
                if cost < dp[j][i]:
                    dp[j][i] = cost
                    prev[j][i] = m

    if dp[k][n] == INF:
        return _greedy_para(para, font, max_width)

    bounds: list[tuple[int, int]] = []
    i = n
    for j in range(k, 0, -1):
        m = prev[j][i]
        bounds.append((m, i))
        i = m
    bounds.reverse()
    return [para[a:b] for a, b in bounds]


def _balanced_para(para: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    """均衡断行入口（内部走 DP）。"""
    return _dp_wrap(para, font, max_width)


def wrap(
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    balanced: bool = True,
) -> list[str]:
    """按宽度断行，返回行列表。"""
    out: list[str] = []
    for para in split_manual(text):
        out.extend(_balanced_para(para, font, max_width) if balanced
                   else _greedy_para(para, font, max_width))
    return out or [""]


def line_widths(lines: list[str], font: ImageFont.FreeTypeFont) -> list[float]:
    return [measure(ln, font) for ln in lines]


def fit_block(
    text: str,
    font_name: str,
    start_size: int,
    max_width: int,
    max_height: int,
    max_lines: int,
    line_spacing: float = 1.18,
    min_size: int = 40,
) -> tuple[ImageFont.FreeTypeFont, list[str], int]:
    """找能同时满足宽度、总高、行数限制的最大字号。

    返回 (字体, 行列表, 行高)。
    """
    size = int(start_size)
    while size >= min_size:
        font = load_font(font_name, size)
        # 先用贪心算行数（快），定下字号后再做均衡断行
        lines = wrap(text, font, max_width, balanced=False)
        line_h = round(size * line_spacing)
        if len(lines) <= max_lines and len(lines) * line_h <= max_height:
            lines = wrap(text, font, max_width, balanced=True)
            widest = max((measure(ln, font) for ln in lines), default=0.0)
            # 回移规则可能让某行略微变宽，留 8% 容差
            if len(lines) <= max_lines and widest <= max_width * 1.08:
                return font, lines, line_h
        size -= 2

    font = load_font(font_name, min_size)
    lines = wrap(text, font, max_width, balanced=True)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:-1] + "…" if len(lines[-1]) > 1 else lines[-1]
    return font, lines, round(min_size * line_spacing)


def block_height(lines: list[str], line_h: int) -> int:
    return len(lines) * line_h