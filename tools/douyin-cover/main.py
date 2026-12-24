"""抖音封面生成器 —— 入口。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from core.paths import APP_NAME, ensure_dirs  # noqa: E402


def main() -> int:
    ensure_dirs()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)

    try:
        from ui.main_window import MainWindow
        win = MainWindow()
    except Exception as exc:  # 启动期异常给出可读提示，避免窗口一闪而过
        QMessageBox.critical(None, "启动失败", f"{type(exc).__name__}: {exc}")
        raise

    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())