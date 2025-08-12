@echo off
chcp 65001 >nul
echo Fabric Mod Forge 版本下载器 - 最终版
echo ======================================

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.7+
    pause
    exit /b 1
)

REM 安装依赖
echo 正在安装依赖包...
pip install -r requirements.txt

REM 运行下载器
echo.
echo 开始运行下载器...
python mod_downloader_optimized.py

echo.
echo 按任意键退出...
pause >nul 