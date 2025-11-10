# Quick Start Guide

## 🚀 Getting Started in 3 Steps

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Run the Application
```bash
python app.py
```

### Step 3: Open in Browser
Navigate to: `http://localhost:5000`

## 📝 First Time Usage

1. **Register a new account**:
   - Click on the "Register" tab
   - Enter a username and password
   - Click "Register"

2. **Login**:
   - Enter your username and password
   - Click "Login"

3. **Start Chatting**:
   - Describe your symptoms in natural language
   - Example: "I have fever and cough"
   - The chatbot will analyze and provide recommendations

## 💡 Example Queries

- "I have fever and fatigue"
- "I'm experiencing cough and difficulty breathing"
- "I feel tired and have a high temperature"
- "I have a cough and I'm feeling weak"

## ⚠️ Important Notes

- This is for **informational purposes only**
- Always consult a healthcare professional for proper diagnosis
- The system recognizes: Fever, Cough, Fatigue, Difficulty Breathing

## 🔧 Troubleshooting

### Issue: Module not found
**Solution**: Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: Dataset not found
**Solution**: Ensure `Disease_symptom_and_patient_profile_dataset.csv` is in the project root directory

### Issue: Port already in use
**Solution**: Change the port in `app.py`:
```python
app.run(debug=True, port=5001)  # Change 5000 to another port
```

## 📞 Support

For issues or questions, please refer to the main README.md file.

