@echo off
cd /d "%~dp0"
echo Starting Offline Study Assistant...
python -m streamlit run app.py
pause
