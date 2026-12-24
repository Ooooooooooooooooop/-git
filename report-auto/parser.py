"""parser.py —— 委托书解析（.docx / .doc / .pdf）

原则：只从文件里"读"，读不到就留空，绝不猜、绝不编造。
返回结构：
{
  "fields": {applicant, applicant_address, contact, phone, manufacturer,
             manufacturer_address, sample_name, model, quantity, prod_date,
             test_basis, judge_basis, test_type, items, remark, batch, grade},
  "missing": [...],
  "warnings": [...]
}
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile

import docx

FIELD_LABELS = {
    "applicant": "委托单位",
    "applicant_address": "委托单位地址",
    "contact": "联系人",
    "phone": "联系电话",
    "manufacturer": "生产单位",
    "manufacturer_address": "生产单位地址",
    "sample_name": "样品名称",
    "model": "规格型号",
    "quantity": "样品数量",
    "prod_date": "生产日期",
    "test_basis": "检验检测依据",
    "judge_basis": "判定依据",
    "test_type": "检验类别",
    "items": "检验检测项目",
    "remark": "备注",
}

# 顺序敏感：先匹配更具体的词
LABEL_RULES = [
    ("委托方名称", "applicant"),
    ("委托单位", "applicant"),
    ("申请人", "applicant"),
    ("生产单位", "manufacturer"),
    ("样品名称", "sample_name"),
    ("规格", "model"),
    ("型号", "model"),
    ("样品数量", "quantity"),
    ("生产日期", "prod_date"),
    ("检验检测依据", "test_basis"),
    ("检验依据", "test_basis"),
    ("判定依据", "judge_basis"),
    ("检验类别", "test_type"),
    ("检验检测项目", "items"),
    ("检验项目", "items"),
    ("其他约定", "remark"),
    ("备注", "remark"),
    ("地址", "applicant_address"),
    ("联系人", "contact_phone"),
]

STD_TOKEN_RE = re.compile(
    r"((?:JB|GB|NB|YB|JG|CJ|DL|HG|ISO|IEC|EN)\s*/?\s*T?\s*\d+(?:\.\d+)*(?:[-—]\d{4})?)",
    re.IGNORECASE,
)
CN_RE = re.compile(r"[\u4e00-\u9fff]")


# --------------------------------------------------------------------------- #
# 读取
# --------------------------------------------------------------------------- #
def _norm(text: str) -> str:
    return re.sub(r"[ \t\u00a0]+", " ", (text or "").replace("\r", "\n")).strip()


def _unique(row_cells):
    out, seen = [], set()
    for c in row_cells:
        if id(c._tc) in seen:
            continue
        seen.add(id(c._tc))
        out.append(c)
    return out


def _rows_from_docx(path: str):
    doc = docx.Document(path)
    rows = []
    for table in doc.tables:
        for row in table.rows:
            cells = [_norm(c.text) for c in _unique(row.cells)]
            if any(cells):
                rows.append(cells)
    body_lines = [p.text for p in doc.paragraphs if p.text.strip()]
    return rows, body_lines


def _convert_doc(path: str) -> str:
    """用本机 Word 把 .doc 转成 .docx（仅 Windows + Office）。"""
    out = os.path.join(tempfile.gettempdir(), f"entrust_{os.getpid()}.docx")
    script = (
        "$w=New-Object -ComObject Word.Application;$w.Visible=$false;"
        f"$d=$w.Documents.Open('{os.path.abspath(path)}',$false,$true);"
        f"$d.SaveAs('{out}',16);$d.Close($false);$w.Quit()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script],
                   check=True, capture_output=True, timeout=120)
    return out


def _rows_from_pdf(path: str):
    import pdfplumber

    lines = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            lines.extend([ln.strip() for ln in text.splitlines() if ln.strip()])
    return [lines], lines


def load_text_rows(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return _rows_from_docx(path)
    if ext == ".doc":
        return _rows_from_docx(_convert_doc(path))
    if ext == ".pdf":
        return _rows_from_pdf(path)
    raise ValueError("只支持 .docx / .doc / .pdf")


# --------------------------------------------------------------------------- #
# 解析
# --------------------------------------------------------------------------- #
def label_of(text: str):
    """判断一个单元格是不是"标签格"，返回字段名。"""
    if not text or len(text) > 40:
        return None
    parts = [p for p in re.split(r"[\/\n]", text) if p]
    cn = "".join("".join(CN_RE.findall(p)) for p in parts)   # 去掉英文/符号
    cn = cn.replace("＊", "").replace("：", "").replace(":", "")
    if not cn or len(cn) > 20:
        return None
    for keyword, field in LABEL_RULES:
        if keyword in cn:
            return field
    return None


def _check_value(text: str) -> str:
    """取 ☑ 后面的内容，例如 '☑型式检验  □委托检验' → '型式检验'。"""
    m = re.search(r"[☑■√]\s*([^□☑■√\n]{1,30})", text)
    if m:
        return m.group(1).strip(" 　:：")
    return ""


def _standards(text: str):
    out = []
    for m in STD_TOKEN_RE.finditer(text or ""):
        token = _pretty_std(m.group(1))
        if token and token not in out:
            out.append(token)
    return out


def _pretty_std(token: str) -> str:
    """'JB/T10216-2025' → 'JB/T 10216-2025'（报告里统一这么写）。"""
    token = re.sub(r"\s+", "", (token or "").replace("—", "-")).upper()
    m = re.match(r"(JB|GB|NB|YB|JG|CJ|DL|HG|ISO|IEC|EN)(/T)?(\d.*)$", token)
    if not m:
        return token
    prefix, t, rest = m.group(1), m.group(2) or "", m.group(3)
    return f"{prefix}{t} {rest}"


def _clean(value: str) -> str:
    """清掉委托书里表示"空"的占位符。"""
    value = (value or "").strip()
    if value in {"/", "／", "—", "-", "－", "无"}:
        return ""
    return value


def _split_two(text: str):
    """'邰家立/13851583675' → ('邰家立', '13851583675')"""
    parts = [p.strip() for p in re.split(r"[\/\n]", text) if p.strip()]
    if len(parts) >= 2:
        person = next((p for p in parts if re.search(r"[\u4e00-\u9fff]", p)), "")
        phone = next((p for p in parts if re.search(r"\d{7,}", p)), "")
        return person, phone
    if parts:
        only = parts[0]
        if re.search(r"\d{7,}", only) and not re.search(r"[\u4e00-\u9fff]", only):
            return "", only
        return only, ""
    return "", ""


def parse_entrust(path: str) -> dict:
    rows, lines = load_text_rows(path)
    fields = {k: "" for k in FIELD_LABELS}
    items = []
    warnings = []

    for cells in rows:
        # "其他约定或说明：……" 这种标签和值在同一格、又很长的行，单独处理
        for cell in cells:
            if cell.startswith("其他约定") or "其他约定或说明" in cell:
                body = re.split(r"[:：]", cell, maxsplit=1)
                if len(body) == 2 and not fields["remark"]:
                    fields["remark"] = _clean(body[1].strip())
        for idx, cell in enumerate(cells):
            field = label_of(cell)
            if not field:
                continue
            # 找同一行后面的第一个"非标签"单元格作为值
            value = ""
            for nxt in cells[idx + 1:]:
                if label_of(nxt) is None and nxt:
                    value = nxt
                    break
            if not value:
                value = cell       # 标签和值挤在同一格（如 ☑…）
            value = _clean(value)

            if field == "items":
                for nxt in cells[idx + 1:]:
                    if not nxt:
                        continue
                    if label_of(nxt) == "items":
                        continue
                    for part in re.split(r"[\n、,，;；]+", nxt):
                        part = part.strip(" 　")
                        if not part:
                            continue
                        if part.startswith("其它检测项目") or part.startswith("其他检测项目"):
                            part = re.sub(r"^其[它他]检测项目[:：]?", "", part).strip()
                            if not part:
                                continue
                        if part not in items:
                            items.append(part)
                continue

            if field == "contact_phone":
                person, phone = _split_two(value)
                if person and person != value:
                    fields["contact"] = fields["contact"] or person
                if phone:
                    fields["phone"] = fields["phone"] or phone
                elif person and not fields["contact"]:
                    fields["contact"] = person
                continue

            if field == "test_type":
                picked = _check_value(value) or value
                fields["test_type"] = fields["test_type"] or picked
                continue

            if field in ("test_basis", "judge_basis"):
                stds = _standards(value)
                text = "\n".join(stds) if stds else _check_value(value) or ""
                if text and not fields[field]:
                    fields[field] = text
                continue

            if field == "manufacturer":
                parts = [p.strip() for p in re.split(r"[\n/／]", value) if p.strip()]
                if parts:
                    fields["manufacturer"] = fields["manufacturer"] or parts[0]
                    if len(parts) > 1 and not fields["manufacturer_address"]:
                        fields["manufacturer_address"] = parts[1]
                continue

            if field == "applicant_address" and fields["applicant_address"]:
                continue
            if not fields.get(field):
                fields[field] = value

    # 委托方地址有时和生产单位地址挤在一格，做个兜底：地址为空但委托方有公司名
    if not fields["applicant_address"]:
        for cells in rows:
            for i, cell in enumerate(cells):
                if "地址" in cell and i + 1 < len(cells):
                    cand = cells[i + 1]
                    if re.search(r"[省市区县路街道号]", cand):
                        fields["applicant_address"] = cand
                        break
            if fields["applicant_address"]:
                break

    if fields["prod_date"]:
        fields["prod_date"] = _normalize_date(fields["prod_date"])

    fields["items"] = items

    missing = [FIELD_LABELS[k] for k in FIELD_LABELS
               if k != "items" and not fields.get(k)]
    if not items:
        missing.append(FIELD_LABELS["items"])
    if missing:
        warnings.append("以下字段未在委托书中找到，请在界面上手工填写：" + "、".join(missing))

    return {"fields": fields, "missing": missing, "warnings": warnings,
            "source": os.path.basename(path)}


def _normalize_date(text: str) -> str:
    text = text.strip()
    m = re.search(r"(\d{4})\s*[.\-/年]\s*(\d{1,2})\s*(?:[.\-/月]\s*(\d{1,2}))?", text)
    if not m:
        return text
    y, mo, d = m.group(1), int(m.group(2)), m.group(3)
    if d:
        return f"{y}-{mo:02d}-{int(d):02d}"
    return f"{y}-{mo:02d}"
