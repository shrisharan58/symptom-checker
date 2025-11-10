# Application Status

## ✅ Server is Running!

Your Symptom Checker Chatbot is **currently running** and serving both frontend and backend.

### Access the Application

**Open your web browser and navigate to:**
```
http://localhost:5000
```
or
```
http://127.0.0.1:5000
```

### What's Running

1. **Backend (Flask API)**
   - Port: 5000
   - Status: ✅ Running
   - Endpoints: /, /register, /login, /chatbot, /chat

2. **Frontend (HTML/CSS/JavaScript)**
   - Served by: Flask (same server)
   - Pages: Login/Registration, Chatbot Interface
   - Status: ✅ Available

### Architecture

This is a **monolithic Flask application** where:
- Flask serves both the frontend templates and backend API
- No separate frontend server needed
- Everything runs on port 5000

### Next Steps

1. **Open Browser**: Go to `http://localhost:5000`
2. **Register**: Create a new account
3. **Login**: Use your credentials
4. **Use Chatbot**: Describe your symptoms

### Example Queries

- "I have fever and cough"
- "I'm experiencing fatigue and difficulty breathing"
- "I feel tired and have a high temperature"

### Stop the Server

Press `CTRL+C` in the terminal where the server is running.

### Restart the Server

If you need to restart:
```bash
cd "c:\Users\Shri Sharan\Desktop\soft final review"
python app.py
```

Or use the startup script:
```bash
start_server.bat
```

---

**Note**: The server is already running based on:
- Active session files in `flask_session/`
- Database file `users.db` exists
- Terminal output showing server activity

Just open your browser and start using the application!

