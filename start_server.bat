@echo off
echo ========================================
echo  Symptom Checker Chatbot - Server
echo ========================================
echo.
echo Starting Flask server...
echo Frontend and Backend will be available at:
echo   http://localhost:5000
echo.
echo Press CTRL+C to stop the server
echo.
cd /d "%~dp0"
python app.py
pause

