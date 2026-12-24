@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 调试模式：出错信息会显示在这里 ===
python main.py
echo.
echo === 程序已退出，按任意键关闭 ===
pause >nul
