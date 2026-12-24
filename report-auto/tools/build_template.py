"""tools/build_template.py —— 把"报告案例"加工成带占位符的空白模板

用法：
    python tools/build_template.py "案例报告.docx"

做的事（只做一次，产物是 templates/report_template.docx）：
1. 封面表去掉浮动定位（tblpPr），改为普通表格，便于后续动态内容排版；
2. 封面 No./产品名称/委托单位/检验类别/页码行改为占位符 + PAGE/NUMPAGES 域；
3. 样品信息表（含结论、签发日期、批准审核编制）各值单元格改为占位符；
4. 删除案例里的 3 张数据表和手工写的页码段落；
5. 页眉补一行 "No.  /  共 N 页 第 P 页（Page P of N）"，由域自动计算；
6. 表格之间只留 1pt 的分页段落，避免空白页。
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

import docx
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from docxutil import apply_font, add_field, set_paragraph_text, fill_cell  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "templates", "report_template.docx")


def unique_cells(row):
    out, seen = [], set()
    for c in row.cells:
        if id(c._tc) in seen:
            continue
        seen.add(id(c._tc))
        out.append(c)
    return out


def set_cell(cell, text):
    """整体重写单元格（多段单元格不会残留旧文字、保留原字体）。"""
    fill_cell(cell, text)


def convert_doc_to_docx(src: str) -> str:
    """Windows + Office 环境下把 .doc 转成 .docx（失败则抛错提示用户手转）。"""
    try:
        import win32com.client as win32  # type: ignore
    except ImportError:
        raise RuntimeError("输入是 .doc，请先用 Word 另存为 .docx 再运行本脚本")
    tmp = os.path.join(tempfile.gettempdir(), "case_converted.docx")
    word = win32.gencache.EnsureDispatch("Word.Application")
    word.Visible = False
    doc = word.Documents.Open(os.path.abspath(src), False, True)
    doc.SaveAs(tmp, 16)
    doc.Close(False)
    word.Quit()
    return tmp


def build(src: str, out: str = OUT) -> str:
    if src.lower().endswith(".doc"):
        src = convert_doc_to_docx(src)

    d = docx.Document(src)
    body = d.element.body
    tables = d.tables
    if len(tables) < 2:
        raise RuntimeError("案例文档结构不符合预期：至少需要封面表 + 样品信息表")

    cover, info = tables[0], tables[1]

    # ---------- 1. 封面表：保持案例里的浮动定位（vertAnchor=page），位置与案例完全一致 ----------
    #        tblpPr 里的 tblpY 决定封面在页面上的绝对位置，删掉会让整页内容下移。

    # ---------- 2. 封面占位符 ----------
    rows = cover.rows
    set_cell(unique_cells(rows[4])[0], "No.{{report_no}}")
    set_cell(unique_cells(rows[5])[1], "{{sample_name}}")
    set_cell(unique_cells(rows[6])[1], "{{client}}")
    set_cell(unique_cells(rows[7])[1], "{{test_type}}")

    # 封面底部那一行手工页码：案例里因为行高只有 0.16cm 本来就看不到，
    # 页码改由页眉的 PAGE/NUMPAGES 域统一给出，这里直接删掉，避免它把封面表撑高、跨页。
    last_cell = unique_cells(rows[9])[0]
    for para in list(last_cell.paragraphs):
        if "No." in para.text and "页" in para.text:
            para._p.getparent().remove(para._p)

    # ---------- 3. 样品信息表 ----------
    irows = info.rows
    mapping = {
        0: {1: "{{client}}\n{{client_address}}"},
        1: {1: "{{manufacturer}}\n{{manufacturer_address}}"},
        2: {1: "{{sample_name}}", 3: "{{sample_qty}}"},
        3: {1: "{{sample_desc}}", 3: "{{phone}}"},
        5: {1: "{{receipt_way}}", 3: "{{receipt_date}}"},
        6: {1: "{{test_period}}", 3: "{{sample_no}}"},
        7: {1: "{{test_basis}}"},
        8: {1: "{{judge_basis}}"},
        9: {1: "{{conclusion}}"},
        10: {1: "签发日期：{{issue_date_cn}}"},
        12: {1: "{{remark}}"},
    }
    for ri, cells_map in mapping.items():
        cells = unique_cells(irows[ri])
        for ci, text in cells_map.items():
            if ci < len(cells):
                set_cell(cells[ci], text)

    # 批准 / 审核 / 编制
    sig = unique_cells(irows[13])
    for idx, placeholder in ((1, "{{approver}}"), (3, "{{reviewer}}"), (5, "{{editor}}")):
        if idx < len(sig):
            set_cell(sig[idx], placeholder)

    # ---------- 4. 删除数据表 / 手工页码 / 结尾段落 ----------
    keep = {cover._tbl, info._tbl}
    for child in list(body.iterchildren()):
        if child.tag == qn("w:tbl"):
            if child not in keep:
                body.remove(child)
        elif child.tag == qn("w:p"):
            body.remove(child)

    # ---------- 5. 页眉：标题表 + No./页码行 ----------
    sec = d.sections[0]
    hdr = sec.header
    hdr.is_linked_to_previous = False
    for p in list(hdr.paragraphs):
        p._p.getparent().remove(p._p)
    hp = hdr.add_paragraph()
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(19.0), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_before = Pt(0)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run("No.{{report_no}}")
    apply_font(r, size=10.5, font_cn="宋体", font_en="Times New Roman")
    r = hp.add_run("\t共 ")
    apply_font(r, size=10.5, font_cn="宋体", font_en="Times New Roman")
    f = add_field(hp, "NUMPAGES")
    apply_font(f, size=10.5, font_cn="宋体", font_en="Times New Roman")
    r = hp.add_run(" 页 第 ")
    apply_font(r, size=10.5, font_cn="宋体", font_en="Times New Roman")
    f = add_field(hp, "PAGE")
    apply_font(f, size=10.5, font_cn="宋体", font_en="Times New Roman")
    r = hp.add_run(" 页（Page ")
    apply_font(r, size=10.5, font_cn="宋体", font_en="Times New Roman")
    f = add_field(hp, "PAGE")
    apply_font(f, size=10.5, font_cn="宋体", font_en="Times New Roman")
    r = hp.add_run(" of ")
    apply_font(r, size=10.5, font_cn="宋体", font_en="Times New Roman")
    f = add_field(hp, "NUMPAGES")
    apply_font(f, size=10.5, font_cn="宋体", font_en="Times New Roman")
    r = hp.add_run("）")
    apply_font(r, size=10.5, font_cn="宋体", font_en="Times New Roman")

    # ---------- 6. 页面骨架 ----------
    # 案例里的封面是"环绕型浮动表"（tblpPr + 四周文字环绕），紧随其后的样品信息表
    # 因为绕不开这张 19cm 宽的表，会被自然挤到第 2 页 —— 不需要手工分页符。
    # 这里只在样品信息表之后再垫一个 1pt 段落，作为生成器插入数据表的锚点。
    sectPr = body.find(qn("w:sectPr"))
    from docx.enum.text import WD_LINE_SPACING
    from docx.text.paragraph import Paragraph

    el = body.makeelement(qn("w:p"), {})
    p = Paragraph(el, d)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.paragraph_format.line_spacing = Pt(1)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.add_run("").font.size = Pt(1)
    sectPr.addprevious(el)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    d.save(out)
    return out


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else ""
    if not src:
        print("用法: python tools/build_template.py <案例报告.docx|.doc>")
        sys.exit(1)
    path = build(src)
    print("template =>", path)
