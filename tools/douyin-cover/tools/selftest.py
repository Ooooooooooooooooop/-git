"""自检脚本：无界面跑一遍全部模板，输出样图并打印耗时。

改过模板参数或渲染逻辑后，跑一次就能看出有没有把版面搞坏：
    python tools/selftest.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from core import templates as T  # noqa: E402
from core.renderer import CoverSpec, render, save  # noqa: E402

OUT = BASE / "output" / "_demo"
HORIZONTAL = r"C:\Windows\Web\4K\Wallpaper\Windows\img0_3840x2160.jpg"
VERTICAL = r"C:\Windows\Web\4K\Wallpaper\Windows\img0_2160x3840.jpg"

CASES = [
    ("black_gold", "这个行业｜正在悄悄换人", "3 个信号已经出现", HORIZONTAL, "cover", "EP.01", "douyin"),
    ("white_top", "别再瞎忙了", "效率差 10 倍的真实原因", HORIZONTAL, "cover", "", "xhs"),
    ("outline", "我以为的稳定", "其实是最大的风险来源", VERTICAL, "cover", "", "hd"),
    ("block_poster", "老板让你加班时｜千万别说的那句话", "第 3 句最致命", HORIZONTAL, "blur", "", "square"),
    ("minimal", "所有翻身的人", "都熬过了这一段", None, "cover", "", "gzh"),
    ("black_gold", "封面速成模板", "A4 竖版版面校验", VERTICAL, "cover", "", "a4"),
    ("white_top", "横向版面校验", "A4 横版", HORIZONTAL, "cover", "", "a4l"),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"模板数：{len(T.TEMPLATES)}   输出目录：{OUT}\n")
    print(f"{'模板':<14}{'画布':<13}{'尺寸':<14}{'耗时':>8}   文件")
    print("-" * 82)
    for key, title, sub, img, mode, corner, size in CASES:
        spec = CoverSpec(title=title, subtitle=sub, corner=corner,
                         image_path=img, fill_mode=mode, template=key, size=size)
        t0 = time.perf_counter()
        out = render(spec)
        cost = (time.perf_counter() - t0) * 1000
        name = f"{key}_{size}.jpg"
        path = save(out, OUT / name)
        print(f"{T.get(key).name:<14}{size:<13}{f'{out.width}x{out.height}':<14}"
              f"{cost:>7.0f}ms   {path.name}")

    # 超长标题压力测试：必须自动缩字号、限制行数
    long_title = "我用三个月时间验证了这条路径到底能不能走通并且拿到了结果"
    spec = CoverSpec(title=long_title, subtitle="一条视频讲清楚", template="black_gold",
                     image_path=HORIZONTAL, size="a4")
    t0 = time.perf_counter()
    out = render(spec)
    cost = (time.perf_counter() - t0) * 1000
    save(out, OUT / "stress_long_title_a4.jpg")
    print(f"{'超长标题压力测试':<14}{'a4':<13}{f'{out.width}x{out.height}':<14}"
          f"{cost:>7.0f}ms   stress_long_title_a4.jpg")

    print("\n全部渲染成功。")
    return 0


if __name__ == "__main__":
    sys.exit(main())