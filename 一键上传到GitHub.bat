@echo off
chcp 936 >nul
setlocal
cd /d "%~dp0"

REM 优先使用本机 Git for Windows（自带登录管理器），避免用到其他便携版
if exist "E:\git\Git\cmd" set "PATH=E:\git\Git\cmd;%PATH%"

echo ================================================
echo   一键上传到 GitHub  （仓库名 noise_spatial_analysis）
echo ================================================
echo.

set /p GHUSER=请输入你的 GitHub 用户名（浏览器地址栏 github.com/ 后面那串）: 
if "%GHUSER%"=="" (
  echo 用户名为空，已退出
  pause
  exit /b 1
)

git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 (
  echo [错误] 当前目录不是 git 仓库：%CD%
  pause & exit /b 1
)

echo.
echo [1/5] 提交本地改动 ...
git add -A
git commit -m "docs: 更新实验报告" 
if errorlevel 1 echo    （没有需要提交的改动，跳过）

echo.
echo [2/5] 设置远程仓库地址 ...
git remote remove origin >nul 2>&1
git remote add origin https://github.com/%GHUSER%/noise_spatial_analysis.git
git remote -v

echo.
echo [3/5] 主分支重命名为 main ...
git branch -M main

echo.
echo [4/5] 推送到 GitHub（会弹出登录窗口，点 Sign in with your browser） ...
git push -u origin main
if errorlevel 1 (
  echo.
  echo [失败] 请把上面的红色报错截图发给助手。
  echo        常见原因：仓库还没在网页上创建、用户名写错、未登录。
  pause & exit /b 1
)

echo.
echo [5/5] 完成。
echo 打开查看： https://github.com/%GHUSER%/noise_spatial_analysis
pause
