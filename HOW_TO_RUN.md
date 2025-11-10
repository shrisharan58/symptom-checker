# How to Run the Application

## Architecture Overview

This application uses a **monolithic Flask architecture** where:
- **Backend (Flask API)**: Handles authentication, symptom processing, and disease matching
- **Frontend (HTML/CSS/JavaScript)**: Served by Flask as templates
- **Both run together** in a single Flask server

## Quick Start

### Option 1: Using the Startup Script (Windows)
```bash
start_server.bat
```

### Option 2: Using PowerShell Script
```powershell
.\start_server.ps1
```

### Option 3: Direct Python Command
```bash
cd "c:\Users\Shri Sharan\Desktop\soft final review"
python app.py
```

## What Happens When You Run

1. **Backend Initializes**:
   - Loads the disease dataset (337 records)
   - Initializes the SQLite database for user management
   - Sets up Flask routes for API endpoints

2. **Frontend Served**:
   - Flask serves HTML templates from the `templates/` folder
   - Static assets (CSS, JavaScript) are embedded in HTML
   - No separate frontend server needed

3. **Server Starts**:
   - Backend API: `http://localhost:5000`
   - Frontend UI: `http://localhost:5000` (same URL)
   - Login page: `http://localhost:5000/`
   - Chatbot: `http://localhost:5000/chatbot`

## API Endpoints (Backend)

- `GET /` - Login/Registration page
- `POST /register` - User registration
- `POST /login` - User login
- `GET /logout` - User logout
- `GET /chatbot` - Chatbot interface
- `POST /chat` - Process symptom messages

## Frontend Pages

- `templates/index.html` - Login/Registration page
- `templates/chatbot.html` - Chatbot interface

## Verify It's Running

1. Open your browser
2. Navigate to: `http://localhost:5000`
3. You should see the login page
4. Register a new account and start using the chatbot

## Troubleshooting

### Port Already in Use
If port 5000 is busy, change it in `app.py`:
```python
app.run(debug=True, port=5001)  # Change to another port
```

### Server Not Starting
1. Check if Python is installed: `python --version`
2. Install dependencies: `pip install -r requirements.txt`
3. Verify dataset exists: `Disease_symptom_and_patient_profile_dataset.csv`

### Cannot Access in Browser
1. Make sure the server is running (check terminal output)
2. Try `http://127.0.0.1:5000` instead of `localhost`
3. Check firewall settings

## Current Status

Based on the terminal output, your server is **already running**:
- ✅ Server running on http://127.0.0.1:5000
- ✅ Dataset loaded (337 disease records)
- ✅ Debug mode enabled
- ✅ Ready to accept requests

Just open your browser and go to `http://localhost:5000`!

