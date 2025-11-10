Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Symptom Checker Chatbot - Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Starting Flask server..." -ForegroundColor Green
Write-Host "Frontend and Backend will be available at:" -ForegroundColor Yellow
Write-Host "  http://localhost:5000" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press CTRL+C to stop the server" -ForegroundColor Gray
Write-Host ""

# Change to script directory
Set-Location $PSScriptRoot

# Run the Flask application
python app.py

