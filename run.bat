@echo off
title Gemini Multi-Bot Runner
cls

echo ======================================================
echo           DANG KHOI CHAY GEMINI MULTI-BOT
echo ======================================================

:: 1. Kiem tra va tao venv neu chua co
if not exist venv (
    echo [*] Dang tao moi truong ao venv...
    python -m venv venv
)

:: 2. Kich hoat venv
echo [*] Dang kich hoat VENV...
call venv\Scripts\activate

:: 3. Cai dat/Cap nhat thu vien
echo [*] Dang kiem tra thu vien (Requirement)...
pip install -r requirement.txt --quiet

:: 4. Chay ung dung
echo [*] Dang mo giao dien Bot...
echo ------------------------------------------------------
python main.py

pause