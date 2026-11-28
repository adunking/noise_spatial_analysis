@echo off
chcp 65001 >nul
REM 用 data\ 下的默认数据运行一次，结果写入 outputs\
noise_analysis.exe
if errorlevel 1 (
    echo.
    echo [失败] 运行出错
    exit /b 1
)
echo.
echo 结果已写入 outputs\tables\
pause
