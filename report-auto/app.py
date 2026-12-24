"""app.py —— 本地 Web 界面（FastAPI）

启动：  python -m uvicorn app:app --port 8000
打开：  http://127.0.0.1:8000

接口：
  GET  /                      界面
  GET  /api/standards         扫描 config/standards/*.json（新增 json 自动出现）
  GET  /api/rows              取某标准 + 检验类别的默认项目行（顺序由配置决定）
  POST /api/parse             上传委托书 → 返回解析字段
  POST /api/generate          生成报告 → 返回下载地址
  GET  /api/download/{id}     下载
"""
from __future__ import annotations

import os
import re
import shutil
import uuid
from datetime import date

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import generator
import layout
import parser as entrust_parser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
ALLOWED_EXT = {".docx", ".doc", ".pdf"}

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = FastAPI(title="检验检测报告自动生成", version="1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# --------------------------------------------------------------------------- #
# 页面
# --------------------------------------------------------------------------- #
@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"), media_type="text/html")


@app.get("/api/standards")
def api_standards():
    return {"items": generator.list_standards()}


@app.get("/api/rows")
def api_rows(standard_id: str, test_type: str):
    try:
        cfg = generator.load_standard(standard_id)
        rows = generator.get_rows(cfg, test_type)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"rows": rows, "judge_basis": cfg.get("judge_basis", ""),
            "test_basis": "\n".join(cfg.get("test_basis", []))}


# --------------------------------------------------------------------------- #
# 解析委托书
# --------------------------------------------------------------------------- #
@app.post("/api/parse")
async def api_parse(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400,
                            detail="只支持 .docx / .doc / .pdf，请先另存为 .docx 再上传")

    saved = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(saved, "wb") as fh:
        shutil.copyfileobj(file.file, fh)

    try:
        result = entrust_parser.parse_entrust(saved)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"解析失败：{exc}") from exc

    fields = result["fields"]
    # 用"依据"去猜标准；猜中就把建议的检验类别一起带回去
    matched = generator.match_standard(fields.get("test_basis", "")) \
        or generator.match_standard(fields.get("judge_basis", ""))
    matched_cfg = None
    if matched:
        matched_cfg = generator.load_standard(matched)

    return {
        "source": result["source"],
        "fields": fields,
        "missing": result["missing"],
        "warnings": result["warnings"],
        "matched_standard": matched,
        "matched_types": list(matched_cfg["types"].keys()) if matched_cfg else [],
        "saved_as": os.path.basename(saved),
    }


# --------------------------------------------------------------------------- #
# 生成报告
# --------------------------------------------------------------------------- #
class FieldPayload(BaseModel):
    standard_id: str
    test_type: str
    fields: dict = {}
    rows: list | None = None


@app.post("/api/generate")
def api_generate(payload: FieldPayload):
    try:
        cfg = generator.load_standard(payload.standard_id)
        if payload.test_type not in cfg.get("types", {}):
            raise ValueError(f"该标准没有检验类别：{payload.test_type}")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # 界面会把所有占位符都送上来，空值不能覆盖配置里的默认值（结论、签发日期等）
    fields = {k: v for k, v in (payload.fields or {}).items() if str(v).strip() != ""}
    rows = payload.rows or None
    if rows:
        rows = [r for r in rows if str(r.get("item", "")).strip()]

    body = {
        "standard_id": payload.standard_id,
        "test_type": payload.test_type,
        "fields": fields,
        "rows": rows,
        "test_basis": fields.get("test_basis") or None,
        "sample_name": fields.get("sample_name") or None,
        "conclusion": fields.get("conclusion") or None,
    }

    client = re.sub(r"[\\/:*?\"<>|\s]+", "", fields.get("client", "") or "")[:20]
    stamp = date.today().strftime("%Y%m%d")
    filename = f"{client + '-' if client else ''}{cfg.get('standard', '报告')}"
    filename = re.sub(r"[\\/:*?\"<>|\s]+", "-", filename).strip("-")
    filename = f"{filename}-{payload.test_type}-{stamp}.docx"

    file_id = uuid.uuid4().hex
    out_path = os.path.join(OUTPUT_DIR, f"{file_id}.docx")
    try:
        info = layout.generate(body, out_path)     # 含分页装箱 + 行高拉伸 + 复核
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"生成失败：{exc}") from exc

    return {
        "file_id": file_id,
        "filename": filename,
        "download_url": f"/api/download/{file_id}",
        "rows": info["rows"],
        "unfilled_placeholders": info["unfilled_placeholders"],
        "layout": info.get("layout"),
        "page_info": info.get("page_info", []),
        "check": info.get("check", {}),
        "warnings": info.get("warnings", []),
    }


@app.get("/api/download/{file_id}")
def api_download(file_id: str):
    if not re.fullmatch(r"[0-9a-f]{32}", file_id):
        raise HTTPException(status_code=400, detail="文件标识不正确")
    path = os.path.join(OUTPUT_DIR, f"{file_id}.docx")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件不存在或已被清理，请重新生成")
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"检验检测报告-{file_id[:6]}.docx",
    )


@app.exception_handler(HTTPException)
def _http_error(request, exc: HTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
