"""主窗口：左侧编辑、右侧实时预览。"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QImage, QPainter, QPen, QPixmap, QShortcut,
                           QKeySequence)
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QFileDialog, QFrame,
    QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QRadioButton, QScrollArea,
    QSizePolicy, QSlider, QTextEdit, QVBoxLayout, QWidget,
)

from core import ai_image, presets, sizes, title_extract, templates as tpl_mod
from core.fonts import DEFAULT_FONT_NAME, list_fonts, refresh as refresh_fonts
from core.paths import APP_NAME, BASE_DIR, OUTPUT_DIR, ensure_dirs
from core.renderer import CoverSpec, render, safe_filename, save

TITLE_COLORS = [
    (None, "跟随模板"),
    ("#FFFFFF", "白"), ("#FFD24A", "金"), ("#FF3B30", "红"),
    ("#4D9FFF", "蓝"), ("#111111", "黑"), ("#FF6FB5", "粉"),
]


def pil_to_pixmap(img: Image.Image) -> QPixmap:
    rgb = img.convert("RGB")
    data = rgb.tobytes("raw", "RGB")
    qimg = QImage(data, rgb.width, rgb.height, rgb.width * 3,
                  QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimg.copy())


def reveal(path: Path) -> None:
    """在资源管理器里定位并选中文件。"""
    try:
        subprocess.Popen(["explorer", "/select,", os.path.normpath(str(path))])
    except Exception:
        try:
            os.startfile(str(path.parent))  # type: ignore[attr-defined]
        except Exception:
            pass


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} · 1080×1920")
        # 按屏幕可用空间自适应，小屏笔记本上也不会超出边界
        avail = QApplication.primaryScreen().availableGeometry()
        win_w = max(960, min(1340, avail.width() - 60))
        win_h = max(660, min(900, avail.height() - 80))
        self.resize(win_w, win_h)
        self.setMinimumSize(960, 660)
        self.image_path: str | None = None
        self._pixmap_full: QPixmap | None = None
        self.current_template = "black_gold"
        self.current_size = sizes.DEFAULT_KEY

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(110)
        self._timer.timeout.connect(self.refresh_preview)

        self._build_ui()
        self._apply_style()
        self._bind()
        self._on_size_changed()
        self.refresh_preview()

    # ------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(14)

        # ---------- 左：编辑区 ----------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(452)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        panel = QWidget()
        scroll.setWidget(panel)
        left = QVBoxLayout(panel)
        left.setSpacing(12)
        left.setContentsMargins(0, 0, 6, 0)

        # 文案
        g_text = QGroupBox("文案")
        gt = QVBoxLayout(g_text)
        gt.setSpacing(6)

        gt.addWidget(QLabel("主标题（支持手动换行：回车或 ｜）"))
        self.title_edit = QTextEdit()
        self.title_edit.setPlaceholderText("例：这个行业｜正在悄悄换人")
        self.title_edit.setFixedHeight(76)
        gt.addWidget(self.title_edit)

        gt.addWidget(QLabel("副标题"))
        self.sub_edit = QLineEdit()
        self.sub_edit.setPlaceholderText("选填，例：3 个信号已经出现")
        gt.addWidget(self.sub_edit)

        gt.addWidget(QLabel("角标（选填，如 EP.01）"))
        self.corner_edit = QLineEdit()
        self.corner_edit.setPlaceholderText("选填")
        gt.addWidget(self.corner_edit)

        gt.addWidget(QLabel("长文案 → 自动提取短标题"))
        self.raw_edit = QPlainTextEdit()
        self.raw_edit.setFixedHeight(80)
        self.raw_edit.setPlaceholderText("把口播稿或笔记粘进来，点下面按钮自动压成封面标题")
        gt.addWidget(self.raw_edit)

        row = QHBoxLayout()
        self.btn_extract = QPushButton("提取短标题")
        self.btn_extract.setObjectName("ghost")
        row.addWidget(self.btn_extract)
        row.addStretch(1)
        gt.addLayout(row)
        left.addWidget(g_text)

        # 主图
        g_img = QGroupBox("主图")
        gi = QVBoxLayout(g_img)
        gi.setSpacing(6)
        row1 = QHBoxLayout()
        self.btn_pick = QPushButton("选择图片")
        self.btn_clear = QPushButton("清空")
        self.btn_clear.setObjectName("ghost")
        row1.addWidget(self.btn_pick, 2)
        row1.addWidget(self.btn_clear, 1)
        gi.addLayout(row1)
        self.img_label = QLabel("未选择图片（将使用纯色底）")
        self.img_label.setWordWrap(True)
        self.img_label.setObjectName("hint")
        gi.addWidget(self.img_label)

        self.radio_cover = QRadioButton("居中裁切（推荐）")
        self.radio_blur = QRadioButton("完整保留 + 背景模糊")
        self.radio_cover.setChecked(True)
        gi.addWidget(self.radio_cover)
        gi.addWidget(self.radio_blur)
        left.addWidget(g_img)

        # 版式
        g_style = QGroupBox("版式")
        gs = QVBoxLayout(g_style)
        gs.setSpacing(8)

        grid = QGridLayout()
        grid.setSpacing(6)
        self.tpl_group = QButtonGroup(self)
        for i, (key, t) in enumerate(tpl_mod.TEMPLATES.items()):
            b = QPushButton(t.name)
            b.setCheckable(True)
            b.setToolTip(t.desc)
            if key == self.current_template:
                b.setChecked(True)
            b.clicked.connect(lambda _=False, k=key: self._set_template(k))
            self.tpl_group.addButton(b)
            grid.addWidget(b, i // 3, i % 3)
        gs.addLayout(grid)
        self.tpl_desc = QLabel(tpl_mod.get(self.current_template).desc)
        self.tpl_desc.setObjectName("hint")
        self.tpl_desc.setWordWrap(True)
        gs.addWidget(self.tpl_desc)

        gs.addWidget(QLabel("文字位置"))
        rowv = QHBoxLayout()
        rowv.setSpacing(6)
        self.valign_group = QButtonGroup(self)
        self._valign_buttons: dict[str, QPushButton] = {}
        for vkey, vlabel, vtip in (
            ("top", "上", "文字压在画面上部，主体留在中下部"),
            ("center", "中", "文字居中，上下都留呼吸"),
            ("bottom", "下", "文字压在画面下部，最常用"),
        ):
            b = QPushButton(vlabel)
            b.setCheckable(True)
            b.setToolTip(vtip)
            self.valign_group.addButton(b)
            self._valign_buttons[vkey] = b
            rowv.addWidget(b)
            b.clicked.connect(self.schedule_preview)
        self._sync_valign(tpl_mod.get(self.current_template).title_valign)
        gs.addLayout(rowv)

        gs.addWidget(QLabel("字体"))
        rowf = QHBoxLayout()
        self.font_combo = QComboBox()
        self._reload_fonts()
        rowf.addWidget(self.font_combo, 1)
        self.btn_refresh_font = QPushButton("刷新")
        self.btn_refresh_font.setObjectName("ghost")
        self.btn_refresh_font.setFixedWidth(62)
        rowf.addWidget(self.btn_refresh_font)
        gs.addLayout(rowf)

        gs.addWidget(QLabel("主标题字号"))
        rows = QHBoxLayout()
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(60, 160)
        self.size_slider.setValue(100)
        self.size_val = QLabel("100%")
        self.size_val.setFixedWidth(46)
        self.size_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        rows.addWidget(self.size_slider, 1)
        rows.addWidget(self.size_val)
        gs.addLayout(rows)

        gs.addWidget(QLabel("主标题颜色"))
        rowc = QHBoxLayout()
        rowc.setSpacing(6)
        self.color_group = QButtonGroup(self)
        self.color_group.setExclusive(True)
        self._color_buttons = []
        for color, label in TITLE_COLORS:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setFixedHeight(30)
            b.setToolTip(label)
            if color is None:
                b.setChecked(True)
                b.setStyleSheet("QPushButton{color:#c9d1e0;}")
            else:
                b.setStyleSheet(
                    f"QPushButton{{background:{color};color:"
                    f"{'#111' if color in ('#FFFFFF', '#FFD24A') else '#fff'};"
                    f"border:1px solid #3a4152;border-radius:6px;}}"
                )
            b.setProperty("hexcolor", color or "")
            self.color_group.addButton(b)
            self._color_buttons.append(b)
            rowc.addWidget(b)
        gs.addLayout(rowc)
        left.addWidget(g_style)

        # 预设
        g_pre = QGroupBox("我的预设")
        gp = QVBoxLayout(g_pre)
        gp.setSpacing(6)
        rowp = QHBoxLayout()
        self.preset_combo = QComboBox()
        self.preset_combo.setPlaceholderText("选择已保存的预设")
        rowp.addWidget(self.preset_combo, 1)
        self.btn_apply_preset = QPushButton("套用")
        self.btn_apply_preset.setObjectName("ghost")
        rowp.addWidget(self.btn_apply_preset)
        gp.addLayout(rowp)
        rowp2 = QHBoxLayout()
        self.preset_name = QLineEdit()
        self.preset_name.setPlaceholderText("预设名，如：干货白顶")
        self.btn_save_preset = QPushButton("保存当前")
        self.btn_del_preset = QPushButton("删除")
        self.btn_del_preset.setObjectName("ghost")
        rowp2.addWidget(self.preset_name, 1)
        rowp2.addWidget(self.btn_save_preset)
        rowp2.addWidget(self.btn_del_preset)
        gp.addLayout(rowp2)
        left.addWidget(g_pre)
        self._reload_presets()

        left.addStretch(1)
        root.addWidget(scroll)

        # ---------- 右：预览 ----------
        right = QVBoxLayout()
        right.setSpacing(10)

        self.preview = QLabel("预览")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(400, 640)
        self.preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview.setObjectName("preview")
        right.addWidget(self.preview, 1)

        info = QHBoxLayout()
        self.status = QLabel("就绪")
        self.status.setObjectName("hint")
        info.addWidget(self.status, 1)
        self.chk_guide = QCheckBox("安全区参考线")
        self.chk_guide.setChecked(True)
        self.chk_guide.setToolTip("抖音主页作品列表只显示中间 3:4 区域，灰掉的部分在主页看不到")
        info.addWidget(self.chk_guide)
        right.addLayout(info)

        # 画布尺寸放在预览正下方：改完立刻能看出差别，不用来回找
        size_row = QHBoxLayout()
        size_row.setSpacing(8)
        size_lbl = QLabel("画布")
        size_lbl.setObjectName("hint")
        size_row.addWidget(size_lbl)
        self.size_combo = QComboBox()
        self.size_combo.setMinimumWidth(258)
        self.size_combo.setMaxVisibleItems(14)
        self._fill_size_combo()
        size_row.addWidget(self.size_combo)
        self.size_hint = QLabel("")
        self.size_hint.setObjectName("hint")
        # Ignored：文字太长时允许被压缩，不能反过来把窗口撑宽
        self.size_hint.setSizePolicy(QSizePolicy.Policy.Ignored,
                                     QSizePolicy.Policy.Preferred)
        size_row.addWidget(self.size_hint, 1)
        right.addLayout(size_row)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.btn_ai = QPushButton("AI 生图（未启用）")
        self.btn_ai.setObjectName("ghost")
        self.btn_ai.setEnabled(ai_image.is_ready())
        self.btn_open = QPushButton("打开输出文件夹")
        self.btn_open.setObjectName("ghost")
        self.btn_batch = QPushButton("批量生成")
        self.btn_export = QPushButton("导出封面 (Ctrl+S)")
        self.btn_export.setObjectName("primary")
        actions.addWidget(self.btn_ai)
        actions.addWidget(self.btn_open)
        actions.addStretch(1)
        actions.addWidget(self.btn_batch)
        actions.addWidget(self.btn_export)
        right.addLayout(actions)

        root.addLayout(right, 1)

    def _apply_style(self) -> None:
        self.setStyleSheet("""
        QWidget { background:#14161c; color:#e6e8ee;
                  font-family:"微软雅黑","Microsoft YaHei"; font-size:13px; }
        QGroupBox { border:1px solid #262a34; border-radius:9px;
                    margin-top:16px; padding:14px 12px 10px 12px; font-weight:600; }
        QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 6px; color:#8b93a7; }
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {
            background:#1b1e26; border:1px solid #2c3140; border-radius:6px;
            padding:6px 8px; selection-background-color:#2f7dff; }
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
            border:1px solid #3f6fd8; }
        QPushButton { background:#252a36; border:1px solid #333a4a; border-radius:6px;
                      padding:7px 12px; }
        QPushButton:hover { background:#2e3545; }
        QPushButton:pressed { background:#202532; }
        QPushButton:checked { background:#2f6ede; border-color:#3f8bff; font-weight:600; }
        QPushButton#primary { background:#2f7dff; border:none; font-weight:600; padding:9px 20px; }
        QPushButton#primary:hover { background:#4a8fff; }
        QPushButton#ghost { background:transparent; border:1px solid #333a4a; }
        QPushButton#ghost:hover { background:#222835; }
        QPushButton:disabled { color:#5a6273; background:#1a1d24; border-color:#262b36; }
        QRadioButton { padding:2px 0; }
        QSlider::groove:horizontal { height:4px; background:#2c3140; border-radius:2px; }
        QSlider::sub-page:horizontal { background:#2f7dff; border-radius:2px; }
        QSlider::handle:horizontal { width:14px; height:14px; margin:-6px 0;
                                     background:#4a8fff; border-radius:7px; }
        QLabel#hint { color:#7d8598; font-size:12px; }
        QLabel#preview { background:#0d0f14; border:1px solid #262a34; border-radius:10px; }
        QScrollArea { background:transparent; }
        QScrollBar:vertical { background:transparent; width:9px; margin:2px; }
        QScrollBar::handle:vertical { background:#333a4a; border-radius:4px; min-height:30px; }
        QScrollBar::add-line, QScrollBar::sub-line { height:0; }
        QComboBox QAbstractItemView { background:#1b1e26; border:1px solid #2c3140;
                                      selection-background-color:#2f7dff; }
        """)

    def _bind(self) -> None:
        self.title_edit.textChanged.connect(self.schedule_preview)
        self.sub_edit.textChanged.connect(self.schedule_preview)
        self.corner_edit.textChanged.connect(self.schedule_preview)
        self.radio_cover.toggled.connect(self.schedule_preview)
        self.font_combo.currentTextChanged.connect(self.schedule_preview)
        self.size_slider.valueChanged.connect(self._on_size)
        self.size_combo.currentIndexChanged.connect(self._on_size_changed)
        self.chk_guide.toggled.connect(lambda _: self._rescale_preview())
        for b in self._color_buttons:
            b.clicked.connect(self.schedule_preview)

        self.btn_pick.clicked.connect(self.pick_image)
        self.btn_clear.clicked.connect(self.clear_image)
        self.btn_extract.clicked.connect(self.extract_title)
        self.btn_export.clicked.connect(self.export_one)
        self.btn_open.clicked.connect(lambda: reveal(OUTPUT_DIR))
        self.btn_batch.clicked.connect(self.open_batch)
        self.btn_refresh_font.clicked.connect(self._on_refresh_font)
        self.btn_save_preset.clicked.connect(self.save_preset)
        self.btn_apply_preset.clicked.connect(self.apply_preset)
        self.btn_del_preset.clicked.connect(self.delete_preset)

        QShortcut(QKeySequence("Ctrl+S"), self, self.export_one)
        QShortcut(QKeySequence("Ctrl+B"), self, self.open_batch)

    # ------------------------------------------------------------ 小工具
    def _reload_fonts(self) -> None:
        try:
            names = list(list_fonts().keys())
        except Exception:
            names = [DEFAULT_FONT_NAME]
        self.font_combo.clear()
        self.font_combo.addItems(names)
        if DEFAULT_FONT_NAME in names:
            self.font_combo.setCurrentText(DEFAULT_FONT_NAME)

    def _reload_presets(self) -> None:
        current = self.preset_combo.currentText()
        self.preset_combo.clear()
        self.preset_combo.addItems(list(presets.list_presets().keys()))
        if current:
            self.preset_combo.setCurrentText(current)

    def _fill_size_combo(self) -> None:
        for _, items in sizes.groups():
            if self.size_combo.count():
                self.size_combo.insertSeparator(self.size_combo.count())
            for sz in items:
                self.size_combo.addItem(f"{sz.name}   {sz.w}×{sz.h}", sz.key)
                self.size_combo.setItemData(
                    self.size_combo.count() - 1, sz.note, Qt.ItemDataRole.ToolTipRole)
        for i in range(self.size_combo.count()):
            if self.size_combo.itemData(i) == sizes.DEFAULT_KEY:
                self.size_combo.setCurrentIndex(i)
                break

    def _on_size_changed(self, *_) -> None:
        key = self.size_combo.currentData()
        if not key:                    # 分隔线，忽略
            return
        self.current_size = key
        cv = sizes.canvas_for(key)
        self.size_hint.setText(sizes.get(key).note)
        self.setWindowTitle(f"{APP_NAME} · {cv.w}×{cv.h}")
        # 安全区参考线只对抖音 9:16 有意义（主页只显示中间 3:4）
        self.chk_guide.setEnabled(cv.has_safe_area)
        self.refresh_preview()

    def _on_size(self, v: int) -> None:
        self.size_val.setText(f"{v}%")
        self.schedule_preview()

    def _sync_valign(self, valign: str) -> None:
        """把模板默认位置同步到「上/中/下」按钮上。"""
        key = "top" if valign == "panel" else valign
        btn = self._valign_buttons.get(key)
        if btn:
            btn.setChecked(True)

    def _current_valign(self) -> str:
        for key, btn in self._valign_buttons.items():
            if btn.isChecked():
                return key
        return "bottom"

    def _set_template(self, key: str) -> None:
        self.current_template = key
        self.tpl_desc.setText(tpl_mod.get(key).desc)
        self._sync_valign(tpl_mod.get(key).title_valign)
        self.schedule_preview()

    def _on_refresh_font(self) -> None:
        refresh_fonts()
        self._reload_fonts()
        self.status.setText("字体已刷新")

    def schedule_preview(self) -> None:
        self._timer.start()

    def current_spec(self) -> CoverSpec:
        color = ""
        for b in self._color_buttons:
            if b.isChecked():
                color = b.property("hexcolor") or ""
                break
        return CoverSpec(
            title=self.title_edit.toPlainText(),
            subtitle=self.sub_edit.text(),
            corner=self.corner_edit.text(),
            image_path=self.image_path,
            fill_mode="cover" if self.radio_cover.isChecked() else "blur",
            template=self.current_template,
            font=self.font_combo.currentText() or DEFAULT_FONT_NAME,
            title_scale=self.size_slider.value() / 100.0,
            title_color=color or None,
            title_valign=self._current_valign(),
            size=self.current_size,
        )

    # ------------------------------------------------------------ 动作
    def refresh_preview(self) -> None:
        try:
            img = render(self.current_spec())
        except Exception as e:
            self.status.setText(f"渲染失败：{e}")
            return
        self._pixmap_full = pil_to_pixmap(img)
        self._rescale_preview()
        self.status.setText("预览已更新")

    def _rescale_preview(self) -> None:
        if self._pixmap_full is None:
            return
        cv = sizes.canvas_for(self.current_size)
        area = self.preview.size()
        w = max(120, area.width() - 16)
        h = max(200, area.height() - 16)
        # 用已渲染图的真实尺寸算比例，避免切尺寸瞬间和 current_size 不同步
        pw = self._pixmap_full.width() or cv.w
        ph_ = self._pixmap_full.height() or cv.h
        scale = min(w / pw, h / ph_)
        tw, th = max(1, int(pw * scale)), max(1, int(ph_ * scale))
        pm = self._pixmap_full.scaled(
            tw, th, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        if self.chk_guide.isChecked() and cv.has_safe_area:
            pm = self._draw_guides(pm, cv)
        self.preview.setPixmap(pm)

    @staticmethod
    def _draw_guides(pm: QPixmap, cv: sizes.Canvas) -> QPixmap:
        """标出抖音主页 3:4 可见区，上下裁掉的部分压暗。"""
        out = pm.copy()
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = out.width(), out.height()
        k = h / cv.h
        y1, y2 = cv.safe_top * k, cv.safe_bottom * k

        p.fillRect(QRectF(0, 0, w, y1), QColor(0, 0, 0, 120))
        p.fillRect(QRectF(0, y2, w, h - y2), QColor(0, 0, 0, 120))

        pen = QPen(QColor(0, 224, 158, 210), 1.4, Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.drawRect(QRectF(1, y1, w - 2, y2 - y1))

        p.setPen(QColor(0, 224, 158, 230))
        font = p.font()
        font.setPointSizeF(7.5)
        p.setFont(font)
        p.drawText(QRectF(0, y1 + 4, w, 20),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                   "主页可见区 3:4")
        p.end()
        return out

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._rescale_preview()

    def pick_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "选择主图", str(Path.home() / "Pictures"),
            "图片 (*.jpg *.jpeg *.png *.webp *.bmp)")
        if path:
            self.image_path = path
            self.img_label.setText(Path(path).name)
            self.refresh_preview()

    def clear_image(self) -> None:
        self.image_path = None
        self.img_label.setText("未选择图片（将使用纯色底）")
        self.refresh_preview()

    def extract_title(self) -> None:
        raw = self.raw_edit.toPlainText().strip()
        if not raw:
            self.status.setText("请先把长文案粘贴到输入框")
            return
        result = title_extract.extract(raw)
        if result["title"]:
            self.title_edit.setPlainText(result["title"])
        if result["subtitle"]:
            self.sub_edit.setText(result["subtitle"])
        self.status.setText(f"已提取：{result['title']}")

    def export_one(self) -> None:
        spec = self.current_spec()
        if not spec.title.strip() and not spec.image_path:
            QMessageBox.information(self, "提示", "至少填一个标题或选一张主图")
            return
        try:
            img = render(spec)
        except Exception as e:
            QMessageBox.warning(self, "渲染失败", str(e))
            return
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        default = OUTPUT_DIR / f"{safe_filename(spec.title, 'cover')}.jpg"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出封面", str(default), "JPEG 图片 (*.jpg);;PNG 图片 (*.png)")
        if not path:
            return
        try:
            out = save(img, path, dpi=sizes.get(spec.size).dpi)
        except Exception as e:
            QMessageBox.warning(self, "保存失败", str(e))
            return
        self.status.setText(f"已导出：{out.name}")
        reveal(out)

    def save_preset(self) -> None:
        name = self.preset_name.text().strip()
        if not name:
            QMessageBox.information(self, "提示", "先给预设起个名字")
            return
        spec = self.current_spec()
        color = ""
        for b in self._color_buttons:
            if b.isChecked():
                color = b.property("hexcolor") or ""
        try:
            presets.save_preset(name, {
                "template": self.current_template,
                "font": spec.font,
                "title_scale": spec.title_scale,
                "subtitle_scale": 1.0,
                "title_color": color or None,
                "subtitle_color": None,
                "fill_mode": spec.fill_mode,
                "title_valign": self._current_valign(),
                "size": self.current_size,
            })
        except Exception as e:
            QMessageBox.warning(self, "保存失败", str(e))
            return
        self._reload_presets()
        self.preset_combo.setCurrentText(name)
        self.status.setText(f"预设「{name}」已保存")

    def apply_preset(self) -> None:
        name = self.preset_combo.currentText()
        data = presets.list_presets().get(name)
        if not data:
            self.status.setText("请先选择一个预设")
            return
        key = data.get("template") or "black_gold"
        self.current_template = key
        for b in self.tpl_group.buttons():
            if b.text() == tpl_mod.get(key).name:
                b.setChecked(True)
        self.tpl_desc.setText(tpl_mod.get(key).desc)

        if data.get("font"):
            self.font_combo.setCurrentText(data["font"])
        if data.get("title_valign"):
            self._sync_valign(data["title_valign"])
        scale = data.get("title_scale") or 1.0
        self.size_slider.setValue(int(round(scale * 100)))

        color = data.get("title_color") or ""
        for b in self._color_buttons:
            b.setChecked((b.property("hexcolor") or "") == color)
        if data.get("fill_mode") == "blur":
            self.radio_blur.setChecked(True)
        else:
            self.radio_cover.setChecked(True)
        if data.get("size"):
            for i in range(self.size_combo.count()):
                if self.size_combo.itemData(i) == data["size"]:
                    self.size_combo.setCurrentIndex(i)
                    break
        self.status.setText(f"已套用预设「{name}」")
        self.refresh_preview()

    def delete_preset(self) -> None:
        name = self.preset_combo.currentText()
        if not name:
            return
        presets.delete_preset(name)
        self._reload_presets()
        self.status.setText(f"预设「{name}」已删除")

    def open_batch(self) -> None:
        from ui.batch_dialog import BatchDialog

        dlg = BatchDialog(self.current_spec(), self)
        if dlg.exec():
            self.status.setText(dlg.result_text)