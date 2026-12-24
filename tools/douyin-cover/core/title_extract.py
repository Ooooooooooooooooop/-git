"""从长文案里自动提取封面短标题。

本地规则引擎，不联网、毫秒级返回。逻辑：
  1. 清掉 emoji / 话题 / @ / 网址
  2. 按标点切句
  3. 去掉开头的口语填充词
  4. 压到 8–14 字，优先在自然断点收尾
"""
from __future__ import annotations

import re

_EMOJI = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\uFE0F\u200d\u2B00-\u2BFF]")
_URL = re.compile(r"(https?://\S+|www\.\S+)")
_TAG = re.compile(r"[#＃][^\s#＃]+")
_AT = re.compile(r"@[^\s@]+")
_SPACE = re.compile(r"[ \t\u3000]+")

# 开头的口水词，出现就砍掉
FILLERS = [
    "其实我觉得", "说真的", "说实话", "讲真", "老实说", "不夸张地说",
    "家人们", "兄弟们", "姐妹们", "朋友们", "宝子们", "各位",
    "我发现", "你有没有发现", "你知道", "大家知道",
    "今天给大家", "今天来", "今天分享", "今天聊聊", "今天说",
    "这个", "那个", "其实", "然后", "就是", "所以", "但是", "不过",
    "而且", "因为", "还有", "反正", "咱们", "我们", "你们", "他们",
    "今天", "最近", "刚才",
]

TAIL_CUT = "的了吗呢吧啊呀哦嘛哈"

SPLIT = re.compile(r"[，。！？；：、…—,.!?;:\n\r\t]+")


def clean(text: str) -> str:
    s = _URL.sub(" ", text or "")
    s = _TAG.sub(" ", s)
    s = _AT.sub(" ", s)
    s = _EMOJI.sub("", s)
    s = _SPACE.sub(" ", s)
    return s.strip(" ，,。.、:：;；!！?？-—_~")


def _strip_filler(sentence: str) -> str:
    out = sentence
    changed = True
    while changed:
        changed = False
        for f in sorted(FILLERS, key=len, reverse=True):
            if out.startswith(f) and len(out) - len(f) >= 4:
                out = out[len(f):].lstrip("，,、 ")
                changed = True
                break
    return out


def _trim_to(sentence: str, lo: int = 8, hi: int = 14) -> str:
    if len(sentence) <= hi:
        return sentence
    # 在 lo..hi 范围内找最靠后的「软断点」
    cut = sentence[:hi]
    for i in range(len(cut) - 1, lo - 1, -1):
        if cut[i] in "的了着过是在和与及就都也还很最":
            return cut[: i + 1]
    return cut.rstrip(TAIL_CUT)


def extract(text: str) -> dict:
    """返回 {'title': 主标题, 'subtitle': 副标题}"""
    raw = clean(text)
    if not raw:
        return {"title": "", "subtitle": ""}

    parts = [p.strip() for p in SPLIT.split(raw) if p.strip()]
    if not parts:
        return {"title": "", "subtitle": ""}

    first = _strip_filler(parts[0])
    title = first
    # 首句太短就把下一句接上
    if len(title) < 6 and len(parts) > 1:
        title = title + parts[1]
    title = _trim_to(title, 8, 14)

    # 副标题：第一句剩下的部分，或第二句
    rest = ""
    if first and first != title and first.startswith(title):
        rest = first[len(title):].lstrip("，,、 ")
    if not rest and len(parts) > 1:
        rest = parts[1]
    if not rest and len(first) > len(title):
        rest = first[len(title):]
    subtitle = rest[:20].strip("，,、。 ")

    return {"title": title, "subtitle": subtitle}