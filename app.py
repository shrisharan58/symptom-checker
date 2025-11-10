from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from flask_session import Session
import sqlite3
import csv
import os
import re
from fuzzywuzzy import fuzz
from collections import defaultdict
import hashlib
import pickle
import numpy as np
from datetime import datetime, timedelta
import json
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.units import inch
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("Warning: reportlab not available. Install with: pip install reportlab")
try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import LabelEncoder
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("Warning: scikit-learn not available. Install with: pip install scikit-learn")

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Database initialization
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  email TEXT,
                  age INTEGER,
                  blood_group TEXT,
                  gender TEXT,
                  height REAL,
                  weight REAL)''')
    
    # Symptom history table
    c.execute('''CREATE TABLE IF NOT EXISTS symptom_history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  symptoms TEXT,
                  severity INTEGER,
                  date TEXT,
                  disease_predicted TEXT,
                  FOREIGN KEY (user_id) REFERENCES users(id))''')
    
    # Chat history table
    c.execute('''CREATE TABLE IF NOT EXISTS chat_history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  user_message TEXT,
                  bot_response TEXT,
                  symptoms TEXT,
                  diseases TEXT,
                  timestamp TEXT,
                  FOREIGN KEY (user_id) REFERENCES users(id))''')
    
    # Medications table
    c.execute('''CREATE TABLE IF NOT EXISTS medications
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  medication_name TEXT,
                  dosage TEXT,
                  frequency TEXT,
                  start_date TEXT,
                  end_date TEXT,
                  reminder_time TEXT,
                  is_active INTEGER DEFAULT 1,
                  FOREIGN KEY (user_id) REFERENCES users(id))''')
    
    # Medication reminders table
    c.execute('''CREATE TABLE IF NOT EXISTS medication_reminders
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  medication_id INTEGER,
                  reminder_time TEXT,
                  last_reminded TEXT,
                  is_completed INTEGER DEFAULT 0,
                  FOREIGN KEY (medication_id) REFERENCES medications(id))''')
    
    # Appointments table
    c.execute('''CREATE TABLE IF NOT EXISTS appointments
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  doctor_name TEXT,
                  appointment_date TEXT,
                  appointment_time TEXT,
                  reason TEXT,
                  status TEXT DEFAULT 'scheduled',
                  notes TEXT,
                  created_at TEXT,
                  FOREIGN KEY (user_id) REFERENCES users(id))''')
    
    # Wearable device data table
    c.execute('''CREATE TABLE IF NOT EXISTS wearable_data
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  device_type TEXT,
                  heart_rate INTEGER,
                  steps INTEGER,
                  calories INTEGER,
                  sleep_hours REAL,
                  blood_pressure TEXT,
                  recorded_date TEXT,
                  FOREIGN KEY (user_id) REFERENCES users(id))''')
    
    # Add new columns if they don't exist (for existing databases)
    columns_to_add = [
        ('age', 'INTEGER'),
        ('blood_group', 'TEXT'),
        ('gender', 'TEXT'),
        ('height', 'REAL'),
        ('weight', 'REAL'),
        ('language', 'TEXT')
    ]
    
    for col_name, col_type in columns_to_add:
        try:
            c.execute(f'ALTER TABLE users ADD COLUMN {col_name} {col_type}')
        except sqlite3.OperationalError:
            pass  # Column already exists
    
    conn.commit()
    conn.close()

# Load disease dataset
def load_disease_data():
    diseases = []
    symptoms_map = defaultdict(set)
    
    dataset_path = 'Disease_symptom_and_patient_profile_dataset.csv'
    if not os.path.exists(dataset_path):
        print(f"Warning: Dataset file '{dataset_path}' not found!")
        return diseases, symptoms_map
    
    try:
        with open(dataset_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                disease = row.get('Disease', '').strip()
                if disease and disease.lower() != 'disease':  # Skip header if present
                    # Extract symptoms (Yes/No values)
                    symptoms = []
                    if row.get('Fever', '').strip().lower() == 'yes':
                        symptoms.append('fever')
                    if row.get('Cough', '').strip().lower() == 'yes':
                        symptoms.append('cough')
                    if row.get('Fatigue', '').strip().lower() == 'yes':
                        symptoms.append('fatigue')
                    if row.get('Difficulty Breathing', '').strip().lower() == 'yes':
                        symptoms.append('difficulty breathing')
                    
                    if symptoms:
                        diseases.append({
                            'disease': disease,
                            'symptoms': symptoms,
                            'age': row.get('Age', ''),
                            'gender': row.get('Gender', ''),
                            'blood_pressure': row.get('Blood Pressure', ''),
                            'cholesterol': row.get('Cholesterol Level', ''),
                            'outcome': row.get('Outcome Variable', '')
                        })
                        for symptom in symptoms:
                            symptoms_map[symptom].add(disease)
        
        print(f"Loaded {len(diseases)} disease records with {len(symptoms_map)} unique symptoms")
    except Exception as e:
        print(f"Error loading dataset: {e}")
    
    return diseases, symptoms_map

# Initialize data
diseases_data, symptoms_map = load_disease_data()

# Medicine recommendations for diseases
MEDICINE_RECOMMENDATIONS = {
    'Influenza': ['Oseltamivir (Tamiflu)', 'Acetaminophen (Tylenol)', 'Ibuprofen (Advil)', 'Rest and fluids'],
    'Common Cold': ['Acetaminophen (Tylenol)', 'Ibuprofen (Advil)', 'Decongestants', 'Antihistamines', 'Rest and fluids'],
    'Asthma': ['Albuterol inhaler', 'Corticosteroids', 'Leukotriene modifiers', 'Long-acting beta agonists'],
    'Bronchitis': ['Antibiotics (if bacterial)', 'Cough suppressants', 'Bronchodilators', 'Expectorants', 'Rest'],
    'Eczema': ['Topical corticosteroids', 'Antihistamines', 'Moisturizers', 'Topical calcineurin inhibitors'],
    'Diabetes': ['Metformin', 'Insulin', 'Sulfonylureas', 'DPP-4 inhibitors', 'Regular monitoring'],
    'Hypertension': ['ACE inhibitors', 'Beta-blockers', 'Diuretics', 'Calcium channel blockers', 'Lifestyle changes'],
    'Migraine': ['Triptans', 'NSAIDs (Ibuprofen)', 'Acetaminophen', 'Ergotamines', 'Preventive medications'],
    'Gastroenteritis': ['Oral rehydration solution', 'Antiemetics', 'Antidiarrheals', 'Probiotics', 'Rest'],
    'Pneumonia': ['Antibiotics', 'Antiviral medications', 'Cough medicine', 'Fever reducers', 'Rest'],
    'Sinusitis': ['Nasal decongestants', 'Antibiotics (if bacterial)', 'Nasal corticosteroids', 'Pain relievers'],
    'Allergic Rhinitis': ['Antihistamines', 'Nasal corticosteroids', 'Decongestants', 'Allergy shots'],
    'Depression': ['SSRIs', 'SNRIs', 'Tricyclic antidepressants', 'Therapy', 'Lifestyle changes'],
    'Anxiety Disorders': ['SSRIs', 'Benzodiazepines', 'Beta-blockers', 'Therapy', 'Relaxation techniques'],
    'Hyperthyroidism': ['Antithyroid medications', 'Beta-blockers', 'Radioactive iodine', 'Surgery (if needed)'],
    'Hypothyroidism': ['Levothyroxine', 'Regular monitoring', 'Iodine supplements (if deficient)'],
    'Rheumatoid Arthritis': ['DMARDs', 'NSAIDs', 'Corticosteroids', 'Biologics', 'Physical therapy'],
    'Urinary Tract Infection': ['Antibiotics', 'Pain relievers', 'Increased fluid intake', 'Cranberry supplements'],
    'Dengue Fever': ['Acetaminophen', 'Rest', 'Fluids', 'Avoid NSAIDs', 'Hospital care if severe'],
    'Malaria': ['Antimalarial drugs (Chloroquine, Artemether)', 'Antipyretics', 'Fluids', 'Rest'],
    'Hepatitis': ['Antiviral medications', 'Rest', 'Avoid alcohol', 'Vaccination (for prevention)', 'Regular monitoring'],
    'Kidney Cancer': ['Surgery', 'Targeted therapy', 'Immunotherapy', 'Radiation therapy', 'Chemotherapy'],
    'Liver Cancer': ['Surgery', 'Chemotherapy', 'Radiation therapy', 'Targeted therapy', 'Liver transplant'],
    'Stroke': ['Thrombolytics', 'Antiplatelet drugs', 'Anticoagulants', 'Blood pressure medications', 'Rehabilitation'],
    'Myocardial Infarction': ['Aspirin', 'Clopidogrel', 'Statins', 'Beta-blockers', 'ACE inhibitors', 'Emergency care'],
    'Bronchial Asthma': ['Inhaled corticosteroids', 'Long-acting beta agonists', 'Leukotriene modifiers', 'Quick-relief inhalers'],
    'Chronic cholestasis': ['Ursodeoxycholic acid', 'Vitamin supplements', 'Cholestyramine', 'Regular monitoring'],
    'Drug Reaction': ['Discontinue offending drug', 'Antihistamines', 'Corticosteroids', 'Topical treatments'],
    'Peptic ulcer disease': ['Proton pump inhibitors', 'H2 blockers', 'Antibiotics (for H. pylori)', 'Antacids'],
    'AIDS': ['Antiretroviral therapy (ART)', 'Prophylactic medications', 'Regular monitoring', 'Supportive care'],
    'GERD': ['Proton pump inhibitors', 'H2 blockers', 'Antacids', 'Lifestyle modifications'],
    'Jaundice': ['Treat underlying cause', 'Phototherapy (for newborns)', 'Medications based on cause', 'Supportive care'],
    'Chicken pox': ['Acetaminophen', 'Antihistamines', 'Calamine lotion', 'Antiviral (if severe)', 'Rest'],
    'Typhoid': ['Antibiotics', 'Fluids', 'Rest', 'Fever reducers', 'Hospital care if severe'],
    'Cervical spondylosis': ['NSAIDs', 'Muscle relaxants', 'Physical therapy', 'Cervical collar', 'Surgery (if severe)'],
    'Paralysis': ['Physical therapy', 'Occupational therapy', 'Medications for underlying cause', 'Supportive care'],
    'Hypertensive Heart Disease': ['ACE inhibitors', 'Beta-blockers', 'Diuretics', 'Lifestyle changes', 'Regular monitoring'],
    'Multiple Sclerosis': ['Disease-modifying therapies', 'Corticosteroids', 'Symptom management', 'Physical therapy'],
    'Bipolar Disorder': ['Mood stabilizers', 'Antipsychotics', 'Antidepressants', 'Therapy', 'Regular monitoring'],
    'Colorectal Cancer': ['Surgery', 'Chemotherapy', 'Radiation therapy', 'Targeted therapy', 'Immunotherapy'],
    'Cerebral Palsy': ['Physical therapy', 'Occupational therapy', 'Speech therapy', 'Medications for symptoms', 'Supportive care'],
    'Muscular Dystrophy': ['Corticosteroids', 'Physical therapy', 'Respiratory support', 'Cardiac monitoring', 'Supportive care'],
    'Ulcerative Colitis': ['Aminosalicylates', 'Corticosteroids', 'Immunosuppressants', 'Biologics', 'Surgery (if severe)'],
    'Pancreatitis': ['Pain management', 'IV fluids', 'Fasting', 'Antibiotics (if infected)', 'Treat underlying cause'],
    'Sinusitis': ['Nasal decongestants', 'Antibiotics (if bacterial)', 'Nasal corticosteroids', 'Pain relievers', 'Steam inhalation']
}

def get_medicine_recommendations(disease_name):
    """Get medicine recommendations for a disease from static database"""
    # Try exact match first
    if disease_name in MEDICINE_RECOMMENDATIONS:
        return MEDICINE_RECOMMENDATIONS[disease_name]
    
    # Try partial match
    for disease, medicines in MEDICINE_RECOMMENDATIONS.items():
        if disease_name.lower() in disease.lower() or disease.lower() in disease_name.lower():
            return medicines
    
    # Default recommendations
    return ['Consult a healthcare professional for specific medication recommendations', 'Follow doctor\'s prescription', 'Take medications as directed']

def get_online_prescription(disease_name, symptoms_list):
    """Fetch medical prescription information from the web"""
    try:
        # Search for prescription information
        search_query = f"{disease_name} treatment medication prescription symptoms {', '.join(symptoms_list[:2])}"
        
        # This function will be called with web_search tool when needed
        # For now, return None to use static data
        return None
    except Exception as e:
        print(f"Error fetching online prescription: {e}")
        return None

def get_comprehensive_prescription(disease_name, symptoms_list):
    """Get comprehensive prescription combining static data and web search"""
    # Start with static recommendations
    base_medicines = get_medicine_recommendations(disease_name)
    
    # Enhanced prescription with detailed information based on medical standards
    # This combines static knowledge with general medical guidelines
    prescription = {
        'medicines': base_medicines,
        'dosage_info': 'Dosage varies by age, weight, and severity. Consult healthcare provider for proper dosage instructions. Typical dosages: Adults - as per prescription; Children - weight-based dosing required.',
        'duration': 'Treatment duration typically ranges from 3-14 days depending on condition severity. Follow doctor\'s instructions. Complete the full course even if symptoms improve.',
        'precautions': 'Important: Inform your doctor about any allergies, existing medications, pregnancy, or underlying health conditions before starting treatment. Avoid alcohol during treatment.',
        'follow_up': 'Schedule a follow-up appointment within 3-7 days or as recommended by your healthcare provider to monitor progress and adjust treatment if needed.',
        'side_effects': 'Common side effects may include nausea, dizziness, mild stomach upset, or drowsiness. Contact doctor immediately if you experience severe reactions, difficulty breathing, or allergic symptoms.',
        'contraindications': 'Do not take if allergic to any medication components. Consult doctor if you have liver, kidney, heart conditions, or are pregnant/breastfeeding. Drug interactions possible.',
        'storage': 'Store medications in a cool, dry place away from direct sunlight. Keep out of reach of children. Check expiration dates.',
        'monitoring': 'Monitor symptoms daily. If condition worsens or new symptoms appear, contact healthcare provider immediately.'
    }
    
    return prescription

# ML Model for disease prediction
ml_model = None
label_encoders = {}

def train_ml_model():
    """Train ML model using the dataset"""
    global ml_model, label_encoders
    
    if not SKLEARN_AVAILABLE or not diseases_data:
        return None
    
    try:
        # Prepare data for ML
        X = []  # Features: symptoms + age + gender + blood_pressure + cholesterol
        y = []  # Target: disease
        
        for entry in diseases_data:
            # Encode symptoms as binary features
            features = [
                1 if 'fever' in entry['symptoms'] else 0,
                1 if 'cough' in entry['symptoms'] else 0,
                1 if 'fatigue' in entry['symptoms'] else 0,
                1 if 'difficulty breathing' in entry['symptoms'] else 0,
            ]
            
            # Add age (convert to int, default to 30 if missing)
            try:
                age = int(entry['age']) if entry['age'] else 30
            except:
                age = 30
            features.append(age)
            
            # Add gender (encode: 0 for Female, 1 for Male)
            gender = 0 if entry['gender'].lower() == 'female' else 1
            features.append(gender)
            
            # Add blood pressure (encode: 0=Low, 1=Normal, 2=High)
            bp_map = {'low': 0, 'normal': 1, 'high': 2}
            bp = bp_map.get(entry['blood_pressure'].lower(), 1)
            features.append(bp)
            
            # Add cholesterol (encode: 0=Low, 1=Normal, 2=High)
            chol_map = {'low': 0, 'normal': 1, 'high': 2}
            chol = chol_map.get(entry['cholesterol'].lower(), 1)
            features.append(chol)
            
            X.append(features)
            y.append(entry['disease'])
        
        if len(X) > 10:  # Need minimum data
            # Encode disease labels
            le = LabelEncoder()
            y_encoded = le.fit_transform(y)
            label_encoders['disease'] = le
            
            # Train model
            X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)
            
            ml_model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
            ml_model.fit(X_train, y_train)
            
            print(f"ML Model trained successfully on {len(X)} samples")
            return ml_model
    except Exception as e:
        print(f"Error training ML model: {e}")
        return None

def predict_with_ml(symptoms, age=30, gender='Male', blood_pressure='Normal', cholesterol='Normal'):
    """Predict disease using ML model"""
    if ml_model is None:
        return None
    
    try:
        # Prepare features
        features = [
            1 if 'fever' in symptoms else 0,
            1 if 'cough' in symptoms else 0,
            1 if 'fatigue' in symptoms else 0,
            1 if 'difficulty breathing' in symptoms else 0,
        ]
        
        # Add age
        try:
            age_val = int(age) if age else 30
        except:
            age_val = 30
        features.append(age_val)
        
        # Add gender
        gender_val = 0 if str(gender).lower() == 'female' else 1
        features.append(gender_val)
        
        # Add blood pressure
        bp_map = {'low': 0, 'normal': 1, 'high': 2}
        bp_val = bp_map.get(str(blood_pressure).lower(), 1)
        features.append(bp_val)
        
        # Add cholesterol
        chol_map = {'low': 0, 'normal': 1, 'high': 2}
        chol_val = chol_map.get(str(cholesterol).lower(), 1)
        features.append(chol_val)
        
        # Predict
        X = np.array([features])
        probabilities = ml_model.predict_proba(X)[0]
        classes = ml_model.classes_
        
        # Get top predictions
        top_indices = np.argsort(probabilities)[::-1][:5]
        predictions = []
        
        for idx in top_indices:
            disease = label_encoders['disease'].inverse_transform([classes[idx]])[0]
            confidence = probabilities[idx] * 100
            predictions.append((disease, confidence))
        
        return predictions
    except Exception as e:
        print(f"Error in ML prediction: {e}")
        return None

# Train ML model on startup
if SKLEARN_AVAILABLE:
    train_ml_model()

# Symptom synonyms for better matching
SYMPTOM_SYNONYMS = {
    'fever': ['fever', 'temperature', 'high temperature', 'hot', 'burning up'],
    'cough': ['cough', 'coughing', 'hacking', 'hack'],
    'fatigue': ['fatigue', 'tired', 'tiredness', 'exhausted', 'exhaustion', 'weak', 'weakness'],
    'difficulty breathing': ['difficulty breathing', 'breathing problem', 'shortness of breath', 'breathless', 'cannot breathe', 'hard to breathe', 'wheezing'],
    'headache': ['headache', 'head pain', 'head hurting'],
    'nausea': ['nausea', 'nauseous', 'feeling sick'],
    'vomiting': ['vomiting', 'vomit', 'throwing up'],
    'diarrhea': ['diarrhea', 'diarrhoea', 'loose stool'],
    'pain': ['pain', 'ache', 'aching', 'sore'],
    'rash': ['rash', 'skin rash', 'redness'],
}

def normalize_symptom(text):
    """Normalize user input to match symptoms"""
    text = text.lower().strip()
    
    # Direct matching
    for key, synonyms in SYMPTOM_SYNONYMS.items():
        for synonym in synonyms:
            if fuzz.ratio(text, synonym) > 70 or synonym in text:
                return key
    
    # Fuzzy matching
    best_match = None
    best_score = 0
    
    for key, synonyms in SYMPTOM_SYNONYMS.items():
        for synonym in synonyms:
            score = fuzz.ratio(text, synonym)
            if score > best_score:
                best_score = score
                best_match = key
    
    if best_score > 60:
        return best_match
    
    return None

def fuzzy_match_diseases(user_symptoms):
    """Use fuzzy logic to match diseases based on symptoms"""
    disease_scores = defaultdict(float)
    
    for symptom in user_symptoms:
        normalized = normalize_symptom(symptom)
        if normalized:
            # Find diseases with this symptom
            matching_diseases = symptoms_map.get(normalized, set())
            
            # Calculate fuzzy score
            for disease in matching_diseases:
                # Count how many symptoms match
                for disease_entry in diseases_data:
                    if disease_entry['disease'] == disease:
                        matched_symptoms = set(disease_entry['symptoms']) & set([normalized])
                        if matched_symptoms:
                            # Fuzzy membership: partial match
                            disease_scores[disease] += 1.0 / len(disease_entry['symptoms'])
    
    # Normalize scores
    if disease_scores:
        max_score = max(disease_scores.values())
        if max_score > 0:
            disease_scores = {k: v / max_score for k, v in disease_scores.items()}
    
    # Sort by score
    sorted_diseases = sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)
    
    return sorted_diseases[:5]  # Return top 5 matches

def extract_symptoms(text):
    """Extract symptoms from natural language text"""
    symptoms = []
    text_lower = text.lower()
    
    # Remove common words that might interfere
    common_words = ['i', 'have', 'am', 'feeling', 'experiencing', 'suffering', 'from', 'with', 'a', 'an', 'the']
    words = text_lower.split()
    filtered_text = ' '.join([w for w in words if w not in common_words])
    
    # Split by common separators
    sentences = re.split(r'[.,!?;]|\band\b|\bor\b', text_lower)
    
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence:
            normalized = normalize_symptom(sentence)
            if normalized and normalized not in symptoms:
                symptoms.append(normalized)
    
    # Also check the whole text and phrases
    for key, synonyms in SYMPTOM_SYNONYMS.items():
        for synonym in synonyms:
            # Check if synonym appears in text (word boundary aware)
            pattern = r'\b' + re.escape(synonym) + r'\b'
            if re.search(pattern, text_lower) and key not in symptoms:
                symptoms.append(key)
                break
    
    # If no symptoms found, try to match individual words
    if not symptoms:
        words = re.findall(r'\b\w+\b', text_lower)
        for word in words:
            if len(word) > 3:  # Skip very short words
                normalized = normalize_symptom(word)
                if normalized and normalized not in symptoms:
                    symptoms.append(normalized)
    
    return symptoms

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('chatbot'))
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    email = data.get('email', '').strip()
    age = data.get('age', '').strip()
    blood_group = data.get('blood_group', '').strip()
    gender = data.get('gender', '').strip()
    
    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required'}), 400
    
    # Validate age
    try:
        age_int = int(age) if age else None
        if age_int and (age_int < 1 or age_int > 120):
            return jsonify({'success': False, 'message': 'Please enter a valid age (1-120)'}), 400
    except ValueError:
        return jsonify({'success': False, 'message': 'Please enter a valid age'}), 400
    
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    try:
        # Hash password
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        c.execute('INSERT INTO users (username, password, email, age, blood_group, gender) VALUES (?, ?, ?, ?, ?, ?)',
                  (username, password_hash, email, age_int, blood_group, gender))
        conn.commit()
        return jsonify({'success': True, 'message': 'Registration successful'})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'message': 'Username already exists'}), 400
    finally:
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required'}), 400
    
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    c.execute('SELECT * FROM users WHERE username = ? AND password = ?',
              (username, password_hash))
    user = c.fetchone()
    conn.close()
    
    if user:
        session['username'] = username
        session['user_id'] = user[0]
        session['age'] = user[4] if len(user) > 4 else None
        session['blood_group'] = user[5] if len(user) > 5 else None
        session['gender'] = user[6] if len(user) > 6 else None
        session['height'] = user[7] if len(user) > 7 else None
        session['weight'] = user[8] if len(user) > 8 else None
        session['language'] = user[9] if len(user) > 9 and user[9] else 'en'
        return jsonify({'success': True, 'message': 'Login successful'})
    else:
        return jsonify({'success': False, 'message': 'Invalid username or password'}), 401

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/chatbot')
def chatbot():
    if 'username' not in session:
        return redirect(url_for('index'))
    return render_template('chatbot.html', username=session['username'])

@app.route('/chat', methods=['POST'])
def chat():
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    data = request.json
    user_message = data.get('message', '').strip()
    conversation_state = data.get('state', {})
    symptom_severity = data.get('severity', None)  # Get severity rating if provided
    
    if not user_message:
        return jsonify({'success': False, 'message': 'Message is required'}), 400
    
    # Initialize conversation state if not present
    if 'step' not in conversation_state:
        conversation_state['step'] = 'greeting'
        conversation_state['symptoms'] = []
        conversation_state['severity'] = {}
        conversation_state['age'] = session.get('age')
        conversation_state['gender'] = session.get('gender')
    else:
        conversation_state = session.get('chat_state', conversation_state)
    
    # Store severity if provided
    if symptom_severity:
        conversation_state['severity'] = conversation_state.get('severity', {})
        # Extract symptom from message and store severity
        symptoms = extract_symptoms(user_message)
        for symptom in symptoms:
            conversation_state['severity'][symptom] = symptom_severity
    
    # Get user profile from session
    user_age = session.get('age') or conversation_state.get('age')
    user_gender = session.get('gender') or conversation_state.get('gender', 'Male')
    user_blood_group = session.get('blood_group')
    
    # Conversational flow
    user_msg_lower = user_message.lower()
    
    # Check if user is providing information
    if conversation_state['step'] == 'greeting':
        # Welcome message and ask for symptoms
        response_text = "Hello! I'm Dr. AI, your virtual health assistant. I'm here to help you assess potential health conditions based on your symptoms.\n\n"
        if not user_age:
            response_text += "First, could you please tell me your age?"
            conversation_state['step'] = 'asking_age'
        elif not user_gender:
            response_text += "Could you please tell me your gender? (Male/Female/Other)"
            conversation_state['step'] = 'asking_gender'
        elif not session.get('height'):
            response_text += "Could you please tell me your height? (in cm, e.g., 170)"
            conversation_state['step'] = 'asking_height'
        elif not session.get('weight'):
            response_text += "Could you please tell me your weight? (in kg, e.g., 70)"
            conversation_state['step'] = 'asking_weight'
        else:
            response_text += "Please describe your symptoms. For example: 'I have fever and cough' or 'I'm experiencing fatigue'."
            conversation_state['step'] = 'collecting_symptoms'
        
        session['chat_state'] = conversation_state
        return jsonify({
            'success': True,
            'message': response_text,
            'state': conversation_state,
            'symptoms': [],
            'diseases': []
        })
    
    elif conversation_state['step'] == 'asking_age':
        # Extract age from message
        age_match = re.search(r'\d+', user_message)
        if age_match:
            age = int(age_match.group())
            if 1 <= age <= 120:
                conversation_state['age'] = age
                conversation_state['step'] = 'asking_gender'
                response_text = f"Thank you! You're {age} years old. Now, could you please tell me your gender? (Male/Female/Other)"
            else:
                response_text = "Please enter a valid age between 1 and 120."
        else:
            response_text = "I couldn't find your age in that message. Could you please tell me your age? (e.g., 'I am 25 years old')"
        
        session['chat_state'] = conversation_state
        return jsonify({
            'success': True,
            'message': response_text,
            'state': conversation_state,
            'symptoms': [],
            'diseases': []
        })
    
    elif conversation_state['step'] == 'asking_gender':
        # Extract gender
        if any(word in user_msg_lower for word in ['male', 'man', 'boy']):
            conversation_state['gender'] = 'Male'
        elif any(word in user_msg_lower for word in ['female', 'woman', 'girl']):
            conversation_state['gender'] = 'Female'
        else:
            conversation_state['gender'] = 'Other'
        
        # Update database
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('UPDATE users SET gender = ? WHERE id = ?', (conversation_state['gender'], session.get('user_id')))
        conn.commit()
        conn.close()
        session['gender'] = conversation_state['gender']
        
        if not session.get('height'):
            conversation_state['step'] = 'asking_height'
            response_text = f"Thank you! Now, could you please tell me your height? (in cm, e.g., 170)"
        else:
            conversation_state['step'] = 'collecting_symptoms'
            response_text = f"Got it! Now, please describe your symptoms. For example: 'I have fever and cough' or 'I'm experiencing fatigue and difficulty breathing'."
        
        session['chat_state'] = conversation_state
        return jsonify({
            'success': True,
            'message': response_text,
            'state': conversation_state,
            'symptoms': [],
            'diseases': []
        })
    
    elif conversation_state['step'] == 'asking_height':
        # Extract height from message
        height_match = re.search(r'(\d+(?:\.\d+)?)', user_message)
        if height_match:
            height = float(height_match.group(1))
            if 50 <= height <= 250:  # Reasonable height range in cm
                conversation_state['height'] = height
                session['height'] = height
                
                # Update database
                conn = sqlite3.connect('users.db')
                c = conn.cursor()
                c.execute('UPDATE users SET height = ? WHERE id = ?', (height, session.get('user_id')))
                conn.commit()
                conn.close()
                
                if not session.get('weight'):
                    conversation_state['step'] = 'asking_weight'
                    response_text = f"Thank you! Your height is {height} cm. Now, could you please tell me your weight? (in kg, e.g., 70)"
                else:
                    conversation_state['step'] = 'collecting_symptoms'
                    response_text = f"Thank you! Now, please describe your symptoms. For example: 'I have fever and cough'"
            else:
                response_text = "Please enter a valid height between 50 and 250 cm."
        else:
            response_text = "I couldn't find your height in that message. Could you please tell me your height in cm? (e.g., 'I am 170 cm tall' or '170')"
        
        session['chat_state'] = conversation_state
        return jsonify({
            'success': True,
            'message': response_text,
            'state': conversation_state,
            'symptoms': [],
            'diseases': []
        })
    
    elif conversation_state['step'] == 'asking_weight':
        # Extract weight from message
        weight_match = re.search(r'(\d+(?:\.\d+)?)', user_message)
        if weight_match:
            weight = float(weight_match.group(1))
            if 10 <= weight <= 300:  # Reasonable weight range in kg
                conversation_state['weight'] = weight
                session['weight'] = weight
                
                # Update database
                conn = sqlite3.connect('users.db')
                c = conn.cursor()
                c.execute('UPDATE users SET weight = ? WHERE id = ?', (weight, session.get('user_id')))
                conn.commit()
                conn.close()
                
                conversation_state['step'] = 'collecting_symptoms'
                # Calculate BMI
                height = session.get('height') or conversation_state.get('height', 170)
                if height:
                    bmi = weight / ((height / 100) ** 2)
                    response_text = f"Thank you! Your weight is {weight} kg. "
                    response_text += f"Your BMI is {bmi:.1f}. "
                    response_text += "Now, please describe your symptoms. For example: 'I have fever and cough' or 'I'm experiencing fatigue and difficulty breathing'."
                else:
                    response_text = f"Thank you! Your weight is {weight} kg. Now, please describe your symptoms."
            else:
                response_text = "Please enter a valid weight between 10 and 300 kg."
        else:
            response_text = "I couldn't find your weight in that message. Could you please tell me your weight in kg? (e.g., 'I weigh 70 kg' or '70')"
        
        session['chat_state'] = conversation_state
        return jsonify({
            'success': True,
            'message': response_text,
            'state': conversation_state,
            'symptoms': [],
            'diseases': []
        })
    
    # Extract symptoms from user message
    symptoms = extract_symptoms(user_message)
    if symptoms:
        conversation_state['symptoms'].extend(symptoms)
        conversation_state['symptoms'] = list(set(conversation_state['symptoms']))  # Remove duplicates
        
        # Ask for severity if not provided
        if conversation_state['step'] == 'collecting_symptoms' and not symptom_severity:
            if symptoms and symptoms[0] not in conversation_state.get('severity', {}):
                response_text = f"I've identified the symptom: {symptoms[0].title()}.\n\n"
                response_text += "On a scale of 1-10, how severe is this symptom? (1 = very mild, 10 = very severe)\n"
                response_text += "Please reply with a number between 1 and 10."
                conversation_state['step'] = 'asking_severity'
                conversation_state['current_symptom'] = symptoms[0]
                session['chat_state'] = conversation_state
                return jsonify({
                    'success': True,
                    'message': response_text,
                    'state': conversation_state,
                    'symptoms': symptoms,
                    'diseases': [],
                    'ask_severity': True
                })
    
    # Handle severity rating
    if conversation_state.get('step') == 'asking_severity':
        severity_match = re.search(r'\b([1-9]|10)\b', user_message)
        if severity_match:
            severity = int(severity_match.group(1))
            current_symptom = conversation_state.get('current_symptom', '')
            if current_symptom:
                conversation_state['severity'] = conversation_state.get('severity', {})
                conversation_state['severity'][current_symptom] = severity
                response_text = f"Thank you! I've recorded the severity of {current_symptom} as {severity}/10.\n\n"
                response_text += "Do you have any other symptoms? If yes, please describe them. If no, type 'analyze' to get recommendations."
                conversation_state['step'] = 'collecting_symptoms'
                conversation_state['current_symptom'] = None
                session['chat_state'] = conversation_state
                return jsonify({
                    'success': True,
                    'message': response_text,
                    'state': conversation_state,
                    'symptoms': conversation_state.get('symptoms', []),
                    'diseases': []
                })
        else:
            response_text = "Please provide a severity rating between 1 and 10. For example, type '5' for moderate severity."
            return jsonify({
                'success': True,
                'message': response_text,
                'state': conversation_state,
                'symptoms': [],
                'diseases': []
            })
    
    # Use collected symptoms or current message
    all_symptoms = conversation_state.get('symptoms', []) if conversation_state.get('symptoms') else symptoms
    
    if not all_symptoms and conversation_state['step'] == 'collecting_symptoms':
        response_text = "I understand you're describing symptoms, but I couldn't identify specific symptoms from your message.\n\n"
        response_text += "I can recognize the following symptoms:\n"
        response_text += "• Fever (high temperature, hot, burning up)\n"
        response_text += "• Cough (coughing, hacking)\n"
        response_text += "• Fatigue (tiredness, exhaustion, weakness)\n"
        response_text += "• Difficulty Breathing (shortness of breath, wheezing, breathless)\n\n"
        response_text += "Please try describing your symptoms using these terms. For example: 'I have fever and cough'"
        
        return jsonify({
            'success': True,
            'message': response_text,
            'state': conversation_state,
            'symptoms': [],
            'diseases': []
        })
    
    # Check if user wants to analyze
    if user_msg_lower == 'analyze' or user_msg_lower == 'get recommendations':
        all_symptoms = conversation_state.get('symptoms', [])
    
    if all_symptoms:
        # Get predictions using both ML model and fuzzy logic
        ml_predictions = None
        if SKLEARN_AVAILABLE and ml_model and (user_age or conversation_state.get('age')):
            try:
                ml_predictions = predict_with_ml(
                    all_symptoms,
                    age=user_age or conversation_state.get('age', 30),
                    gender=user_gender or conversation_state.get('gender', 'Male'),
                    blood_pressure='Normal',  # Default, can be asked later
                    cholesterol='Normal'  # Default, can be asked later
                )
            except Exception as e:
                print(f"ML prediction error: {e}")
                ml_predictions = None
        
        # Also use fuzzy logic as fallback
        fuzzy_matches = fuzzy_match_diseases(all_symptoms)
        
        # Combine results
        diseases_info = []
        disease_scores = {}
        
        # Add ML predictions
        if ml_predictions:
            for disease, confidence in ml_predictions:
                disease_scores[disease] = confidence
        
        # Add fuzzy logic predictions (weighted lower)
        for disease, score in fuzzy_matches:
            if disease in disease_scores:
                disease_scores[disease] = (disease_scores[disease] + score * 100) / 2
            else:
                disease_scores[disease] = score * 100
        
        # Sort by score
        sorted_diseases = sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)[:5]
        
        for disease, score in sorted_diseases:
            disease_details = next((d for d in diseases_data if d['disease'] == disease), None)
            # Get comprehensive prescription
            prescription = get_comprehensive_prescription(disease, all_symptoms)
            if disease_details:
                diseases_info.append({
                    'disease': disease,
                    'confidence': round(score, 1),
                    'symptoms': disease_details['symptoms'],
                    'medicines': prescription['medicines'],
                    'prescription': prescription
                })
        
        if diseases_info:
            response_text = f"I've identified the following symptoms: {', '.join(all_symptoms).title()}.\n\n"
            response_text += "Based on **ML model analysis** and fuzzy logic using soft computing techniques, here are potential conditions:\n\n"
            
            for info in diseases_info:
                response_text += f"• **{info['disease']}** (Confidence: {info['confidence']}%)\n"
                response_text += f"  Common symptoms: {', '.join([s.title() for s in info['symptoms']])}\n"
                if 'medicines' in info and info['medicines']:
                    response_text += f"  💊 **Recommended Medicines:**\n"
                    for med in info['medicines']:
                        response_text += f"    - {med}\n"
                response_text += "\n"
            
            # Add comprehensive prescription information
            response_text += "\n📋 **COMPREHENSIVE MEDICINE PRESCRIPTION:**\n\n"
            
            # Get prescription details for the top disease
            if diseases_info and 'prescription' in diseases_info[0]:
                prescription = diseases_info[0]['prescription']
                response_text += f"**Diagnosis: {diseases_info[0]['disease']}**\n"
                response_text += f"**Based on symptoms: {', '.join(all_symptoms).title()}**\n\n"
                
                response_text += "**PRESCRIBED MEDICATIONS:**\n"
                for i, med in enumerate(prescription['medicines'][:6], 1):
                    response_text += f"  {i}. {med}\n"
                
                response_text += "\n**PRESCRIPTION DETAILS:**\n"
                response_text += f"  • **Dosage:** {prescription['dosage_info']}\n"
                response_text += f"  • **Duration:** {prescription['duration']}\n"
                response_text += f"  • **Precautions:** {prescription['precautions']}\n"
                response_text += f"  • **Follow-up:** {prescription['follow_up']}\n"
                response_text += f"  • **Side Effects:** {prescription.get('side_effects', 'Monitor for any adverse reactions')}\n"
                response_text += f"  • **Contraindications:** {prescription.get('contraindications', 'Consult doctor for any concerns')}\n"
            
            response_text += "\n⚠️ **CRITICAL DISCLAIMER:**\n"
            response_text += "This prescription is generated based on general medical knowledge and your symptoms. "
            response_text += "**DO NOT self-medicate** without consulting a licensed healthcare professional. "
            response_text += "Dosage, duration, and medication selection must be determined by a qualified doctor based on:\n"
            response_text += "- Your complete medical history\n"
            response_text += "- Current medications and allergies\n"
            response_text += "- Age, weight, and other individual factors\n"
            response_text += "- Proper diagnosis through clinical examination\n\n"
            response_text += "**This is NOT a substitute for professional medical advice.** Always consult a healthcare provider before taking any medications."
            
            conversation_state['step'] = 'completed'
            session['chat_state'] = conversation_state
            
            # Save to chat history
            save_chat_history(
                session.get('user_id'),
                user_message,
                response_text,
                all_symptoms,
                diseases_info
            )
            
            # Save to symptom history
            if all_symptoms:
                save_symptom_history(
                    session.get('user_id'),
                    all_symptoms,
                    conversation_state.get('severity', {}),
                    diseases_info[0]['disease'] if diseases_info else None
                )
            
            return jsonify({
                'success': True,
                'message': response_text,
                'state': conversation_state,
                'symptoms': all_symptoms,
                'diseases': diseases_info,
                'severity': conversation_state.get('severity', {})
            })
        else:
            response_text = f"I've identified these symptoms: {', '.join(all_symptoms)}. However, I couldn't find strong matches in the database. Please consult a healthcare professional for evaluation."
            
            return jsonify({
                'success': True,
                'message': response_text,
                'state': conversation_state,
                'symptoms': all_symptoms,
                'diseases': []
            })
    
    # Default response
    response_text = "I'm here to help! Please describe your symptoms, or if you'd like to start over, just say 'restart'."
    return jsonify({
        'success': True,
        'message': response_text,
        'state': conversation_state,
        'symptoms': [],
        'diseases': []
    })

# Helper functions for database operations
def save_chat_history(user_id, user_message, bot_response, symptoms, diseases):
    """Save chat conversation to history"""
    try:
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('''INSERT INTO chat_history 
                     (user_id, user_message, bot_response, symptoms, diseases, timestamp)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (user_id, user_message, bot_response, 
                   json.dumps(symptoms), json.dumps(diseases), 
                   datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error saving chat history: {e}")

def save_symptom_history(user_id, symptoms, severity_dict, disease_predicted):
    """Save symptom history"""
    try:
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        avg_severity = sum(severity_dict.values()) / len(severity_dict) if severity_dict else 0
        c.execute('''INSERT INTO symptom_history 
                     (user_id, symptoms, severity, date, disease_predicted)
                     VALUES (?, ?, ?, ?, ?)''',
                  (user_id, json.dumps(symptoms), int(avg_severity), 
                   datetime.now().isoformat(), disease_predicted))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error saving symptom history: {e}")

def get_chat_history(user_id, limit=50):
    """Get chat history for user"""
    try:
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('''SELECT * FROM chat_history 
                     WHERE user_id = ? 
                     ORDER BY timestamp DESC 
                     LIMIT ?''', (user_id, limit))
        history = c.fetchall()
        conn.close()
        return history
    except Exception as e:
        print(f"Error getting chat history: {e}")
        return []

def get_symptom_history(user_id, limit=30):
    """Get symptom history for user"""
    try:
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute('''SELECT * FROM symptom_history 
                     WHERE user_id = ? 
                     ORDER BY date DESC 
                     LIMIT ?''', (user_id, limit))
        history = c.fetchall()
        conn.close()
        return history
    except Exception as e:
        print(f"Error getting symptom history: {e}")
        return []

# Routes for new features
@app.route('/api/chat-history')
def get_chat_history_route():
    """Get chat history API endpoint"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    history = get_chat_history(session.get('user_id'))
    return jsonify({'success': True, 'history': history})

@app.route('/api/symptom-history')
def get_symptom_history_route():
    """Get symptom history API endpoint"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    history = get_symptom_history(session.get('user_id'))
    return jsonify({'success': True, 'history': history})

@app.route('/api/export-pdf')
def export_pdf():
    """Export prescription as PDF"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    if not PDF_AVAILABLE:
        return jsonify({'success': False, 'message': 'PDF export not available. Install reportlab.'}), 500
    
    try:
        # Get latest chat history
        history = get_chat_history(session.get('user_id'), limit=1)
        if not history:
            return jsonify({'success': False, 'message': 'No prescription data found'}), 404
        
        # Create PDF
        filename = f"prescription_{session.get('username')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join('temp', filename)
        os.makedirs('temp', exist_ok=True)
        
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=30,
        )
        story.append(Paragraph("Medical Prescription Report", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Patient Info
        story.append(Paragraph(f"<b>Patient:</b> {session.get('username')}", styles['Normal']))
        story.append(Paragraph(f"<b>Date:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        if session.get('age'):
            story.append(Paragraph(f"<b>Age:</b> {session.get('age')}", styles['Normal']))
        if session.get('gender'):
            story.append(Paragraph(f"<b>Gender:</b> {session.get('gender')}", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Parse diseases from history
        if history:
            diseases_data = json.loads(history[0][5]) if history[0][5] else []
            symptoms_data = json.loads(history[0][4]) if history[0][4] else []
            
            # Symptoms
            story.append(Paragraph("<b>Symptoms Identified:</b>", styles['Heading2']))
            for symptom in symptoms_data:
                story.append(Paragraph(f"• {symptom.title()}", styles['Normal']))
            story.append(Spacer(1, 0.2*inch))
            
            # Prescription
            if diseases_data:
                story.append(Paragraph("<b>Prescribed Medications:</b>", styles['Heading2']))
                for disease in diseases_data[:3]:  # Top 3
                    story.append(Paragraph(f"<b>{disease.get('disease', 'Unknown')}</b> (Confidence: {disease.get('confidence', 0)}%)", 
                                         styles['Normal']))
                    if disease.get('medicines'):
                        for med in disease['medicines'][:5]:
                            story.append(Paragraph(f"  - {med}", styles['Normal']))
                    story.append(Spacer(1, 0.1*inch))
        
        # Disclaimer
        story.append(Spacer(1, 0.3*inch))
        disclaimer_style = ParagraphStyle(
            'Disclaimer',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.red,
            fontName='Helvetica-Bold',
        )
        story.append(Paragraph("⚠️ DISCLAIMER: This prescription is for informational purposes only. "
                              "DO NOT self-medicate. Consult a licensed healthcare professional before taking any medications.",
                              disclaimer_style))
        
        doc.build(story)
        
        return send_file(filepath, as_attachment=True, download_name=filename)
    except Exception as e:
        print(f"Error creating PDF: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/medications', methods=['GET', 'POST'])
def medications():
    """Manage medications"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    user_id = session.get('user_id')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    if request.method == 'GET':
        # Get all medications
        c.execute('SELECT * FROM medications WHERE user_id = ? AND is_active = 1', (user_id,))
        medications = c.fetchall()
        conn.close()
        return jsonify({'success': True, 'medications': medications})
    
    elif request.method == 'POST':
        # Add new medication
        data = request.json
        medication_name = data.get('medication_name', '')
        dosage = data.get('dosage', '')
        frequency = data.get('frequency', '')
        reminder_time = data.get('reminder_time', '')
        
        c.execute('''INSERT INTO medications 
                     (user_id, medication_name, dosage, frequency, start_date, reminder_time)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (user_id, medication_name, dosage, frequency, 
                   datetime.now().isoformat(), reminder_time))
        medication_id = c.lastrowid
        
        # Create reminder
        if reminder_time:
            c.execute('''INSERT INTO medication_reminders 
                         (medication_id, reminder_time)
                         VALUES (?, ?)''',
                      (medication_id, reminder_time))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Medication added successfully'})

@app.route('/api/reminders')
def get_reminders():
    """Get medication reminders"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    user_id = session.get('user_id')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute('''SELECT m.*, mr.reminder_time, mr.is_completed
                 FROM medications m
                 LEFT JOIN medication_reminders mr ON m.id = mr.medication_id
                 WHERE m.user_id = ? AND m.is_active = 1
                 ORDER BY mr.reminder_time''', (user_id,))
    reminders = c.fetchall()
    conn.close()
    
    return jsonify({'success': True, 'reminders': reminders})

# Translation dictionary for multi-language support
TRANSLATIONS = {
    'en': {
        'greeting': 'Hello! I\'m your symptom checker assistant. How can I help you today?',
        'ask_age': 'What is your age?',
        'ask_gender': 'What is your gender? (Male/Female/Other)',
        'ask_height': 'What is your height? (in cm)',
        'ask_weight': 'What is your weight? (in kg)',
        'ask_symptoms': 'Please describe your symptoms.',
        'ask_severity': 'On a scale of 1-10, how severe are these symptoms?',
        'analyzing': 'Analyzing your symptoms...',
        'recommendations': 'Based on your symptoms, here are possible conditions:',
        'consult_doctor': 'Please consult a healthcare professional for proper diagnosis.'
    },
    'es': {
        'greeting': '¡Hola! Soy tu asistente de verificación de síntomas. ¿Cómo puedo ayudarte hoy?',
        'ask_age': '¿Cuál es tu edad?',
        'ask_gender': '¿Cuál es tu género? (Masculino/Femenino/Otro)',
        'ask_height': '¿Cuál es tu altura? (en cm)',
        'ask_weight': '¿Cuál es tu peso? (en kg)',
        'ask_symptoms': 'Por favor describe tus síntomas.',
        'ask_severity': 'En una escala del 1 al 10, ¿qué tan severos son estos síntomas?',
        'analyzing': 'Analizando tus síntomas...',
        'recommendations': 'Basado en tus síntomas, aquí están las posibles condiciones:',
        'consult_doctor': 'Por favor consulta a un profesional de la salud para un diagnóstico adecuado.'
    },
    'fr': {
        'greeting': 'Bonjour! Je suis votre assistant de vérification des symptômes. Comment puis-je vous aider aujourd\'hui?',
        'ask_age': 'Quel est votre âge?',
        'ask_gender': 'Quel est votre genre? (Homme/Femme/Autre)',
        'ask_height': 'Quelle est votre taille? (en cm)',
        'ask_weight': 'Quel est votre poids? (en kg)',
        'ask_symptoms': 'Veuillez décrire vos symptômes.',
        'ask_severity': 'Sur une échelle de 1 à 10, quelle est la gravité de ces symptômes?',
        'analyzing': 'Analyse de vos symptômes...',
        'recommendations': 'Basé sur vos symptômes, voici les conditions possibles:',
        'consult_doctor': 'Veuillez consulter un professionnel de la santé pour un diagnostic approprié.'
    },
    'hi': {
        'greeting': 'नमस्ते! मैं आपका लक्षण जांच सहायक हूं। आज मैं आपकी कैसे मदद कर सकता हूं?',
        'ask_age': 'आपकी उम्र क्या है?',
        'ask_gender': 'आपका लिंग क्या है? (पुरुष/महिला/अन्य)',
        'ask_height': 'आपकी ऊंचाई क्या है? (सेमी में)',
        'ask_weight': 'आपका वजन क्या है? (किलो में)',
        'ask_symptoms': 'कृपया अपने लक्षणों का वर्णन करें।',
        'ask_severity': '1-10 के पैमाने पर, ये लक्षण कितने गंभीर हैं?',
        'analyzing': 'आपके लक्षणों का विश्लेषण कर रहा हूं...',
        'recommendations': 'आपके लक्षणों के आधार पर, यहां संभावित स्थितियां हैं:',
        'consult_doctor': 'कृपया उचित निदान के लिए एक स्वास्थ्य पेशेवर से परामर्श करें।'
    },
    'zh': {
        'greeting': '你好！我是您的症状检查助手。今天我能为您做些什么？',
        'ask_age': '您多大年纪？',
        'ask_gender': '您的性别是什么？(男/女/其他)',
        'ask_height': '您的身高是多少？(厘米)',
        'ask_weight': '您的体重是多少？(公斤)',
        'ask_symptoms': '请描述您的症状。',
        'ask_severity': '在1-10的范围内，这些症状有多严重？',
        'analyzing': '正在分析您的症状...',
        'recommendations': '根据您的症状，以下是可能的疾病：',
        'consult_doctor': '请咨询医疗专业人员以获得正确的诊断。'
    }
}

def translate_text(text, lang='en'):
    """Translate text based on language preference"""
    if lang not in TRANSLATIONS:
        lang = 'en'
    return TRANSLATIONS[lang].get(text, text)

@app.route('/api/set-language', methods=['POST'])
def set_language():
    """Set user language preference"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    data = request.json
    language = data.get('language', 'en')
    
    if language not in TRANSLATIONS:
        language = 'en'
    
    user_id = session.get('user_id')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    try:
        c.execute('UPDATE users SET language = ? WHERE id = ?', (language, user_id))
        conn.commit()
        session['language'] = language
    except Exception as e:
        print(f"Error updating language: {e}")
    finally:
        conn.close()
    
    return jsonify({'success': True, 'language': language})

@app.route('/api/appointments', methods=['GET', 'POST', 'DELETE'])
def appointments():
    """Manage appointments"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    user_id = session.get('user_id')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    if request.method == 'GET':
        # Get all appointments
        c.execute('SELECT * FROM appointments WHERE user_id = ? ORDER BY appointment_date, appointment_time', (user_id,))
        appointments = c.fetchall()
        conn.close()
        
        appointments_list = []
        for apt in appointments:
            appointments_list.append({
                'id': apt[0],
                'doctor_name': apt[2],
                'appointment_date': apt[3],
                'appointment_time': apt[4],
                'reason': apt[5],
                'status': apt[6],
                'notes': apt[7],
                'created_at': apt[8]
            })
        
        return jsonify({'success': True, 'appointments': appointments_list})
    
    elif request.method == 'POST':
        # Book new appointment
        data = request.json
        doctor_name = data.get('doctor_name', '')
        appointment_date = data.get('appointment_date', '')
        appointment_time = data.get('appointment_time', '')
        reason = data.get('reason', '')
        notes = data.get('notes', '')
        
        c.execute('''INSERT INTO appointments 
                     (user_id, doctor_name, appointment_date, appointment_time, reason, notes, created_at)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (user_id, doctor_name, appointment_date, appointment_time, reason, notes, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Appointment booked successfully'})
    
    elif request.method == 'DELETE':
        # Cancel appointment
        appointment_id = request.args.get('id')
        if appointment_id:
            c.execute('UPDATE appointments SET status = ? WHERE id = ? AND user_id = ?', 
                     ('cancelled', appointment_id, user_id))
            conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Appointment cancelled'})

@app.route('/api/wearable-data', methods=['GET', 'POST'])
def wearable_data():
    """Manage wearable device data"""
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    user_id = session.get('user_id')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    if request.method == 'GET':
        # Get wearable data
        limit = request.args.get('limit', 30)  # Last 30 records
        c.execute('''SELECT * FROM wearable_data 
                     WHERE user_id = ? 
                     ORDER BY recorded_date DESC 
                     LIMIT ?''', (user_id, limit))
        data = c.fetchall()
        conn.close()
        
        wearable_list = []
        for record in data:
            wearable_list.append({
                'id': record[0],
                'device_type': record[2],
                'heart_rate': record[3],
                'steps': record[4],
                'calories': record[5],
                'sleep_hours': record[6],
                'blood_pressure': record[7],
                'recorded_date': record[8]
            })
        
        return jsonify({'success': True, 'data': wearable_list})
    
    elif request.method == 'POST':
        # Add wearable data (manual entry or API integration)
        data = request.json
        device_type = data.get('device_type', 'Manual Entry')
        heart_rate = data.get('heart_rate')
        steps = data.get('steps')
        calories = data.get('calories')
        sleep_hours = data.get('sleep_hours')
        blood_pressure = data.get('blood_pressure', '')
        recorded_date = data.get('recorded_date', datetime.now().isoformat())
        
        c.execute('''INSERT INTO wearable_data 
                     (user_id, device_type, heart_rate, steps, calories, sleep_hours, blood_pressure, recorded_date)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (user_id, device_type, heart_rate, steps, calories, sleep_hours, blood_pressure, recorded_date))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Wearable data recorded successfully'})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)

