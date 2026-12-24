"""docxutil.py —— Word OOXML 底层操作工具

只做"零件级"的事：占位符填充、域代码、表格边框/行高/跨页重复表头、单元格样式。
业务逻辑不放在这里。
"""
from __future__ import annotations

import copy
import re
from typing import Iterable, Iterator, Optional

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Twips
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph
from docx.text.run import Run

PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


# --------------------------------------------------------------------------- #
# 遍历
# --------------------------------------------------------------------------- #
def iter_block_items(parent) -> Iterator[object]:
    """按文档顺序产出 Paragraph 与 Table（支持 Document / Header / Footer / Cell）。"""
    from docx.document import Document as _Document
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P

    if isinstance(parent, _Document):
        parent_elm = parent.element.body
    else:
        parent_elm = getattr(parent, "_tc", None)
        if parent_elm is None:
            parent_elm = parent._element
    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


def _unique_cells(row):
    seen = set()
    for cell in row.cells:
        key = id(cell._tc)
        if key in seen:
            continue
        seen.add(key)
        yield cell


def iter_all_paragraphs(container) -> Iterator[Paragraph]:
    """深度遍历：正文段落 + 所有表格内段落（含嵌套表），合并单元格只走一次。"""
    for block in iter_block_items(container):
        if isinstance(block, Paragraph):
            yield block
        else:
            for row in block.rows:
                for cell in _unique_cells(row):
                    for p in cell.paragraphs:
                        yield p
                    for tbl in cell.tables:
                        for p in iter_all_paragraphs(tbl):
                            yield p


def iter_document_paragraphs(doc) -> Iterator[Paragraph]:
    """正文 + 页眉 + 页脚里的所有段落（页眉页脚各自去重）。"""
    seen = set()
    for p in iter_all_paragraphs(doc):
        yield p
    for section in doc.sections:
        for hf in (section.header, section.footer,
                   section.first_page_header, section.first_page_footer,
                   section.even_page_header, section.even_page_footer):
            try:
                if hf.is_linked_to_previous:
                    continue
                root = hf._element
            except Exception:
                continue
            if id(root) in seen:
                continue
            seen.add(id(root))
            for p in iter_all_paragraphs(hf):
                yield p


# --------------------------------------------------------------------------- #
# 段落文本
# --------------------------------------------------------------------------- #
def _clone_run_pr(p: Paragraph):
    for r in p.runs:
        if r._r.find(qn("w:rPr")) is not None:
            return copy.deepcopy(r._r.find(qn("w:rPr")))
        if r.text.strip():
            return None
    return None


def clear_paragraph(p: Paragraph) -> None:
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    # 清掉可能残留的超链接/域
    for child in list(p._p):
        if child.tag in (qn("w:hyperlink"), qn("w:fldSimple")):
            p._p.remove(child)


def set_paragraph_text(p: Paragraph, text: str) -> None:
    """整体重写段落文字，保留第一个 run 的字体格式；\\n 转为换行符 w:br。"""
    rpr = _clone_run_pr(p)
    clear_paragraph(p)
    lines = str(text).split("\n")
    for idx, line in enumerate(lines):
        run = p.add_run()
        if rpr is not None:
            run._r.insert(0, copy.deepcopy(rpr))
        run.text = line
        if idx != len(lines) - 1:
            br = OxmlElement("w:br")
            run._r.append(br)


def replace_placeholders(p: Paragraph, mapping: dict) -> bool:
    """把段落中的 {{key}} 替换成 mapping[key]；返回是否有改动。

    优先在单个 run 内替换（run.text 的 setter 会把 \\n 转 <w:br/>、\\t 转 <w:tab/>），
    这样不会破坏段落里已有的 PAGE/NUMPAGES 域；只有占位符被 Word 拆到多个 run 时，
    才退化为"合并文本到第一个 run"的兜底做法。
    """

    def _sub(m):
        key = m.group(1)
        if key not in mapping:
            return m.group(0)
        return "" if mapping[key] is None else str(mapping[key])

    changed = False
    for run in p.runs:
        text = run.text
        if "{{" not in text:
            continue
        new = PLACEHOLDER_RE.sub(_sub, text)
        if new != text:
            run.text = new
            changed = True

    flat = "".join(r.text for r in p.runs)
    if "{{" in flat:
        new_flat = PLACEHOLDER_RE.sub(_sub, flat)
        if new_flat != flat:
            runs = p.runs
            if runs:
                runs[0].text = new_flat
                for run in runs[1:]:
                    run.text = ""
                changed = True
    return changed


def fill_document_placeholders(doc, mapping: dict) -> int:
    n = 0
    for p in iter_document_paragraphs(doc):
        if replace_placeholders(p, mapping):
            n += 1
    return n


# --------------------------------------------------------------------------- #
# 域代码（页码 / 总页数）
# --------------------------------------------------------------------------- #
def add_field(paragraph: Paragraph, instr: str, cached: str = "1") -> Run:
    """插入一个简单域，如 PAGE / NUMPAGES。"""
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), f" {instr} ")
    run_el = OxmlElement("w:r")
    rpr_el = OxmlElement("w:rPr")
    run_el.append(rpr_el)
    t = OxmlElement("w:t")
    t.text = cached
    run_el.append(t)
    fld.append(run_el)
    paragraph._p.append(fld)
    return Run(run_el, paragraph)


# --------------------------------------------------------------------------- #
# 单元格 / 表格
# --------------------------------------------------------------------------- #
def apply_font(run: Run, *, size: Optional[float] = None, bold: Optional[bool] = None,
               font_cn: str = "宋体", font_en: str = "Times New Roman") -> None:
    """统一设置中英文字体、字号、加粗。"""
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    run.font.name = font_en
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), font_en)
    rFonts.set(qn("w:hAnsi"), font_en)
    rFonts.set(qn("w:eastAsia"), font_cn)


def fill_cell(cell, text: str) -> None:
    """整体重写单元格内容（保留原段落的 pPr 与首个 run 的 rPr）。

    \\n 会拆成多个段落，和案例里"单位名 + 地址"两行的排法一致。
    不能用 cell.text = text，那会丢掉原字体；也不能只改第一段，多段单元格会残留旧文字。
    """
    from docx.text.paragraph import Paragraph

    paras = cell.paragraphs
    first = paras[0]
    rpr = None
    for r in first.runs:
        if r._r.find(qn("w:rPr")) is not None:
            rpr = copy.deepcopy(r._r.find(qn("w:rPr")))
            break

    for p in paras[1:]:
        p._p.getparent().remove(p._p)

    for child in list(first._p):
        if child.tag != qn("w:pPr"):
            first._p.remove(child)

    proto = copy.deepcopy(first._p)          # 只有 pPr 的样板段落
    lines = str(text).split("\n")
    last = first._p
    for idx, line in enumerate(lines):
        if idx == 0:
            target = first
        else:
            el = copy.deepcopy(proto)
            last.addnext(el)
            last = el
            target = Paragraph(el, cell)
        run = target.add_run(line)
        if rpr is not None:
            run._r.insert(0, copy.deepcopy(rpr))


def set_cell_text(cell: _Cell, text: str, *, bold: Optional[bool] = None,
                  size: Optional[float] = None, font_cn: str = "宋体",
                  font_en: str = "Times New Roman", align_center: bool = True) -> None:
    """写单元格：清空后写入，只保留第一段，格式统一。"""
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    cell.text = ""
    p = cell.paragraphs[0]
    set_paragraph_text(p, text)
    if align_center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        apply_font(run, size=size, bold=bold, font_cn=font_cn, font_en=font_en)


def set_cell_vertical_center(cell: _Cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("w:vAlign",):
        for el in tcPr.findall(qn(tag)):
            tcPr.remove(el)
    v = OxmlElement("w:vAlign")
    v.set(qn("w:val"), "center")
    tcPr.append(v)


def set_table_borders(table, outer_sz: int = 12, inner_sz: int = 4) -> None:
    tblPr = table._tbl.tblPr
    for el in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(el)
    borders = OxmlElement("w:tblBorders")
    for tag, sz in (("top", outer_sz), ("left", outer_sz), ("bottom", outer_sz),
                    ("right", outer_sz), ("insideH", inner_sz), ("insideV", inner_sz)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def set_table_layout_fixed(table, total_twips: int) -> None:
    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for el in tblPr.findall(qn(tag)):
            tblPr.remove(el)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(total_twips))
    w.set(qn("w:type"), "dxa")
    tblPr.append(w)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)


def set_table_cell_margins(table, left: int = 80, right: int = 80) -> None:
    tblPr = table._tbl.tblPr
    for el in tblPr.findall(qn("w:tblCellMar")):
        tblPr.remove(el)
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", 20), ("left", left), ("bottom", 20), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_col_widths(table, widths_twips: Iterable[int]) -> None:
    widths = list(widths_twips)
    grid = table._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        if i < len(widths):
            gc.set(qn("w:w"), str(widths[i]))
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            if idx < len(widths):
                cell.width = Twips(widths[idx])


def set_row_padding(row, top_twips: int = 20, bottom_twips: int = 20,
                    left_twips: int = 80, right_twips: int = 80) -> None:
    """给整行每个单元格设置 tcMar 内边距（用于分页后把剩余高度摊到本页各行）。

    tcPr 子元素有固定顺序（… tcBorders → shd → noWrap → tcMar → vAlign …），
    这里插在 vAlign 等元素之前，避免 Word 报"文件已损坏"。
    """
    after_tags = {"w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark"}
    for tc in row._tr.tc_lst:
        tcPr = tc.get_or_add_tcPr()
        old = tcPr.find(qn("w:tcMar"))
        if old is not None:
            tcPr.remove(old)
        mar = OxmlElement("w:tcMar")
        for tag, val in (("top", top_twips), ("left", left_twips),
                         ("bottom", bottom_twips), ("right", right_twips)):
            el = OxmlElement(f"w:{tag}")
            el.set(qn("w:w"), str(int(val)))
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        anchor = None
        for child in tcPr:
            if child.tag in {qn(t) for t in after_tags}:
                anchor = child
                break
        if anchor is None:
            tcPr.append(mar)
        else:
            anchor.addprevious(mar)


def set_row_height(row, cm: float, at_least: bool = True) -> None:
    from docx.enum.table import WD_ROW_HEIGHT_RULE
    row.height = Pt(cm * 28.3465)
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST if at_least else WD_ROW_HEIGHT_RULE.EXACTLY


def set_row_cant_split(row, cant: bool = False) -> None:
    trPr = row._tr.get_or_add_trPr()
    for el in trPr.findall(qn("w:cantSplit")):
        trPr.remove(el)
    if cant:
        trPr.append(OxmlElement("w:cantSplit"))


def set_repeat_table_header(row) -> None:
    """表头跨页重复。只对表头行调用。"""
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def add_tiny_spacer(doc, page_break_before: bool = False) -> Paragraph:
    """表格后面垫一个 1pt/固定 1pt 行距的空段落，避免多出空白页。"""
    from docx.enum.text import WD_LINE_SPACING

    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(1)
    run = p.add_run("")
    run.font.size = Pt(1)
    if page_break_before:
        pf.page_break_before = True
    return p
