"""layout.py —— 分页装箱 + 非末页撑满

硬性规则（覆盖此前"允许行跨页"的做法）：
1. 单行绝不跨页：所有数据行 <w:cantSplit/>；同组（连续同 seq+item）行 keep_with_next 绑成一块，
   整组放不下就整体下移，绝不出现"上一页露个头、下一页只剩技术要求续行"。
2. 非末页不留白：把"页面下边界 − 本页表格底边"的剩余高度，均匀摊到本页各行的单元格上下内边距
   （<w:tcMar>），让表格底边贴住页脚上方；只有最后一页自然收尾。

实现（全部基于真实排版，不靠估算）：
   ① 按自然高度生成草稿 docx
   ② Word COM 读每行落在第几页（垂直合并下 Rows 集合不可用，改用 ColumnIndex=5 的单元格取 RowIndex）
   ③ Word 转 PDF，pdfplumber 读每页表格底边与页面下边界
   ④ 算每页要补的高度 → 回写 tcMar → 重新生成
   ⑤ 再读一遍复核：页数、每页行数、每页底边；不合格就按残差再修正一轮
Word 不可用时自动退回自然版式并给出 warning，不会产出坏文件。
"""
from __future__ import annotations

import os
import random
import shutil
import subprocess
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SAFETY_PT = 4.0        # 每页留的余量，避免 Word 舍入把整行挤到下一页
MIN_FIX_PT = 3.0       # 残差小于这个值就不折腾
TOL_HI = 12.0          # 底边与下边界允许的差（pt）
BASE_MAR_TW = 20       # 模板默认单元格上下内边距（twips）


# --------------------------------------------------------------------------- #
# Word COM / PDF 工具
# --------------------------------------------------------------------------- #
def _powershell() -> str:
    """找到可用的 powershell.exe（服务进程的 PATH 里不一定有）。"""
    for name in ("powershell", "powershell.exe", "pwsh", "pwsh.exe"):
        found = shutil.which(name)
        if found:
            return found
    for cand in (r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
                 r"C:\Program Files\PowerShell\7\pwsh.exe"):
        if os.path.exists(cand):
            return cand
    raise RuntimeError("找不到 PowerShell，无法调用 Word 排版")


def _run_ps(script: str, timeout: int = 180) -> str:
    path = os.path.join(tempfile.gettempdir(), "ra_%d_%d.ps1" % (os.getpid(), random.randint(0, 9999)))
    with open(path, "w", encoding="utf-8-sig") as fh:      # BOM，中文路径才不乱码
        fh.write(script)
    try:
        proc = subprocess.run([_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass",
                               "-File", path], capture_output=True, text=True, timeout=timeout)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "PowerShell 执行失败").strip()[:500])
    return proc.stdout


def word_row_pages(docx_path: str) -> list:
    """返回每个数据行所在的页码（0 基下标 = 第 1 个数据行）。"""
    docx_path = os.path.abspath(docx_path)
    script = f"""
$ErrorActionPreference="Stop"
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
try {{
  $d = $w.Documents.Open("{docx_path}", $false, $true)
  $t = $null
  foreach ($tb in $d.Tables) {{ if ($tb.Columns.Count -ge 7) {{ $t = $tb }} }}
  if ($null -eq $t) {{ throw "no data table" }}
  foreach ($c in $t.Range.Cells) {{
    if ($c.ColumnIndex -eq 5) {{
      Write-Output ("R|" + $c.RowIndex + "|" + $c.Range.Information(3))
    }}
  }}
  $d.Close($false)
}} finally {{
  $w.Quit()
}}
"""
    out = _run_ps(script)
    pages = {}
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("R|"):
            continue
        parts = line.split("|")
        if len(parts) == 3:
            try:
                pages[int(parts[1])] = int(parts[2])
            except ValueError:
                pass
    if not pages:
        raise RuntimeError("Word 没读出数据行分页")
    rows = sorted(r for r in pages if r >= 2)      # 第 1 行是表头
    return [pages[r] for r in rows]


def docx_to_pdf(docx_path: str, pdf_path: str) -> str:
    docx_path = os.path.abspath(docx_path)
    pdf_path = os.path.abspath(pdf_path)
    _run_ps(f"""
$ErrorActionPreference="Stop"
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
try {{
  $d = $w.Documents.Open("{docx_path}", $false, $true)
  $d.SaveAs("{pdf_path}", 17)
  $d.Close($false)
}} finally {{
  $w.Quit()
}}
""")
    if not os.path.exists(pdf_path):
        raise RuntimeError("Word 转 PDF 失败")
    return pdf_path


def pdf_data_tables(pdf_path: str) -> dict:
    """每页检测数据表的位置：{page_h, bottom_limit, tables:[{top,bottom}]}"""
    import pdfplumber

    out = {"page_h": None, "tables": []}
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            if out["page_h"] is None:
                out["page_h"] = round(page.height, 2)
            for t in page.find_tables():
                if len(t.columns) < 6:
                    continue
                out["tables"].append({"top": round(t.bbox[1], 2),
                                      "bottom": round(t.bbox[3], 2)})
    if not out["tables"]:
        raise RuntimeError("PDF 里没找到检测数据表")
    out["bottom_limit"] = round(out["page_h"] - 72.0, 2)     # 下页边距 2.54cm
    return out


# --------------------------------------------------------------------------- #
# 补高
# --------------------------------------------------------------------------- #
def _split_by_page(pages: list) -> list:
    """[(页码, [行下标...]), ...] 按页码升序。"""
    order = sorted(set(pages))
    return [(p, [i for i, v in enumerate(pages) if v == p]) for p in order]


def plan_padding(pages: list, tables: list, bottom_limit: float, rows: int) -> tuple:
    """算每行要加的上下内边距（twips）。非末页按均匀方式填满。"""
    pad = [0.0] * rows
    info = []
    group = _split_by_page(pages)
    for k, (pageno, idxs) in enumerate(group):
        last = k == len(group) - 1
        bottom = tables[k]["bottom"] if k < len(tables) else None
        leftover = (bottom_limit - bottom) if bottom is not None else 0.0
        add_tw = 0
        if not last and leftover > MIN_FIX_PT and idxs:
            # 每行加 2*delta，n 行合计 = leftover - 余量
            delta_pt = (leftover - SAFETY_PT) / (2.0 * len(idxs))
            add_tw = int(round(delta_pt * 20))       # 1pt = 20 twips
            for i in idxs:
                pad[i] = add_tw
        info.append({"page": k + 1, "rows": len(idxs), "leftover": round(leftover, 1),
                     "pad_tw": add_tw})
    return pad, info


def check_layout(pages: list, tables: list, bottom_limit: float) -> dict:
    group = _split_by_page(pages)
    bottoms = []
    ok = True
    for k, (pageno, idxs) in enumerate(group):
        bottom = tables[k]["bottom"] if k < len(tables) else None
        if bottom is None:
            ok = False
            continue
        gap = round(bottom_limit - bottom, 1)
        bottoms.append(gap)
        if k != len(group) - 1 and (gap > TOL_HI or gap < -1.0):
            ok = False
    return {"ok": ok, "gaps": bottoms, "pages": [g[0] for g in group],
            "rows_per_page": [len(g[1]) for g in group]}


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def generate(payload: dict, out_path: str, template: str = None, attempts: int = 3) -> dict:
    import generator

    warnings = []
    payload = dict(payload)
    if not payload.get("rows"):
        cfg = generator.load_standard(payload["standard_id"])
        payload["rows"] = generator.get_rows(cfg, payload["test_type"])
    rows_n = len(payload["rows"])

    workdir = tempfile.mkdtemp(prefix="report_auto_")
    tpl_kw = {"template": template} if template else {}

    def build(path, pad=None):
        return generator.build_report(payload, path, pad=pad, **tpl_kw)

    try:
        draft = os.path.join(workdir, "draft.docx")
        build(draft)
        draft_pages = word_row_pages(draft)
        if len(draft_pages) != rows_n:
            raise RuntimeError(f"分页行数异常 {len(draft_pages)}≠{rows_n}")
        draft_pdf = docx_to_pdf(draft, os.path.join(workdir, "draft.pdf"))
        geo = pdf_data_tables(draft_pdf)
        bottom_limit = geo["bottom_limit"]
        pad, page_info = plan_padding(draft_pages, geo["tables"], bottom_limit, rows_n)
    except Exception as exc:                       # 没装 Word 等
        warnings.append(f"分页测量跳过（{exc}），按自然行高输出")
        built = generator.build_report(payload, out_path, **tpl_kw)
        built.update({"layout": "natural", "pages": 0, "page_info": [], "warnings": warnings})
        shutil.rmtree(workdir, ignore_errors=True)
        return built

    # 迭代修正：每轮按实测残差调整本页内边距
    best = None
    for attempt in range(max(1, attempts)):
        try:
            built = generator.build_report(payload, out_path, pad=pad, **tpl_kw)
            pages = word_row_pages(out_path)
            final_pdf = docx_to_pdf(out_path, os.path.join(workdir, f"final{attempt}.pdf"))
            tables = pdf_data_tables(final_pdf)["tables"]
            chk = check_layout(pages, tables, bottom_limit)
            best = {"pages": pages, "check": chk, "pad": list(pad), "attempt": attempt + 1}
            if chk["ok"] or attempt == max(1, attempts) - 1:
                break
            # 按残差修正：把差额摊回本页各行
            group = _split_by_page(pages)
            newpad = list(pad)
            for k, (pageno, idxs) in enumerate(group):
                if k == len(group) - 1 or k >= len(tables) or not idxs:
                    continue
                gap = bottom_limit - tables[k]["bottom"]
                add_tw = int(round((gap - SAFETY_PT) / (2.0 * len(idxs)) * 20))
                for i in idxs:
                    newpad[i] = max(0, pad[i] + add_tw)
            pad = newpad
        except Exception as exc:
            warnings.append(f"第 {attempt + 1} 轮排版失败：{exc}")
            break

    if best is None:
        warnings.append("分页排版失败，按自然行高输出")
        built = generator.build_report(payload, out_path, **tpl_kw)
        built.update({"layout": "natural", "pages": 0, "page_info": [], "warnings": warnings})
    else:
        built.update({
            "layout": "stretched",
            "pages": len(_split_by_page(best["pages"])),
            "page_info": page_info,
            "check": best["check"],
            "warnings": warnings,
        })
        if not best["check"]["ok"]:
            warnings.append("仍有页面底边未贴住下边界，已尽力（见 check.gaps）")

    shutil.rmtree(workdir, ignore_errors=True)
    return built


def generate_report(payload: dict, out_path: str, template: str = None) -> dict:
    return generate(payload, out_path, template)
