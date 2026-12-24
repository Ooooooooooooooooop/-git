"""generator.py —— 按标准配置 + 表单数据生成 .docx 报告

设计要点：
* 项目清单/顺序/单位/条款号全部来自 config/standards/*.json，代码里没有任何 JB/T 10216 的项目；
* 检测数据页是"一张连续表格"，表头行带 tblHeader（跨页自动重复），数据行不设 cantSplit；
* 表格后接 1pt 固定行距空段落，避免 Word 把表格尾部的空段落撑成空白页。
"""
from __future__ import annotations

import copy
import glob
import json
import os
import re
from datetime import date

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.table import Table

from docxutil import (
    add_field,
    apply_font,
    fill_document_placeholders,
    set_col_widths,
    set_repeat_table_header,
    set_row_cant_split,
    set_row_height,
    set_row_padding,
    set_table_borders,
    set_table_cell_margins,
    set_table_layout_fixed,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STANDARDS_DIR = os.path.join(BASE_DIR, "config", "standards")
TEMPLATE_PATH = os.path.join(BASE_DIR, "templates", "report_template.docx")

# 数据表 7 列的宽度（twips），合计 = A4 宽 21cm - 左右页边距 2cm = 10772
COL_WIDTHS = [746, 855, 856, 856, 4413, 1592, 1454]
COL_SEQ, COL_ITEM, COL_SUB, COL_UNIT, COL_REQ, COL_RESULT, COL_EVAL = range(7)

HEADERS = [
    ("序号", "No."),
    ("检验检测项目", "Test Item"),
    ("", ""),                      # 与上一列合并
    ("单位", "Unit"),
    ("技  术  要  求", "Technical Requirement"),
    ("检验检测结果", "Test Result"),
    ("单项评价", "Single Item Evaluation"),
]
CENTER_COLS = {COL_SEQ, COL_ITEM, COL_SUB, COL_UNIT, COL_EVAL}

BODY_SIZE = 10.5      # 五号
HEADER_MIN_H = 1.9    # cm
ROW_MIN_H = 1.0       # cm
BASE_MAR_TW = 20      # 单元格默认上下内边距（twips），与 set_table_cell_margins 一致


# --------------------------------------------------------------------------- #
# 标准配置
# --------------------------------------------------------------------------- #
def list_standards() -> list:
    """扫描 standards 目录：新增一个 JSON 就多一个标准，不需要改代码。"""
    out = []
    for path in sorted(glob.glob(os.path.join(STANDARDS_DIR, "*.json"))):
        try:
            cfg = _read_json(path)
        except Exception as exc:                      # 配置写错时不至于整个程序崩
            out.append({"id": os.path.splitext(os.path.basename(path))[0],
                        "standard": os.path.basename(path),
                        "name": f"配置读取失败：{exc}",
                        "types": [], "error": str(exc)})
            continue
        out.append({
            "id": os.path.splitext(os.path.basename(path))[0],
            "standard": cfg.get("standard", ""),
            "name": cfg.get("name", ""),
            "types": list(cfg.get("types", {}).keys()),
        })
    return out


def _read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_standard(standard_id: str) -> dict:
    path = os.path.join(STANDARDS_DIR, f"{standard_id}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到标准配置：{standard_id}")
    cfg = _read_json(path)
    cfg["_id"] = standard_id
    cfg["_path"] = path
    if not cfg.get("types"):
        raise ValueError(f"{standard_id}.json 缺少 types 配置")
    return cfg


def match_standard(text: str) -> str | None:
    """从"检验检测依据"文本里猜标准，命中 aliases 即返回标准 id。"""
    if not text:
        return None
    flat = re.sub(r"\s+", "", text).upper()
    for item in list_standards():
        cfg_path = os.path.join(STANDARDS_DIR, item["id"] + ".json")
        try:
            cfg = _read_json(cfg_path)
        except Exception:
            continue
        keys = [cfg.get("standard", "")] + list(cfg.get("aliases", []))
        for k in keys:
            k2 = re.sub(r"\s+", "", k or "").upper()
            if k2 and k2 in flat:
                return item["id"]
    return None


def get_rows(cfg: dict, test_type: str) -> list:
    """取某个检验类别的项目数组，并按配置顺序展开子项（children 可选）。"""
    types = cfg.get("types", {})
    if test_type not in types:
        raise KeyError(f"标准 {cfg.get('standard')} 没有检验类别：{test_type}")
    rows = []
    for entry in types[test_type]:
        rows.append(_normalize_item(entry))
        for child in entry.get("children", []) or []:
            rows.append(_normalize_item(child))
    return rows


def _normalize_item(entry: dict) -> dict:
    return {
        "seq": str(entry.get("seq", "")),
        "item": entry.get("item", ""),
        "sub": entry.get("sub", ""),
        "unit": entry.get("unit", "—"),
        "clause": entry.get("clause", ""),
        "requirement": entry.get("requirement", ""),
        "result": entry.get("result", ""),
        "evaluation": entry.get("evaluation", ""),
        "group": bool(entry.get("group", False)),
    }


# --------------------------------------------------------------------------- #
# 富文本（上标 ^{} / 下标 _{} / 换行）
# --------------------------------------------------------------------------- #
TOKEN_RE = re.compile(r"(\^\{[^}]*\}|_\{[^}]*\})")


def write_rich(cell, text: str, *, size: float = BODY_SIZE,
               align=WD_ALIGN_PARAGRAPH.CENTER, bold: bool = False) -> None:
    """把 text 写进单元格，支持 ^{上标}、_{下标} 与 \\n 换行。"""
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    _write_lines(p, text, size=size, bold=bold)


def _write_lines(p, text: str, *, size: float, bold: bool) -> None:
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE

    lines = str(text).split("\n")
    for li, line in enumerate(lines):
        for token in TOKEN_RE.split(line):
            if not token:
                continue
            sup = sub = False
            if token.startswith("^{") and token.endswith("}"):
                token, sup = token[2:-1], True
            elif token.startswith("_{") and token.endswith("}"):
                token, sub = token[2:-1], True
            run = p.add_run(token)
            apply_font(run, size=size, bold=bold)
            if sup:
                run.font.superscript = True
            if sub:
                run.font.subscript = True
        if li != len(lines) - 1:
            p.add_run().add_break()


# --------------------------------------------------------------------------- #
# 数据表
# --------------------------------------------------------------------------- #
def build_data_table(doc, rows: list, pad: list | None = None) -> Table:
    """pad：每行的额外上下内边距（twips），来自 layout.py 的分页撑满结果；None 则用默认边距。"""
    table = doc.add_table(rows=1, cols=7)
    table.autofit = False
    set_table_layout_fixed(table, sum(COL_WIDTHS))
    set_table_borders(table, outer_sz=12, inner_sz=4)
    set_table_cell_margins(table, left=80, right=80)
    set_col_widths(table, COL_WIDTHS)

    # 表头：项目列横跨"项目 + 子项"两列
    head = table.rows[0]
    head_cells = head.cells
    merged_head = head_cells[COL_ITEM].merge(head_cells[COL_SUB])
    for idx, (cn, en) in enumerate(HEADERS):
        if idx == COL_SUB:
            continue
        cell = merged_head if idx == COL_ITEM else head_cells[idx]
        text = cn if not en else f"{cn}\n{en}"
        write_rich(cell, text, size=BODY_SIZE, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_row_height(head, HEADER_MIN_H)
    set_repeat_table_header(head)          # 只给表头设跨页重复

    # 数据行
    for idx, item in enumerate(rows):
        r = table.add_row()
        set_row_cant_split(r, True)        # 硬性要求：单行绝不跨页断行
        set_row_height(r, ROW_MIN_H)
        if pad and idx < len(pad) and pad[idx] > 0:
            set_row_padding(r, top_twips=BASE_MAR_TW + pad[idx],
                            bottom_twips=BASE_MAR_TW + pad[idx])
        for ci in range(7):
            r.cells[ci].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    # 先填文字（纵向合并前，续行留空，避免合并后文字重复）
    group_start = None
    for ri, item in enumerate(rows, start=1):
        row = table.rows[ri]
        cells = row.cells
        has_sub = bool(item["sub"])
        align_req = WD_ALIGN_PARAGRAPH.LEFT
        write_rich(cells[COL_SEQ], item["seq"], size=BODY_SIZE)
        if has_sub:
            if group_start is None:
                write_rich(cells[COL_ITEM], item["item"], size=BODY_SIZE)
            write_rich(cells[COL_SUB], item["sub"], size=BODY_SIZE)
        else:
            write_rich(cells[COL_ITEM], item["item"], size=BODY_SIZE)
        write_rich(cells[COL_UNIT], item["unit"], size=BODY_SIZE)
        write_rich(cells[COL_REQ], item["requirement"], size=BODY_SIZE, align=align_req)
        write_rich(cells[COL_RESULT], item["result"], size=BODY_SIZE, align=align_req)
        write_rich(cells[COL_EVAL], item["evaluation"], size=BODY_SIZE)

    # ① 先做横向合并：非子项行的"检验项目"列横跨 项目+子项 两格
    for ri, item in enumerate(rows, start=1):
        if item["sub"]:
            continue
        merged = table.cell(ri, COL_ITEM).merge(table.cell(ri, COL_SUB))
        _squash_cell(merged)
        merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for p in merged.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ② 再做纵向合并：连续"同序号 + 同项目"的行，合并序号列、项目列（单位相同时一起合并）
    #   例：2 制造精度 下 2.1~2.5 五个子项；6 表面防护层厚度试验 两行不同技术要求
    i, n = 0, len(rows)
    while i < n:
        j = i
        while (j + 1 < n
               and rows[j + 1]["seq"] == rows[i]["seq"]
               and rows[j + 1]["item"] == rows[i]["item"]):
            j += 1
        if j > i:
            for col in (COL_SEQ, COL_ITEM):
                merged = table.cell(i + 1, col).merge(table.cell(j + 1, col))
                _squash_cell(merged)
                merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if len({rows[k]["unit"] for k in range(i, j + 1)}) == 1:
                merged = table.cell(i + 1, COL_UNIT).merge(table.cell(j + 1, COL_UNIT))
                _squash_cell(merged)
                merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            # ③ 分组绑定：组内除最后一行外都 keep_with_next，整组放不下就一起下移
            for k in range(i, j):
                for cell in table.rows[k + 1].cells:
                    for p in cell.paragraphs:
                        p.paragraph_format.keep_with_next = True
        i = j + 1

    set_col_widths(table, COL_WIDTHS)
    return table


def _set_row_height_pt(row, pt: float) -> None:
    """按 pt 设置行高（atLeast），用于分页后把本页空间摊到各行。"""
    from docx.enum.table import WD_ROW_HEIGHT_RULE

    row.height = Pt(max(1.0, float(pt)))
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST


def _squash_cell(cell) -> None:
    """合并单元格后清掉多出来的空段落，避免行高被撑大。"""
    paras = cell.paragraphs
    keep = None
    for p in paras:
        if p.text.strip():
            keep = p
            break
    if keep is None:
        keep = paras[0]
    for p in paras:
        if p is not keep:
            p._p.getparent().remove(p._p)


# --------------------------------------------------------------------------- #
# 生成入口
# --------------------------------------------------------------------------- #
def build_report(payload: dict, out_path: str, template: str = TEMPLATE_PATH,
                 pad: list | None = None) -> dict:
    standard_id = payload["standard_id"]
    test_type = payload["test_type"]
    cfg = load_standard(standard_id)

    rows = payload.get("rows")
    if not rows:
        rows = get_rows(cfg, test_type)
    else:
        rows = [_normalize_item(r) for r in rows]

    fields = _default_fields(cfg, payload)
    fields.update({k: v for k, v in (payload.get("fields") or {}).items() if v is not None})

    doc = Document(template)
    fill_document_placeholders(doc, fields)

    # 定位模板末尾那个 1pt 分页段落，数据表插在它后面
    body = doc.element.body
    sectPr = body.find(qn("w:sectPr"))
    trailing = sectPr.getprevious() if sectPr is not None else body[-1]

    table = build_data_table(doc, rows, pad)
    trailing.addnext(table._tbl)

    # 表后垫 1pt 段落 + "报告结束"
    spacer = doc.add_paragraph()
    _make_tiny(spacer)
    end_p = doc.add_paragraph()
    _make_end_mark(end_p)
    table._tbl.addnext(spacer._p)
    spacer._p.addnext(end_p._p)

    # 保证 sectPr 在最后
    if sectPr is not None and body[-1] is not sectPr:
        body.remove(sectPr)
        body.append(sectPr)

    leftover = sorted({m.group(1) for p in _all_text_para(doc)
                       for m in re.finditer(r"\{\{([A-Za-z0-9_]+)\}\}", p)})

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.save(out_path)
    return {
        "path": out_path,
        "rows": len(rows),
        "standard": cfg.get("standard"),
        "test_type": test_type,
        "unfilled_placeholders": leftover,
    }


def _make_tiny(p) -> None:
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(1)
    run = p.add_run("")
    run.font.size = Pt(1)


def _make_end_mark(p) -> None:
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(16)
    pf.space_after = Pt(0)
    run = p.add_run("====== 报告结束 ======")
    apply_font(run, size=14, bold=True)


def _all_text_para(doc):
    from docxutil import iter_document_paragraphs
    return [p.text for p in iter_document_paragraphs(doc)]


def _default_fields(cfg: dict, payload: dict) -> dict:
    """把配置里的默认值（依据、结论、判定依据）先塞进占位符，界面可覆盖。"""
    today = date.today()
    basis = payload.get("test_basis") or "\n".join(cfg.get("test_basis", []))
    conclusion = payload.get("conclusion") or cfg.get("conclusion_template", "") \
        .replace("{standard}", cfg.get("standard", ""))
    return {
        "report_no": "",
        "test_type": payload.get("test_type", ""),
        "client": "",
        "client_address": "",
        "manufacturer": "",
        "manufacturer_address": "",
        "sample_name": payload.get("sample_name", ""),
        "sample_qty": "",
        "sample_desc": "",
        "phone": "",
        "receipt_way": "委托方送样",
        "receipt_date": "",
        "test_period": "",
        "sample_no": "",
        "test_basis": basis,
        "judge_basis": cfg.get("judge_basis", ""),
        "conclusion": conclusion,
        "issue_date_cn": f"{today.year}  年  {today.month}  月  {today.day}  日",
        "remark": cfg.get("remark_default", ""),
        "approver": "",
        "reviewer": "",
        "editor": "",
    }
