# 🩺 Symptom Checker Chatbot

A comprehensive web-based Symptom Checker Chatbot that uses fuzzy logic, natural language processing (NLP), and machine learning to help users assess potential medical conditions based on their symptoms. The application includes advanced features like voice input/output, multi-language support, wearable device integration, and appointment booking.

## 📋 Table of Contents

- [Project Overview](#project-overview)
- [Features](#features)
- [Technologies Used](#technologies-used)
- [Installation](#installation)
- [Usage](#usage)
- [Database Schema](#database-schema)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)
- [Disclaimer](#disclaimer)

## 🎯 Project Overview

The Symptom Checker Chatbot is a web application designed to assist users in identifying potential medical conditions based on their symptoms. It leverages soft computing techniques, including fuzzy logic and natural language processing (NLP), along with machine learning models, to interpret user input and provide recommendations. The chatbot aims to offer an intelligent, accessible, and user-friendly health support tool, potentially reducing unnecessary doctor visits and aiding in early diagnosis.

## ✨ Features

### Core Functionality

- **User Authentication**: Secure registration and login system with username, password, and email
- **Personalized Health Profile**: Users can register with age, gender, blood group, height, and weight, which are used for more accurate predictions
- **Symptom Analysis**: Interprets user-inputted symptoms using NLP and fuzzy logic for robust matching
- **Disease Prediction**: Utilizes a Machine Learning model (`RandomForestClassifier`) trained on `Disease_symptom_and_patient_profile_dataset.csv` for disease prediction
- **Conversational Flow**: The chatbot engages in a multi-turn conversation, asking for necessary profile details and symptom severity
- **Medicine Recommendations**: Provides static medicine recommendations for identified conditions
- **Comprehensive Prescription**: Generates detailed prescriptions including dosage, duration, precautions, side effects, contraindications, storage, and monitoring advice
- **Doctor-like Avatar**: A doctor avatar enhances the chatbot's visual interaction

### Phase 1 Features

1. **Symptom History Tracking**
   - Database table: `symptom_history`
   - Automatically saves symptoms with severity ratings
   - Viewable via the "📊 Symptoms" button in the header
   - Shows date, symptoms, severity, and predicted diseases

2. **Chat History**
   - Database table: `chat_history`
   - Records all user messages and bot responses
   - Accessible via the "📜 History" button in the header
   - Displays timestamps, user input, bot replies, identified symptoms, and predicted diseases

3. **Medication Reminders**
   - Database tables: `medications` and `medication_reminders`
   - Allows users to add medications with dosage, frequency, and reminder times
   - Manage and view all medications via the "💊 Medications" button
   - Reminders are stored and can be managed

4. **Export Prescription to PDF**
   - PDF generation using `reportlab`
   - Generates a professional medical format prescription
   - Includes patient information, symptoms, medications, and important disclaimers
   - Downloadable via the "📄 Export" button, named `prescription_username_timestamp.pdf`

5. **Symptom Severity Rating**
   - Integrated into the chat flow
   - The bot prompts the user to rate symptom severity (1-10) after symptoms are identified
   - Visual button interface for easy selection

### Phase 2 Features

1. **Voice Input/Output**
   - **Voice Input**: A microphone button (🎤) uses the Web Speech API for speech-to-text conversion, allowing users to speak their symptoms
   - **Voice Output**: A speaker button (🔊) toggles text-to-speech for bot responses, providing an auditory experience
   - **Visual Feedback**: Includes a recording indicator and active state for voice features
   - **Browser Support**: Optimized for modern browsers like Chrome, Edge, and Safari (WebKit)

2. **Multi-language Support**
   - **Language Selector**: A dropdown in the header allows users to select their preferred language (English, Spanish, French, Hindi, Chinese)
   - **Translation Dictionary**: Common chatbot phrases and responses are translated
   - **Language Persistence**: The selected language is saved to the user's profile and database
   - **Voice Output**: Text-to-speech adjusts to the selected language for accurate pronunciation

3. **Wearable Device Integration (Simulated)**
   - **Database Table**: `wearable_data` to store health metrics
   - **Manual Entry**: Users can manually input data like heart rate, blood pressure, steps, calories, and sleep hours
   - **Device Types**: Supports Manual Entry, Fitbit, Apple Watch, Garmin, Samsung Health, and Other
   - **Future Expansion**: Designed for future integration with actual fitness trackers
   - **UI**: Accessible via the "⌚ Wearable" button in the header

4. **Appointment Booking**
   - **Database Table**: `appointments` to store scheduled appointments
   - **Scheduling Interface**: Users can schedule doctor appointments directly through the chatbot
   - **Details**: Includes date, time, doctor name, reason for visit, and optional notes
   - **Status Tracking**: Tracks appointment status (scheduled, cancelled)
   - **UI**: Accessible via the "📅 Appointments" button in the header

## 🛠 Technologies Used

- **Backend**: Python Flask
- **Database**: SQLite3
- **Machine Learning**: scikit-learn (`RandomForestClassifier`, `LabelEncoder`, `train_test_split`)
- **Natural Language Processing**: FuzzyWuzzy (for fuzzy string matching)
- **Frontend**: HTML, CSS, JavaScript
- **PDF Generation**: ReportLab
- **Voice Recognition/Synthesis**: Web Speech API
- **Session Management**: Flask-Session

## 📦 Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)
- Modern web browser (Chrome, Edge, Safari recommended for voice features)

### Steps

1. **Clone the repository**:
   ```bash
   git clone https://github.com/shrisharan58/symptom-checker.git
   cd symptom-checker
   ```

2. **Create a virtual environment (recommended)**:
   ```bash
   python -m venv venv
   # On Windows
   .\venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   
   **Note**: If `python-Levenshtein` fails to install, you can remove it from `requirements.txt` as `fuzzywuzzy` can operate in a slower pure-Python mode without it.

4. **Place the dataset**:
   Ensure your `Disease_symptom_and_patient_profile_dataset.csv` file is in the root directory of the project.

5. **Run the Flask application**:
   ```bash
   python app.py
   ```

6. **Access the application**:
   Open your web browser and navigate to `http://127.0.0.1:5000/`

## 🚀 Usage

1. **Register/Login**: On the homepage, create a new account or log in with existing credentials. Provide your age, gender, blood group, height, and weight during registration.

2. **Chat with the Bot**: Once logged in, you will be directed to the chatbot interface.
   - Type your symptoms in the input box
   - Use the microphone button (🎤) for voice input
   - Toggle the speaker button (🔊) for voice output from the bot
   - The bot will guide you through the conversation, asking for more details like symptom severity

3. **Explore Features**:
   - **History (📜)**: View your past chat conversations
   - **Symptoms (📊)**: Review your symptom history with severity ratings
   - **Medications (💊)**: Manage your current medications and set reminders
   - **Export (📄)**: Download a PDF prescription of your latest diagnosis
   - **Wearable (⌚)**: Manually input health metrics (simulated)
   - **Appointments (📅)**: Schedule doctor appointments
   - **Language Selector**: Change the chatbot's language

## 🗄 Database Schema

The application uses an SQLite database (`users.db`) with the following tables:

### `users`
Stores user authentication and profile information.
- `id` (INTEGER PRIMARY KEY)
- `username` (TEXT UNIQUE)
- `password` (TEXT - SHA-256 hashed)
- `email` (TEXT)
- `age` (INTEGER)
- `blood_group` (TEXT)
- `gender` (TEXT)
- `height` (REAL)
- `weight` (REAL)
- `language` (TEXT, default 'en')

### `symptom_history`
Records user's reported symptoms and predictions.
- `id` (INTEGER PRIMARY KEY)
- `user_id` (INTEGER, FOREIGN KEY to `users.id`)
- `symptoms` (TEXT)
- `severity` (INTEGER)
- `date` (TEXT)
- `disease_predicted` (TEXT)

### `chat_history`
Stores the conversation flow between the user and the bot.
- `id` (INTEGER PRIMARY KEY)
- `user_id` (INTEGER, FOREIGN KEY to `users.id`)
- `user_message` (TEXT)
- `bot_response` (TEXT)
- `symptoms` (TEXT)
- `diseases` (TEXT)
- `timestamp` (TEXT)

### `medications`
Manages user's prescribed medications.
- `id` (INTEGER PRIMARY KEY)
- `user_id` (INTEGER, FOREIGN KEY to `users.id`)
- `medication_name` (TEXT)
- `dosage` (TEXT)
- `frequency` (TEXT)
- `start_date` (TEXT)
- `end_date` (TEXT)
- `reminder_time` (TEXT)
- `is_active` (INTEGER)

### `medication_reminders`
Stores specific reminder instances for medications.
- `id` (INTEGER PRIMARY KEY)
- `medication_id` (INTEGER, FOREIGN KEY to `medications.id`)
- `reminder_time` (TEXT)
- `last_reminded` (TEXT)
- `is_completed` (INTEGER)

### `wearable_data`
Stores simulated wearable health metrics.
- `id` (INTEGER PRIMARY KEY)
- `user_id` (INTEGER, FOREIGN KEY to `users.id`)
- `device_type` (TEXT)
- `heart_rate` (INTEGER)
- `steps` (INTEGER)
- `calories` (INTEGER)
- `sleep_hours` (REAL)
- `blood_pressure` (TEXT)
- `recorded_date` (TEXT)

### `appointments`
Stores scheduled doctor appointments.
- `id` (INTEGER PRIMARY KEY)
- `user_id` (INTEGER, FOREIGN KEY to `users.id`)
- `doctor_name` (TEXT)
- `appointment_date` (TEXT)
- `appointment_time` (TEXT)
- `reason` (TEXT)
- `status` (TEXT, default 'scheduled')
- `notes` (TEXT)
- `created_at` (TEXT)

## 🔌 API Endpoints

### Authentication
- `GET /` - Login/Registration page
- `POST /register` - User registration
- `POST /login` - User login
- `GET /logout` - User logout

### Chatbot
- `GET /chatbot` - Chatbot interface
- `POST /chat` - Process symptom messages and return predictions

### History & Data
- `GET /api/chat-history` - Retrieve user's chat history
- `GET /api/symptom-history` - Retrieve user's symptom history

### Medications
- `GET /api/medications` - Get all user medications
- `POST /api/medications` - Add new medication
- `GET /api/reminders` - Get medication reminders

### Export
- `GET /api/export-pdf` - Export latest prescription to PDF

### Language
- `POST /api/set-language` - Set user language preference

### Appointments
- `GET /api/appointments` - Get all appointments
- `POST /api/appointments` - Book new appointment
- `DELETE /api/appointments?id={id}` - Cancel appointment

### Wearable Data
- `GET /api/wearable-data` - Get wearable health metrics
- `POST /api/wearable-data` - Add wearable data entry

## 📁 Project Structure

```
.
├── app.py                                  # Flask backend application
├── templates/
│   ├── index.html                         # Login/Registration page
│   └── chatbot.html                       # Chatbot interface
├── requirements.txt                       # Python dependencies
├── README.md                              # Project documentation
├── Disease_symptom_and_patient_profile_dataset.csv  # Dataset
├── users.db                               # SQLite database (created automatically)
├── .gitignore                             # Git ignore file
└── prescription_*.pdf                     # Generated PDF prescriptions
```

## 🤝 Contributing

Contributions are welcome! Please feel free to fork the repository, create a new branch, and submit pull requests.

### Contribution Guidelines

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is open-source and available under the MIT License.

## ⚠️ Disclaimer

**CRITICAL: This chatbot is for informational purposes only and should NOT be used as a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of a qualified healthcare provider for any questions you may have regarding a medical condition. DO NOT self-medicate.**

The predictions and recommendations provided by this application are based on pattern matching and machine learning models trained on a limited dataset. They are not a replacement for professional medical evaluation, diagnosis, or treatment. Always consult a licensed healthcare professional for proper medical care.

## 👤 Author

**Shri Sharan**
- GitHub: [@shrisharan58](https://github.com/shrisharan58)
- Repository: [symptom-checker](https://github.com/shrisharan58/symptom-checker)

## 🙏 Acknowledgments

- Dataset: `Disease_symptom_and_patient_profile_dataset.csv`
- Flask community for the excellent framework
- All contributors and users of this project

---

**Made with ❤️ for better health awareness**
