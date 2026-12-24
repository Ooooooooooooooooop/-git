"""批量生成对话框：多行标题一次出图。"""
from __future__ import annotations

import subprocess
import os
import time
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout,
)

from core import sizes, title_extract
from core.paths import OUTPUT_DIR
from core.renderer import CoverSpec, render, safe_filename, save

IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


class BatchDialog(QDialog):
    def __init__(self, base_spec: CoverSpec, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("批量生成封面")
        self.resize(760, 660)
        self.base_spec = base_spec
        self.image_dir: Path | None = None
        self.result_text = ""
        self.last_outdir: Path | None = None

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        lay.addWidget(QLabel("每行一条标题。想指定副标题就写成：主标题 | 副标题"))
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(
            "这个行业正在悄悄换人\n"
            "3 个信号已经出现 | 看完别急着划走\n"
            "别再瞎忙了 | 效率差 10 倍的原因"
        )
        lay.addWidget(self.text, 1)

        row = QHBoxLayout()
        self.btn_dir = QPushButton("选择图片文件夹（可选）")
        self.dir_label = QLabel("未选择：全部用纯色底 / 模板底色")
        self.dir_label.setObjectName("hint")
        row.addWidget(self.btn_dir)
        row.addWidget(self.dir_label, 1)
        lay.addLayout(row)

        self.chk_auto = QCheckBox("自动把长句压成 8–14 字短标题")
        self.chk_auto.setChecked(True)
        lay.addWidget(self.chk_auto)

        self.chk_open = QCheckBox("生成完成后自动打开文件夹")
        self.chk_open.setChecked(True)
        lay.addWidget(self.chk_open)

        self.out_label = QLabel(
            f"尺寸 {sizes.get(base_spec.size).label}   ·   输出到：{OUTPUT_DIR}\\批量_时间戳\\")
        self.out_label.setObjectName("hint")
        self.out_label.setWordWrap(True)
        lay.addWidget(self.out_label)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        lay.addWidget(self.progress)

        btns = QHBoxLayout()
        btns.addStretch(1)
        self.btn_cancel = QPushButton("关闭")
        self.btn_run = QPushButton("开始生成")
        self.btn_run.setObjectName("primary")
        btns.addWidget(self.btn_cancel)
        btns.addWidget(self.btn_run)
        lay.addLayout(btns)

        self.btn_run.clicked.connect(self.run_batch)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_dir.clicked.connect(self.pick_dir)

        self.setStyleSheet(parent.styleSheet() if parent else "")

    def pick_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "选择主图文件夹",
                                             str(Path.home() / "Pictures"))
        if d:
            self.image_dir = Path(d)
            n = len([p for p in self.image_dir.iterdir()
                     if p.suffix.lower() in IMAGE_EXT])
            self.dir_label.setText(f"{self.image_dir}（{n} 张）")

    def _parse(self, line: str) -> tuple[str, str]:
        if "|" in line:
            a, b = line.split("|", 1)
            return a.strip(), b.strip()
        if self.chk_auto.isChecked():
            r = title_extract.extract(line)
            return r["title"] or line.strip(), r["subtitle"]
        return line.strip(), ""

    def run_batch(self) -> None:
        raw = [ln.strip() for ln in self.text.toPlainText().splitlines() if ln.strip()]
        if not raw:
            QMessageBox.information(self, "提示", "先粘贴至少一条标题")
            return

        images: list[Path] = []
        if self.image_dir and self.image_dir.exists():
            images = sorted([p for p in self.image_dir.iterdir()
                             if p.suffix.lower() in IMAGE_EXT])

        outdir = OUTPUT_DIR / time.strftime("批量_%Y%m%d_%H%M%S")
        outdir.mkdir(parents=True, exist_ok=True)
        self.last_outdir = outdir

        self.progress.setMaximum(len(raw))
        ok, failed = 0, 0
        for i, line in enumerate(raw):
            title, subtitle = self._parse(line)
            spec = replace(
                self.base_spec,
                title=title,
                subtitle=subtitle,
                image_path=str(images[i % len(images)]) if images else self.base_spec.image_path,
            )
            try:
                img = render(spec)
                name = f"{i + 1:02d}_{safe_filename(title, 'cover')}.jpg"
                save(img, outdir / name, dpi=sizes.get(spec.size).dpi)
                ok += 1
            except Exception:
                failed += 1
            self.progress.setValue(i + 1)
            self.progress.setFormat(f"{i + 1}/{len(raw)}")
            QApplication.processEvents()

        self.result_text = (f"批量完成：成功 {ok} 张"
                            + (f"，失败 {failed} 张" if failed else "")
                            + f" → {outdir.name}")
        self.out_label.setText(self.result_text)

        if self.chk_open.isChecked():
            try:
                subprocess.Popen(["explorer", os.path.normpath(str(outdir))])
            except Exception:
                pass

        if failed == 0:
            QMessageBox.information(self, "完成", self.result_text)
            self.accept()
        else:
            QMessageBox.warning(self, "部分失败",
                                self.result_text + "\n请检查标题或图片是否异常")