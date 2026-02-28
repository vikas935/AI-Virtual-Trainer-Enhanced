# app_complete.py - COMPLETE AI FITNESS TRAINER WITH ALL FORMS
from flask import Flask, Response, jsonify, request, render_template_string
import cv2
import numpy as np
import time
import mediapipe as mp
import json
import sqlite3
from datetime import datetime, date
import hashlib

app = Flask(__name__)

# Initialize MediaPipe Pose
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
pose = mp_pose.Pose(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    model_complexity=1
)

# Initialize database
def init_db():
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    
    # Create tables
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT, password TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS workouts
                 (id INTEGER PRIMARY KEY, user_id INTEGER, date TEXT, 
                  workout_type TEXT, reps INTEGER, calories REAL,
                  accuracy REAL, duration INTEGER)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS diet_logs
                 (id INTEGER PRIMARY KEY, user_id INTEGER, date TEXT,
                  meal_type TEXT, food TEXT, calories REAL, protein REAL,
                  carbs REAL, fats REAL)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS progress
                 (id INTEGER PRIMARY KEY, user_id INTEGER, date TEXT,
                  weight REAL, body_fat REAL, muscle_mass REAL,
                  measurements TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS exercise_library
                 (id INTEGER PRIMARY KEY, name TEXT, category TEXT,
                  description TEXT, muscle_group TEXT, image_url TEXT)''')
    
    # Insert sample exercises if empty
    c.execute("SELECT COUNT(*) FROM exercise_library")
    if c.fetchone()[0] == 0:
        exercises = [
            ('Bicep Curls', 'Strength', 'Stand with dumbbells, curl arms up', 'Arms', 'biceps.jpg'),
            ('Push-ups', 'Strength', 'Lower body until chest nearly touches ground', 'Chest', 'pushups.jpg'),
            ('Squats', 'Legs', 'Lower hips until thighs parallel to ground', 'Legs', 'squats.jpg'),
            ('Plank', 'Core', 'Hold body in straight line on forearms', 'Core', 'plank.jpg'),
            ('Lunges', 'Legs', 'Step forward and lower until knees at 90°', 'Legs', 'lunges.jpg'),
            ('Shoulder Press', 'Strength', 'Press weights overhead from shoulders', 'Shoulders', 'shoulderpress.jpg'),
            ('Tricep Dips', 'Strength', 'Lower body using bench or chair', 'Arms', 'triceps.jpg'),
            ('Crunches', 'Core', 'Lift shoulders off ground engaging abs', 'Core', 'crunches.jpg'),
            ('Deadlifts', 'Strength', 'Lift barbell from ground to hip level', 'Back', 'deadlifts.jpg'),
            ('Bench Press', 'Strength', 'Press barbell from chest to arms length', 'Chest', 'benchpress.jpg')
        ]
        c.executemany("INSERT INTO exercise_library VALUES (NULL,?,?,?,?,?)", exercises)
    
    conn.commit()
    conn.close()

init_db()

# Global stats
stats = {
    'reps': 0,
    'accuracy': 0,
    'calories': 0,
    'session_time': 0,
    'pose_detected': False,
    'current_angle': 180,
    'form_status': 'Waiting for user...',
    'workout_type': 'Bicep Curls',
    'total_reps': 0,
    'best_streak': 0,
    'user_name': 'Guest',
    'current_weight': 70,
    'current_body_fat': 18,
    'daily_calories': 0,
    'daily_protein': 0,
    'daily_carbs': 0,
    'daily_fats': 0
}

# Workout plans data
workout_plans = {
    'beginner': {
        'name': 'Beginner Full Body',
        'exercises': [
            {'name': 'Bicep Curls', 'sets': 3, 'reps': 10, 'rest': 60},
            {'name': 'Push-ups', 'sets': 3, 'reps': 8, 'rest': 60},
            {'name': 'Squats', 'sets': 3, 'reps': 12, 'rest': 60},
            {'name': 'Plank', 'sets': 3, 'duration': 30, 'rest': 45}
        ],
        'duration': '20-25 minutes',
        'frequency': '3x per week'
    },
    'intermediate': {
        'name': 'Intermediate Strength',
        'exercises': [
            {'name': 'Bench Press', 'sets': 4, 'reps': 8, 'rest': 90},
            {'name': 'Shoulder Press', 'sets': 3, 'reps': 10, 'rest': 75},
            {'name': 'Deadlifts', 'sets': 3, 'reps': 6, 'rest': 120},
            {'name': 'Lunges', 'sets': 3, 'reps': 12, 'rest': 60}
        ],
        'duration': '45-50 minutes',
        'frequency': '4x per week'
    },
    'advanced': {
        'name': 'Advanced Hypertrophy',
        'exercises': [
            {'name': 'Bicep Curls', 'sets': 4, 'reps': 12, 'rest': 60},
            {'name': 'Tricep Dips', 'sets': 4, 'reps': 10, 'rest': 60},
            {'name': 'Squats', 'sets': 4, 'reps': 10, 'rest': 90},
            {'name': 'Crunches', 'sets': 3, 'reps': 20, 'rest': 45}
        ],
        'duration': '60 minutes',
        'frequency': '5x per week'
    }
}

# Diet plans data
diet_plans = {
    'weight_loss': {
        'name': 'Weight Loss',
        'daily_calories': 1800,
        'macros': {'protein': 40, 'carbs': 30, 'fats': 30},
        'meals': {
            'breakfast': 'Greek yogurt with berries (300 cal)',
            'lunch': 'Grilled chicken salad (450 cal)',
            'dinner': 'Baked fish with vegetables (400 cal)',
            'snacks': 'Apple, almonds (250 cal)'
        },
        'tips': [
            'Drink 2L water daily',
            'Avoid sugary drinks',
            'Include protein in every meal',
            'Eat slowly and mindfully'
        ]
    },
    'muscle_gain': {
        'name': 'Muscle Gain',
        'daily_calories': 2800,
        'macros': {'protein': 35, 'carbs': 45, 'fats': 20},
        'meals': {
            'breakfast': 'Eggs with oatmeal (500 cal)',
            'lunch': 'Chicken rice bowl (650 cal)',
            'dinner': 'Steak with sweet potato (600 cal)',
            'snacks': 'Protein shake, nuts (450 cal)'
        },
        'tips': [
            'Eat every 3-4 hours',
            'Post-workout protein within 30 min',
            'Include complex carbs',
            'Track protein intake'
        ]
    },
    'maintenance': {
        'name': 'Maintenance',
        'daily_calories': 2200,
        'macros': {'protein': 30, 'carbs': 40, 'fats': 30},
        'meals': {
            'breakfast': 'Smoothie bowl (400 cal)',
            'lunch': 'Turkey sandwich (500 cal)',
            'dinner': 'Salmon with quinoa (550 cal)',
            'snacks': 'Fruits, cheese (350 cal)'
        },
        'tips': [
            'Balance all food groups',
            'Listen to hunger cues',
            'Stay active daily',
            'Enjoy treats in moderation'
        ]
    }
}

# Exercise tracking
counting = False
last_angle = 180
current_streak = 0
session_start = None
current_user_id = 1  # Default to guest user

def calculate_angle(a, b, c):
    """Calculate angle between three points"""
    a = np.array([a.x, a.y])
    b = np.array([b.x, b.y])
    c = np.array([c.x, c.y])
    
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = np.abs(radians * 180.0 / np.pi)
    
    if angle > 180.0:
        angle = 360 - angle
    
    return int(angle)

def generate_frames():
    """Generate clean camera frames with pose detection"""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        # Create clean error frame
        frame = np.ones((600, 800, 3), dtype=np.uint8) * 240
        cv2.putText(frame, "Camera Not Available", (200, 250), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1.5, (50, 50, 50), 2)
        
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        while True:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 600)
    
    global counting, last_angle, current_streak, session_start
    
    if session_start is None:
        session_start = time.time()
    
    while True:
        success, frame = cap.read()
        if not success:
            break
        
        height, width = frame.shape[:2]
        
        # Light overlay for better visibility
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (width, height), (255, 255, 255), -1)
        cv2.addWeighted(overlay, 0.1, frame, 0.9, 0, frame)
        
        # Convert BGR to RGB for MediaPipe
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image_rgb.flags.writeable = False
        
        # Make pose detection
        results = pose.process(image_rgb)
        
        # Convert back to BGR
        image_rgb.flags.writeable = True
        frame = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        
        # Reset pose detection
        stats['pose_detected'] = False
        
        if results.pose_landmarks:
            stats['pose_detected'] = True
            
            # Get landmarks
            landmarks = results.pose_landmarks.landmark
            
            # Draw clean pose skeleton
            for connection in mp_pose.POSE_CONNECTIONS:
                start_idx = connection[0]
                end_idx = connection[1]
                
                start_point = landmarks[start_idx]
                end_point = landmarks[end_idx]
                
                # Convert to pixel coordinates
                start_x = int(start_point.x * width)
                start_y = int(start_point.y * height)
                end_x = int(end_point.x * width)
                end_y = int(end_point.y * height)
                
                # Draw clean lines
                cv2.line(frame, (start_x, start_y), (end_x, end_y), 
                        (59, 89, 152), 3, cv2.LINE_AA)
            
            # Draw landmarks as circles
            for landmark in landmarks:
                x = int(landmark.x * width)
                y = int(landmark.y * height)
                cv2.circle(frame, (x, y), 6, (41, 128, 185), -1)
                cv2.circle(frame, (x, y), 8, (255, 255, 255), 2)
            
            # Calculate bicep curl angle (Right arm)
            try:
                # Right arm points
                shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER]
                elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW]
                wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST]
                
                angle = calculate_angle(shoulder, elbow, wrist)
                stats['current_angle'] = angle
                
                # Update angle position
                elbow_x = int(elbow.x * width)
                elbow_y = int(elbow.y * height)
                
                # Determine angle color based on form
                if 160 < angle < 180:
                    angle_color = (46, 204, 113)
                    stats['form_status'] = 'Excellent form!'
                elif 40 < angle < 160:
                    angle_color = (241, 196, 15)
                    stats['form_status'] = 'Adjust angle'
                else:
                    angle_color = (231, 76, 60)
                    stats['form_status'] = 'Extend further'
                
                # Draw angle arc
                cv2.ellipse(frame, (elbow_x, elbow_y), (40, 40), 
                           0, 0, angle, angle_color, 3)
                
                # Display angle value
                cv2.putText(frame, f"{angle}°", (elbow_x + 30, elbow_y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (50, 50, 50), 2)
                
                # Bicep curl counter logic
                global counting
                if angle > 160:
                    counting = False
                    current_streak = 0
                if angle < 50 and not counting:
                    counting = True
                    stats['reps'] += 1
                    stats['total_reps'] += 1
                    current_streak += 1
                    if current_streak > stats['best_streak']:
                        stats['best_streak'] = current_streak
                    
                    # Update calories (approx 0.2 calories per rep)
                    stats['calories'] = stats['reps'] * 0.2
                    
                    # Calculate accuracy
                    if 30 <= angle <= 50:
                        stats['accuracy'] = min(100, stats['accuracy'] + 5)
                    else:
                        stats['accuracy'] = max(0, stats['accuracy'] - 3)
                
                last_angle = angle
                
            except Exception as e:
                stats['form_status'] = 'Calibrating...'
        
        # Update session time
        if session_start:
            stats['session_time'] = int(time.time() - session_start)
        
        # Clean UI Overlay (same as before)
        cv2.rectangle(frame, (0, 0), (width, 70), (255, 255, 255), -1)
        cv2.line(frame, (0, 70), (width, 70), (220, 220, 220), 2)
        
        cv2.putText(frame, "AI Fitness Trainer", (20, 45), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, (41, 128, 185), 2)
        
        status_text = "ACTIVE" if stats['pose_detected'] else "AWAITING"
        status_color = (46, 204, 113) if stats['pose_detected'] else (241, 196, 15)
        cv2.putText(frame, f"Status: {status_text}", (width - 200, 45), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)
        
        # Stats overlay
        card_width = 180
        card_height = 80
        card_padding = 20
        card_y = 90
        
        # Card 1: Reps
        cv2.rectangle(frame, (width - card_width - card_padding, card_y),
                     (width - card_padding, card_y + card_height), 
                     (255, 255, 255), -1)
        cv2.rectangle(frame, (width - card_width - card_padding, card_y),
                     (width - card_padding, card_y + card_height), 
                     (41, 128, 185), 2)
        
        cv2.putText(frame, "REPS", (width - card_width - card_padding + 15, card_y + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1)
        cv2.putText(frame, str(stats['reps']), 
                   (width - card_width - card_padding + 15, card_y + 55),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, (41, 128, 185), 2)
        
        # Card 2: Accuracy
        cv2.rectangle(frame, (width - card_width - card_padding, card_y + card_height + 10),
                     (width - card_padding, card_y + card_height * 2 + 10), 
                     (255, 255, 255), -1)
        cv2.rectangle(frame, (width - card_width - card_padding, card_y + card_height + 10),
                     (width - card_padding, card_y + card_height * 2 + 10), 
                     (46, 204, 113), 2)
        
        cv2.putText(frame, "ACCURACY", (width - card_width - card_padding + 15, card_y + card_height + 35),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1)
        cv2.putText(frame, f"{stats['accuracy']}%", 
                   (width - card_width - card_padding + 15, card_y + card_height + 65),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, (46, 204, 113), 2)
        
        # Card 3: Calories
        cv2.rectangle(frame, (width - card_width - card_padding, card_y + card_height * 2 + 20),
                     (width - card_padding, card_y + card_height * 3 + 20), 
                     (255, 255, 255), -1)
        cv2.rectangle(frame, (width - card_width - card_padding, card_y + card_height * 2 + 20),
                     (width - card_padding, card_y + card_height * 3 + 20), 
                     (155, 89, 182), 2)
        
        cv2.putText(frame, "CALORIES", (width - card_width - card_padding + 15, card_y + card_height * 2 + 45),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1)
        cv2.putText(frame, f"{stats['calories']:.1f}", 
                   (width - card_width - card_padding + 15, card_y + card_height * 2 + 75),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, (155, 89, 182), 2)
        
        # Encode frame
        ret, buffer = cv2.imencode('.jpg', frame)
        if ret:
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    cap.release()

# ============================================
# HTML TEMPLATE WITH ALL FORMS
# ============================================

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Complete AI Fitness Trainer</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #2980b9;
            --primary-dark: #1c5d87;
            --secondary: #27ae60;
            --accent: #8e44ad;
            --light: #f8f9fa;
            --dark: #2c3e50;
            --gray: #95a5a6;
            --border: #e0e0e0;
            --shadow: rgba(0, 0, 0, 0.1);
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: var(--dark);
            line-height: 1.6;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        /* Navigation */
        .nav-tabs {
            display: flex;
            background: white;
            border-radius: 12px;
            overflow: hidden;
            margin-bottom: 25px;
            box-shadow: 0 4px 20px var(--shadow);
        }
        
        .nav-tab {
            flex: 1;
            padding: 18px;
            text-align: center;
            font-weight: 600;
            cursor: pointer;
            border: none;
            background: white;
            color: var(--gray);
            transition: all 0.3s;
            font-size: 1em;
        }
        
        .nav-tab:hover {
            background: var(--light);
        }
        
        .nav-tab.active {
            background: var(--primary);
            color: white;
        }
        
        /* Content Panels */
        .content-panel {
            display: none;
            background: white;
            border-radius: 16px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 8px 30px var(--shadow);
            animation: fadeIn 0.5s ease;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .content-panel.active {
            display: block;
        }
        
        /* Dashboard Panel */
        .dashboard-grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 30px;
        }
        
        @media (max-width: 1024px) {
            .dashboard-grid {
                grid-template-columns: 1fr;
            }
        }
        
        .camera-section {
            background: white;
            border-radius: 16px;
            overflow: hidden;
            box-shadow: 0 8px 30px var(--shadow);
        }
        
        .camera-header {
            padding: 20px;
            border-bottom: 1px solid var(--border);
            background: linear-gradient(to right, var(--primary), var(--primary-dark));
            color: white;
        }
        
        .camera-feed {
            position: relative;
            background: #000;
        }
        
        .camera-feed img {
            width: 100%;
            height: 500px;
            object-fit: contain;
            display: block;
        }
        
        .stats-panel {
            background: white;
            border-radius: 16px;
            padding: 30px;
            box-shadow: 0 8px 30px var(--shadow);
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: var(--light);
            border-radius: 12px;
            padding: 25px;
            border-left: 4px solid var(--primary);
        }
        
        .stat-card:nth-child(2) { border-left-color: var(--secondary); }
        .stat-card:nth-child(3) { border-left-color: var(--accent); }
        
        .stat-label {
            font-size: 0.9em;
            color: var(--gray);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 8px;
        }
        
        .stat-value {
            font-size: 2.5em;
            font-weight: 700;
            color: var(--dark);
        }
        
        /* Forms */
        .form-section {
            background: var(--light);
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 25px;
        }
        
        .form-section h3 {
            color: var(--primary);
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid var(--border);
        }
        
        .form-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        .form-label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
            color: var(--dark);
        }
        
        .form-input {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid var(--border);
            border-radius: 8px;
            font-family: 'Inter', sans-serif;
            font-size: 1em;
            transition: border 0.3s;
        }
        
        .form-input:focus {
            outline: none;
            border-color: var(--primary);
        }
        
        .form-select {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid var(--border);
            border-radius: 8px;
            font-family: 'Inter', sans-serif;
            font-size: 1em;
            background: white;
        }
        
        .btn {
            padding: 14px 28px;
            border: none;
            border-radius: 10px;
            font-family: 'Inter', sans-serif;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            display: inline-flex;
            align-items: center;
            gap: 10px;
        }
        
        .btn-primary {
            background: linear-gradient(to right, var(--primary), var(--primary-dark));
            color: white;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(41, 128, 185, 0.3);
        }
        
        .btn-secondary {
            background: white;
            color: var(--dark);
            border: 2px solid var(--border);
        }
        
        .btn-secondary:hover {
            background: var(--light);
            border-color: var(--primary);
        }
        
        /* Workout Plans */
        .plan-cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 25px;
            margin-top: 20px;
        }
        
        .plan-card {
            background: white;
            border-radius: 12px;
            padding: 25px;
            border: 2px solid var(--border);
            transition: transform 0.3s, box-shadow 0.3s;
        }
        
        .plan-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 30px var(--shadow);
            border-color: var(--primary);
        }
        
        .plan-card.active {
            border-color: var(--secondary);
            background: linear-gradient(135deg, #f8fff8 0%, #ffffff 100%);
        }
        
        .plan-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        
        .plan-name {
            font-size: 1.3em;
            font-weight: 600;
            color: var(--dark);
        }
        
        .plan-badge {
            background: var(--secondary);
            color: white;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: 600;
        }
        
        /* Exercise Library */
        .exercise-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
            gap: 25px;
            margin-top: 20px;
        }
        
        .exercise-card {
            background: white;
            border-radius: 12px;
            padding: 25px;
            border: 2px solid var(--border);
        }
        
        .exercise-header {
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 15px;
        }
        
        .exercise-icon {
            width: 50px;
            height: 50px;
            background: linear-gradient(135deg, var(--primary), var(--accent));
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 1.5em;
        }
        
        .exercise-name {
            font-size: 1.2em;
            font-weight: 600;
            color: var(--dark);
        }
        
        .exercise-category {
            font-size: 0.9em;
            color: var(--gray);
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        /* Progress Charts */
        .progress-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 25px;
            margin-top: 20px;
        }
        
        .progress-card {
            background: white;
            border-radius: 12px;
            padding: 25px;
            border: 2px solid var(--border);
        }
        
        .progress-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        
        .progress-title {
            font-size: 1.1em;
            font-weight: 600;
            color: var(--dark);
        }
        
        .progress-bar {
            height: 10px;
            background: var(--border);
            border-radius: 5px;
            overflow: hidden;
            margin: 15px 0;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(to right, var(--primary), var(--accent));
            border-radius: 5px;
        }
        
        /* Diet Plan */
        .meal-plan {
            background: white;
            border-radius: 12px;
            padding: 25px;
            margin-top: 20px;
            border: 2px solid var(--border);
        }
        
        .meal-time {
            font-weight: 600;
            color: var(--primary);
            margin: 15px 0 8px 0;
            padding-bottom: 5px;
            border-bottom: 1px solid var(--border);
        }
        
        /* History Table */
        .history-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 20px var(--shadow);
        }
        
        .history-table th {
            background: var(--primary);
            color: white;
            padding: 15px;
            text-align: left;
            font-weight: 600;
        }
        
        .history-table td {
            padding: 12px 15px;
            border-bottom: 1px solid var(--border);
        }
        
        .history-table tr:hover {
            background: var(--light);
        }
        
        /* Modal */
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.5);
            z-index: 1000;
            align-items: center;
            justify-content: center;
        }
        
        .modal.active {
            display: flex;
        }
        
        .modal-content {
            background: white;
            border-radius: 16px;
            padding: 40px;
            max-width: 500px;
            width: 90%;
            max-height: 90vh;
            overflow-y: auto;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 25px;
        }
        
        .modal-title {
            font-size: 1.5em;
            font-weight: 600;
            color: var(--dark);
        }
        
        .modal-close {
            background: none;
            border: none;
            font-size: 1.5em;
            cursor: pointer;
            color: var(--gray);
        }
        
        /* Responsive */
        @media (max-width: 768px) {
            .nav-tabs {
                flex-direction: column;
            }
            
            .dashboard-grid {
                grid-template-columns: 1fr;
            }
            
            .form-grid {
                grid-template-columns: 1fr;
            }
            
            .plan-cards,
            .exercise-grid,
            .progress-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Navigation Tabs -->
        <div class="nav-tabs">
            <button class="nav-tab active" onclick="showPanel('dashboard')">🏠 Dashboard</button>
            <button class="nav-tab" onclick="showPanel('workout')">💪 Workout Plans</button>
            <button class="nav-tab" onclick="showPanel('diet')">🥗 Diet Plans</button>
            <button class="nav-tab" onclick="showPanel('exercise')">📚 Exercise Library</button>
            <button class="nav-tab" onclick="showPanel('progress')">📈 Progress Tracking</button>
            <button class="nav-tab" onclick="showPanel('history')">📊 History</button>
        </div>
        
        <!-- Dashboard Panel -->
        <div id="dashboard" class="content-panel active">
            <div class="dashboard-grid">
                <!-- Camera Section -->
                <div class="camera-section">
                    <div class="camera-header">
                        <h3>Live Pose Detection</h3>
                    </div>
                    <div class="camera-feed">
                        <img src="/video_feed" alt="Live Camera Feed" id="cameraFeed">
                    </div>
                </div>
                
                <!-- Stats Panel -->
                <div class="stats-panel">
                    <h3 style="margin-bottom: 25px;">Live Stats</h3>
                    <div class="stats-grid">
                        <div class="stat-card">
                            <div class="stat-label">Reps Completed</div>
                            <div class="stat-value" id="repsCounter">0</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Form Accuracy</div>
                            <div class="stat-value" id="accuracyCounter">0%</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Calories Burned</div>
                            <div class="stat-value" id="caloriesCounter">0</div>
                        </div>
                    </div>
                    
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-top: 20px;">
                        <button class="btn btn-primary" onclick="startWorkout()">
                            ▶ Start Workout
                        </button>
                        <button class="btn btn-secondary" onclick="resetStats()">
                            ↻ Reset
                        </button>
                        <button class="btn btn-secondary" onclick="showModal('logWorkoutModal')">
                            📝 Log Workout
                        </button>
                        <button class="btn btn-primary" onclick="showModal('logDietModal')">
                            🥗 Log Meal
                        </button>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Workout Plans Panel -->
        <div id="workout" class="content-panel">
            <h2 style="margin-bottom: 25px;">Workout Plans</h2>
            
            <div class="plan-cards">
                <div class="plan-card active" id="beginnerPlan">
                    <div class="plan-header">
                        <div class="plan-name">Beginner Full Body</div>
                        <div class="plan-badge">Recommended</div>
                    </div>
                    <p style="color: var(--gray); margin-bottom: 20px;">Perfect for beginners starting their fitness journey</p>
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                            <span>Duration:</span>
                            <span style="font-weight: 600;">20-25 minutes</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span>Frequency:</span>
                            <span style="font-weight: 600;">3x per week</span>
                        </div>
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" onclick="selectWorkoutPlan('beginner')">
                        Select This Plan
                    </button>
                </div>
                
                <div class="plan-card" id="intermediatePlan">
                    <div class="plan-header">
                        <div class="plan-name">Intermediate Strength</div>
                        <div class="plan-badge">Advanced</div>
                    </div>
                    <p style="color: var(--gray); margin-bottom: 20px;">Build strength and muscle with compound exercises</p>
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                            <span>Duration:</span>
                            <span style="font-weight: 600;">45-50 minutes</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span>Frequency:</span>
                            <span style="font-weight: 600;">4x per week</span>
                        </div>
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" onclick="selectWorkoutPlan('intermediate')">
                        Select This Plan
                    </button>
                </div>
                
                <div class="plan-card" id="advancedPlan">
                    <div class="plan-header">
                        <div class="plan-name">Advanced Hypertrophy</div>
                        <div class="plan-badge">Pro</div>
                    </div>
                    <p style="color: var(--gray); margin-bottom: 20px;">Maximize muscle growth with advanced techniques</p>
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                            <span>Duration:</span>
                            <span style="font-weight: 600;">60 minutes</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span>Frequency:</span>
                            <span style="font-weight: 600;">5x per week</span>
                        </div>
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" onclick="selectWorkoutPlan('advanced')">
                        Select This Plan
                    </button>
                </div>
            </div>
            
            <!-- Current Workout Details -->
            <div class="form-section" id="currentWorkoutDetails" style="margin-top: 30px;">
                <h3>Current Workout Plan: <span id="currentPlanName">Beginner Full Body</span></h3>
                <div id="workoutExercises">
                    <!-- Exercises will be loaded here -->
                </div>
            </div>
            
            <!-- Custom Workout Form -->
            <div class="form-section" style="margin-top: 30px;">
                <h3>Create Custom Workout</h3>
                <div class="form-grid">
                    <div class="form-group">
                        <label class="form-label">Workout Name</label>
                        <input type="text" class="form-input" id="customWorkoutName" placeholder="e.g., Morning Routine">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Select Exercise</label>
                        <select class="form-select" id="exerciseSelect">
                            <option value="">Select an exercise</option>
                            <option value="Bicep Curls">Bicep Curls</option>
                            <option value="Push-ups">Push-ups</option>
                            <option value="Squats">Squats</option>
                            <option value="Plank">Plank</option>
                            <option value="Lunges">Lunges</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label class="form-label">Sets</label>
                        <input type="number" class="form-input" id="exerciseSets" min="1" max="10" value="3">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Reps/Duration</label>
                        <input type="text" class="form-input" id="exerciseReps" placeholder="e.g., 10 reps or 30 sec">
                    </div>
                </div>
                <button class="btn btn-primary" onclick="addExercise()">+ Add Exercise</button>
                <button class="btn btn-secondary" onclick="saveCustomWorkout()" style="margin-left: 15px;">💾 Save Workout</button>
            </div>
        </div>
        
        <!-- Diet Plans Panel -->
        <div id="diet" class="content-panel">
            <h2 style="margin-bottom: 25px;">Diet & Nutrition Plans</h2>
            
            <div class="plan-cards">
                <div class="plan-card active" id="weightLossPlan">
                    <div class="plan-header">
                        <div class="plan-name">Weight Loss</div>
                        <div class="plan-badge">1800 cal/day</div>
                    </div>
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <span>Protein:</span>
                            <span style="font-weight: 600;">40%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <span>Carbs:</span>
                            <span style="font-weight: 600;">30%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span>Fats:</span>
                            <span style="font-weight: 600;">30%</span>
                        </div>
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" onclick="selectDietPlan('weight_loss')">
                        Select This Plan
                    </button>
                </div>
                
                <div class="plan-card" id="muscleGainPlan">
                    <div class="plan-header">
                        <div class="plan-name">Muscle Gain</div>
                        <div class="plan-badge">2800 cal/day</div>
                    </div>
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <span>Protein:</span>
                            <span style="font-weight: 600;">35%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <span>Carbs:</span>
                            <span style="font-weight: 600;">45%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span>Fats:</span>
                            <span style="font-weight: 600;">20%</span>
                        </div>
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" onclick="selectDietPlan('muscle_gain')">
                        Select This Plan
                    </button>
                </div>
                
                <div class="plan-card" id="maintenancePlan">
                    <div class="plan-header">
                        <div class="plan-name">Maintenance</div>
                        <div class="plan-badge">2200 cal/day</div>
                    </div>
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <span>Protein:</span>
                            <span style="font-weight: 600;">30%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                            <span>Carbs:</span>
                            <span style="font-weight: 600;">40%</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span>Fats:</span>
                            <span style="font-weight: 600;">30%</span>
                        </div>
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" onclick="selectDietPlan('maintenance')">
                        Select This Plan
                    </button>
                </div>
            </div>
            
            <!-- Current Diet Plan Details -->
            <div class="meal-plan" id="currentDietDetails">
                <h3>Current Diet Plan: <span id="currentDietName">Weight Loss</span></h3>
                <div style="margin: 20px 0;">
                    <div class="meal-time">Breakfast</div>
                    <p id="dietBreakfast">Greek yogurt with berries (300 cal)</p>
                    
                    <div class="meal-time">Lunch</div>
                    <p id="dietLunch">Grilled chicken salad (450 cal)</p>
                    
                    <div class="meal-time">Dinner</div>
                    <p id="dietDinner">Baked fish with vegetables (400 cal)</p>
                    
                    <div class="meal-time">Snacks</div>
                    <p id="dietSnacks">Apple, almonds (250 cal)</p>
                </div>
                
                <div style="background: var(--light); padding: 20px; border-radius: 10px; margin-top: 20px;">
                    <h4 style="margin-bottom: 10px;">Nutrition Tips</h4>
                    <div id="dietTips">
                        <p>• Drink 2L water daily</p>
                        <p>• Avoid sugary drinks</p>
                        <p>• Include protein in every meal</p>
                    </div>
                </div>
            </div>
            
            <!-- Daily Nutrition Tracker -->
            <div class="form-section" style="margin-top: 30px;">
                <h3>Daily Nutrition Tracker</h3>
                <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 25px;">
                    <div style="text-align: center;">
                        <div style="font-size: 1.2em; font-weight: 600; color: var(--primary);" id="dailyCalories">0</div>
                        <div style="font-size: 0.9em; color: var(--gray);">Calories</div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 1.2em; font-weight: 600; color: var(--secondary);" id="dailyProtein">0g</div>
                        <div style="font-size: 0.9em; color: var(--gray);">Protein</div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 1.2em; font-weight: 600; color: var(--accent);" id="dailyCarbs">0g</div>
                        <div style="font-size: 0.9em; color: var(--gray);">Carbs</div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 1.2em; font-weight: 600; color: var(--primary-dark);" id="dailyFats">0g</div>
                        <div style="font-size: 0.9em; color: var(--gray);">Fats</div>
                    </div>
                </div>
                
                <div class="progress-bar">
                    <div class="progress-fill" id="calorieProgress" style="width: 0%"></div>
                </div>
                <div style="display: flex; justify-content: space-between; margin-top: 10px; font-size: 0.9em; color: var(--gray);">
                    <span>0 cal</span>
                    <span id="calorieGoal">1800 cal</span>
                </div>
            </div>
        </div>
        
        <!-- Exercise Library Panel -->
        <div id="exercise" class="content-panel">
            <h2 style="margin-bottom: 25px;">Exercise Library</h2>
            
            <div class="exercise-grid" id="exerciseLibrary">
                <!-- Exercises will be loaded here -->
            </div>
            
            <!-- Exercise Details Modal -->
            <div class="modal" id="exerciseModal">
                <div class="modal-content">
                    <div class="modal-header">
                        <div class="modal-title" id="exerciseModalTitle">Exercise Details</div>
                        <button class="modal-close" onclick="closeModal('exerciseModal')">×</button>
                    </div>
                    <div id="exerciseModalContent">
                        <!-- Content will be loaded here -->
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Progress Tracking Panel -->
        <div id="progress" class="content-panel">
            <h2 style="margin-bottom: 25px;">Progress Tracking</h2>
            
            <div class="progress-grid">
                <div class="progress-card">
                    <div class="progress-header">
                        <div class="progress-title">Weight Progress</div>
                        <div class="progress-value" id="currentWeight">70 kg</div>
                    </div>
                    <div class="progress-bar">
                        <div class="progress-fill" id="weightProgress" style="width: 50%"></div>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 10px; font-size: 0.9em; color: var(--gray);">
                        <span>Start: 75 kg</span>
                        <span>Goal: 65 kg</span>
                    </div>
                </div>
                
                <div class="progress-card">
                    <div class="progress-header">
                        <div class="progress-title">Body Fat %</div>
                        <div class="progress-value" id="currentBodyFat">18%</div>
                    </div>
                    <div class="progress-bar">
                        <div class="progress-fill" id="fatProgress" style="width: 60%"></div>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 10px; font-size: 0.9em; color: var(--gray);">
                        <span>Start: 22%</span>
                        <span>Goal: 15%</span>
                    </div>
                </div>
                
                <div class="progress-card">
                    <div class="progress-header">
                        <div class="progress-title">Workout Consistency</div>
                        <div class="progress-value" id="consistency">85%</div>
                    </div>
                    <div class="progress-bar">
                        <div class="progress-fill" id="consistencyProgress" style="width: 85%"></div>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 10px; font-size: 0.9em; color: var(--gray);">
                        <span>This Month</span>
                        <span>Goal: 90%</span>
                    </div>
                </div>
                
                <div class="progress-card">
                    <div class="progress-header">
                        <div class="progress-title">Total Workouts</div>
                        <div class="progress-value" id="totalWorkouts">24</div>
                    </div>
                    <div class="progress-bar">
                        <div class="progress-fill" id="workoutProgress" style="width: 80%"></div>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-top: 10px; font-size: 0.9em; color: var(--gray);">
                        <span>This Year</span>
                        <span>Goal: 30</span>
                    </div>
                </div>
            </div>
            
            <!-- Progress Update Form -->
            <div class="form-section" style="margin-top: 30px;">
                <h3>Update Progress</h3>
                <div class="form-grid">
                    <div class="form-group">
                        <label class="form-label">Current Weight (kg)</label>
                        <input type="number" class="form-input" id="updateWeight" step="0.1" value="70">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Body Fat %</label>
                        <input type="number" class="form-input" id="updateBodyFat" step="0.1" value="18">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Muscle Mass (kg)</label>
                        <input type="number" class="form-input" id="updateMuscleMass" step="0.1" value="55">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Date</label>
                        <input type="date" class="form-input" id="updateDate" value="{{ today }}">
                    </div>
                </div>
                <button class="btn btn-primary" onclick="updateProgress()">💾 Update Progress</button>
            </div>
        </div>
        
        <!-- History Panel -->
        <div id="history" class="content-panel">
            <h2 style="margin-bottom: 25px;">Workout & Diet History</h2>
            
            <div style="margin-bottom: 25px;">
                <button class="btn btn-secondary" onclick="loadWorkoutHistory()">Show Workout History</button>
                <button class="btn btn-secondary" onclick="loadDietHistory()" style="margin-left: 15px;">Show Diet History</button>
                <button class="btn btn-primary" onclick="loadProgressHistory()" style="margin-left: 15px;">Show Progress History</button>
            </div>
            
            <div id="historyContent">
                <table class="history-table" id="historyTable">
                    <!-- History will be loaded here -->
                </table>
            </div>
        </div>
        
        <!-- Modals -->
        <div class="modal" id="logWorkoutModal">
            <div class="modal-content">
                <div class="modal-header">
                    <div class="modal-title">Log Workout</div>
                    <button class="modal-close" onclick="closeModal('logWorkoutModal')">×</button>
                </div>
                <div class="form-group">
                    <label class="form-label">Workout Type</label>
                    <select class="form-select" id="logWorkoutType">
                        <option value="Bicep Curls">Bicep Curls</option>
                        <option value="Push-ups">Push-ups</option>
                        <option value="Squats">Squats</option>
                        <option value="Full Body">Full Body</option>
                        <option value="Cardio">Cardio</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">Reps/Duration</label>
                    <input type="text" class="form-input" id="logWorkoutReps" placeholder="e.g., 30 reps or 45 min">
                </div>
                <div class="form-group">
                    <label class="form-label">Calories Burned</label>
                    <input type="number" class="form-input" id="logWorkoutCalories" step="0.1" value="0">
                </div>
                <button class="btn btn-primary" style="width: 100%; margin-top: 20px;" onclick="logWorkout()">
                    💾 Log Workout
                </button>
            </div>
        </div>
        
        <div class="modal" id="logDietModal">
            <div class="modal-content">
                <div class="modal-header">
                    <div class="modal-title">Log Meal</div>
                    <button class="modal-close" onclick="closeModal('logDietModal')">×</button>
                </div>
                <div class="form-group">
                    <label class="form-label">Meal Type</label>
                    <select class="form-select" id="logMealType">
                        <option value="Breakfast">Breakfast</option>
                        <option value="Lunch">Lunch</option>
                        <option value="Dinner">Dinner</option>
                        <option value="Snack">Snack</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">Food Description</label>
                    <input type="text" class="form-input" id="logFood" placeholder="e.g., Grilled chicken salad">
                </div>
                <div class="form-grid">
                    <div class="form-group">
                        <label class="form-label">Calories</label>
                        <input type="number" class="form-input" id="logCalories" step="1" value="0">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Protein (g)</label>
                        <input type="number" class="form-input" id="logProtein" step="0.1" value="0">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Carbs (g)</label>
                        <input type="number" class="form-input" id="logCarbs" step="0.1" value="0">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Fats (g)</label>
                        <input type="number" class="form-input" id="logFats" step="0.1" value="0">
                    </div>
                </div>
                <button class="btn btn-primary" style="width: 100%; margin-top: 20px;" onclick="logMeal()">
                    💾 Log Meal
                </button>
            </div>
        </div>
    </div>
    
    <script>
        // Global state
        let currentWorkoutPlan = 'beginner';
        let currentDietPlan = 'weight_loss';
        let workoutActive = false;
        let customExercises = [];
        let exerciseData = [];
        
        // Show panel function
        function showPanel(panelId) {
            // Hide all panels
            document.querySelectorAll('.content-panel').forEach(panel => {
                panel.classList.remove('active');
            });
            
            // Remove active from all tabs
            document.querySelectorAll('.nav-tab').forEach(tab => {
                tab.classList.remove('active');
            });
            
            // Show selected panel
            document.getElementById(panelId).classList.add('active');
            
            // Activate corresponding tab
            document.querySelectorAll('.nav-tab').forEach(tab => {
                if (tab.textContent.includes(getTabName(panelId))) {
                    tab.classList.add('active');
                }
            });
            
            // Load panel-specific data
            if (panelId === 'exercise') {
                loadExerciseLibrary();
            } else if (panelId === 'workout') {
                loadWorkoutDetails();
            } else if (panelId === 'diet') {
                loadDietDetails();
            } else if (panelId === 'progress') {
                loadProgressData();
            }
        }
        
        function getTabName(panelId) {
            const names = {
                'dashboard': 'Dashboard',
                'workout': 'Workout',
                'diet': 'Diet',
                'exercise': 'Exercise',
                'progress': 'Progress',
                'history': 'History'
            };
            return names[panelId] || '';
        }
        
        // Modal functions
        function showModal(modalId) {
            document.getElementById(modalId).classList.add('active');
        }
        
        function closeModal(modalId) {
            document.getElementById(modalId).classList.remove('active');
        }
        
        // Update stats from server
        function updateStats() {
            fetch('/get_stats')
                .then(response => response.json())
                .then(data => {
                    // Update counters
                    document.getElementById('repsCounter').textContent = data.reps;
                    document.getElementById('accuracyCounter').textContent = data.accuracy + '%';
                    document.getElementById('caloriesCounter').textContent = data.calories.toFixed(1);
                    document.getElementById('dailyCalories').textContent = data.daily_calories;
                    document.getElementById('dailyProtein').textContent = data.daily_protein + 'g';
                    document.getElementById('dailyCarbs').textContent = data.daily_carbs + 'g';
                    document.getElementById('dailyFats').textContent = data.daily_fats + 'g';
                    document.getElementById('currentWeight').textContent = data.current_weight + ' kg';
                    document.getElementById('currentBodyFat').textContent = data.current_body_fat + '%';
                    
                    // Update progress bars
                    const calorieGoal = currentDietPlan === 'weight_loss' ? 1800 : 
                                     currentDietPlan === 'muscle_gain' ? 2800 : 2200;
                    const caloriePercent = Math.min(100, (data.daily_calories / calorieGoal) * 100);
                    document.getElementById('calorieProgress').style.width = caloriePercent + '%';
                    document.getElementById('calorieGoal').textContent = calorieGoal + ' cal';
                    
                    // Update weight progress
                    const weightPercent = Math.max(0, Math.min(100, (75 - data.current_weight) / 10 * 100));
                    document.getElementById('weightProgress').style.width = weightPercent + '%';
                    
                    // Update body fat progress
                    const fatPercent = Math.max(0, Math.min(100, (22 - data.current_body_fat) / 7 * 100));
                    document.getElementById('fatProgress').style.width = fatPercent + '%';
                })
                .catch(err => {
                    console.error('Error updating stats:', err);
                });
        }
        
        // Workout functions
        function startWorkout() {
            if (!workoutActive) {
                workoutActive = true;
                alert('Workout started! Perform exercises in front of camera.');
            }
        }
        
        function resetStats() {
            fetch('/reset_stats')
                .then(() => {
                    updateStats();
                    alert('Stats reset successfully!');
                });
        }
        
        function selectWorkoutPlan(plan) {
            currentWorkoutPlan = plan;
            
            // Update UI
            document.querySelectorAll('.plan-card').forEach(card => {
                card.classList.remove('active');
            });
            document.getElementById(plan + 'Plan').classList.add('active');
            
            // Load plan details
            fetch('/get_workout_plan?plan=' + plan)
                .then(response => response.json())
                .then(data => {
                    document.getElementById('currentPlanName').textContent = data.name;
                    
                    let exercisesHtml = '';
                    data.exercises.forEach((ex, index) => {
                        exercisesHtml += `
                            <div style="background: white; padding: 15px; border-radius: 8px; margin-bottom: 10px; border-left: 4px solid var(--primary);">
                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                    <div>
                                        <strong>${ex.name}</strong>
                                        <div style="font-size: 0.9em; color: var(--gray); margin-top: 5px;">
                                            Sets: ${ex.sets} | ${ex.reps ? 'Reps: ' + ex.reps : 'Duration: ' + ex.duration + ' sec'}
                                            | Rest: ${ex.rest} sec
                                        </div>
                                    </div>
                                    <button class="btn btn-secondary" style="padding: 5px 15px; font-size: 0.9em;" onclick="startExercise('${ex.name}')">
                                        Start
                                    </button>
                                </div>
                            </div>
                        `;
                    });
                    
                    document.getElementById('workoutExercises').innerHTML = exercisesHtml;
                });
        }
        
        function addExercise() {
            const name = document.getElementById('exerciseSelect').value;
            const sets = document.getElementById('exerciseSets').value;
            const reps = document.getElementById('exerciseReps').value;
            
            if (!name) {
                alert('Please select an exercise');
                return;
            }
            
            customExercises.push({
                name: name,
                sets: sets,
                reps: reps
            });
            
            alert('Exercise added to custom workout!');
            
            // Clear form
            document.getElementById('exerciseSelect').value = '';
            document.getElementById('exerciseReps').value = '';
        }
        
        function saveCustomWorkout() {
            const name = document.getElementById('customWorkoutName').value;
            
            if (!name || customExercises.length === 0) {
                alert('Please enter workout name and add exercises');
                return;
            }
            
            fetch('/save_custom_workout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    name: name,
                    exercises: customExercises
                })
            })
            .then(response => response.json())
            .then(data => {
                alert('Custom workout saved successfully!');
                customExercises = [];
                document.getElementById('customWorkoutName').value = '';
            });
        }
        
        // Diet functions
        function selectDietPlan(plan) {
            currentDietPlan = plan;
            
            // Update UI
            document.querySelectorAll('.plan-card').forEach(card => {
                card.classList.remove('active');
            });
            document.getElementById(plan.replace('_', '') + 'Plan').classList.add('active');
            
            // Load diet details
            fetch('/get_diet_plan?plan=' + plan)
                .then(response => response.json())
                .then(data => {
                    document.getElementById('currentDietName').textContent = data.name;
                    document.getElementById('dietBreakfast').textContent = data.meals.breakfast;
                    document.getElementById('dietLunch').textContent = data.meals.lunch;
                    document.getElementById('dietDinner').textContent = data.meals.dinner;
                    document.getElementById('dietSnacks').textContent = data.meals.snacks;
                    
                    let tipsHtml = '';
                    data.tips.forEach(tip => {
                        tipsHtml += `<p>• ${tip}</p>`;
                    });
                    document.getElementById('dietTips').innerHTML = tipsHtml;
                });
        }
        
        // Exercise library functions
        function loadExerciseLibrary() {
            fetch('/get_exercises')
                .then(response => response.json())
                .then(data => {
                    exerciseData = data;
                    let html = '';
                    
                    data.forEach(exercise => {
                        html += `
                            <div class="exercise-card" onclick="showExerciseDetails('${exercise.name}')">
                                <div class="exercise-header">
                                    <div class="exercise-icon">${exercise.name.charAt(0)}</div>
                                    <div>
                                        <div class="exercise-name">${exercise.name}</div>
                                        <div class="exercise-category">${exercise.category}</div>
                                    </div>
                                </div>
                                <p style="color: var(--gray); margin-top: 10px;">${exercise.description}</p>
                                <div style="margin-top: 15px; padding: 10px; background: var(--light); border-radius: 8px;">
                                    <div style="font-size: 0.9em;">Muscle Group: <strong>${exercise.muscle_group}</strong></div>
                                </div>
                            </div>
                        `;
                    });
                    
                    document.getElementById('exerciseLibrary').innerHTML = html;
                });
        }
        
        function showExerciseDetails(exerciseName) {
            const exercise = exerciseData.find(e => e.name === exerciseName);
            if (!exercise) return;
            
            document.getElementById('exerciseModalTitle').textContent = exercise.name;
            
            const content = `
                <div>
                    <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 20px;">
                        <div class="exercise-icon">${exercise.name.charAt(0)}</div>
                        <div>
                            <div style="font-size: 1.2em; font-weight: 600;">${exercise.name}</div>
                            <div style="color: var(--gray);">${exercise.category} • ${exercise.muscle_group}</div>
                        </div>
                    </div>
                    
                    <div style="margin-bottom: 20px;">
                        <h4 style="margin-bottom: 10px; color: var(--primary);">Description</h4>
                        <p>${exercise.description}</p>
                    </div>
                    
                    <div style="background: var(--light); padding: 20px; border-radius: 10px; margin-bottom: 20px;">
                        <h4 style="margin-bottom: 10px; color: var(--primary);">How to Perform</h4>
                        <p>1. Start in proper position<br>
                           2. Execute movement with control<br>
                           3. Maintain good form throughout<br>
                           4. Complete recommended sets and reps</p>
                    </div>
                    
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                        <div>
                            <h4 style="margin-bottom: 10px; color: var(--primary);">Recommended</h4>
                            <p>Sets: 3-4<br>Reps: 8-12<br>Rest: 60-90s</p>
                        </div>
                        <div>
                            <h4 style="margin-bottom: 10px; color: var(--primary);">Muscles Worked</h4>
                            <p>Primary: ${exercise.muscle_group}<br>Secondary: Supporting muscles</p>
                        </div>
                    </div>
                    
                    <button class="btn btn-primary" style="width: 100%; margin-top: 25px;" onclick="startExercise('${exercise.name}')">
                        ▶ Start This Exercise
                    </button>
                </div>
            `;
            
            document.getElementById('exerciseModalContent').innerHTML = content;
            showModal('exerciseModal');
        }
        
        // Progress functions
        function loadProgressData() {
            // This would typically load from server
            // For now, we'll use the stats from updateStats()
            updateStats();
        }
        
        function updateProgress() {
            const weight = document.getElementById('updateWeight').value;
            const bodyFat = document.getElementById('updateBodyFat').value;
            const muscleMass = document.getElementById('updateMuscleMass').value;
            const date = document.getElementById('updateDate').value;
            
            fetch('/update_progress', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    weight: weight,
                    body_fat: bodyFat,
                    muscle_mass: muscleMass,
                    date: date
                })
            })
            .then(response => response.json())
            .then(data => {
                alert('Progress updated successfully!');
                updateStats();
            });
        }
        
        // History functions
        function loadWorkoutHistory() {
            fetch('/get_workout_history')
                .then(response => response.json())
                .then(data => {
                    let html = `
                        <table class="history-table">
                            <tr>
                                <th>Date</th>
                                <th>Workout Type</th>
                                <th>Reps/Duration</th>
                                <th>Calories</th>
                                <th>Accuracy</th>
                            </tr>
                    `;
                    
                    data.forEach(workout => {
                        html += `
                            <tr>
                                <td>${workout.date}</td>
                                <td>${workout.workout_type}</td>
                                <td>${workout.reps}</td>
                                <td>${workout.calories}</td>
                                <td>${workout.accuracy}%</td>
                            </tr>
                        `;
                    });
                    
                    html += '</table>';
                    document.getElementById('historyTable').innerHTML = html;
                });
        }
        
        function loadDietHistory() {
            fetch('/get_diet_history')
                .then(response => response.json())
                .then(data => {
                    let html = `
                        <table class="history-table">
                            <tr>
                                <th>Date</th>
                                <th>Meal Type</th>
                                <th>Food</th>
                                <th>Calories</th>
                                <th>Protein</th>
                            </tr>
                    `;
                    
                    data.forEach(meal => {
                        html += `
                            <tr>
                                <td>${meal.date}</td>
                                <td>${meal.meal_type}</td>
                                <td>${meal.food}</td>
                                <td>${meal.calories}</td>
                                <td>${meal.protein}g</td>
                            </tr>
                        `;
                    });
                    
                    html += '</table>';
                    document.getElementById('historyTable').innerHTML = html;
                });
        }
        
        // Logging functions
        function logWorkout() {
            const type = document.getElementById('logWorkoutType').value;
            const reps = document.getElementById('logWorkoutReps').value;
            const calories = document.getElementById('logWorkoutCalories').value;
            
            fetch('/log_workout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    type: type,
                    reps: reps,
                    calories: calories
                })
            })
            .then(response => response.json())
            .then(data => {
                alert('Workout logged successfully!');
                closeModal('logWorkoutModal');
                updateStats();
            });
        }
        
        function logMeal() {
            const mealType = document.getElementById('logMealType').value;
            const food = document.getElementById('logFood').value;
            const calories = document.getElementById('logCalories').value;
            const protein = document.getElementById('logProtein').value;
            const carbs = document.getElementById('logCarbs').value;
            const fats = document.getElementById('logFats').value;
            
            fetch('/log_meal', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    meal_type: mealType,
                    food: food,
                    calories: calories,
                    protein: protein,
                    carbs: carbs,
                    fats: fats
                })
            })
            .then(response => response.json())
            .then(data => {
                alert('Meal logged successfully!');
                closeModal('logDietModal');
                updateStats();
            });
        }
        
        // Helper functions
        function loadWorkoutDetails() {
            selectWorkoutPlan(currentWorkoutPlan);
        }
        
        function loadDietDetails() {
            selectDietPlan(currentDietPlan);
        }
        
        function startExercise(exerciseName) {
            alert(`Starting ${exerciseName}! Stand in front of camera and begin.`);
            showPanel('dashboard');
        }
        
        // Initialize
        window.addEventListener('load', function() {
            // Load initial data
            loadWorkoutDetails();
            loadDietDetails();
            loadExerciseLibrary();
            
            // Start updating stats
            setInterval(updateStats, 2000);
            updateStats();
            
            // Keyboard shortcuts
            document.addEventListener('keydown', function(e) {
                if (e.code === 'Space') {
                    e.preventDefault();
                    if (workoutActive) {
                        fetch('/add_rep').then(() => updateStats());
                    }
                }
                if (e.code === 'Escape') {
                    resetStats();
                }
            });
        });
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    """Main interface with all forms"""
    today = date.today().strftime("%Y-%m-%d")
    return HTML_TEMPLATE.replace("{{ today }}", today)

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/get_stats')
def get_stats():
    return jsonify(stats)

@app.route('/add_rep')
def add_rep():
    stats['reps'] += 1
    stats['total_reps'] += 1
    stats['calories'] = stats['reps'] * 0.2
    
    if stats['current_angle'] < 50:
        stats['accuracy'] = min(100, stats['accuracy'] + 5)
    
    # Log to database
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    today = date.today().strftime("%Y-%m-%d")
    c.execute('''INSERT INTO workouts (user_id, date, workout_type, reps, calories, accuracy, duration)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (current_user_id, today, stats['workout_type'], 1, 0.2, stats['accuracy'], 0))
    conn.commit()
    conn.close()
    
    return jsonify(stats)

@app.route('/reset_stats')
def reset_stats():
    global current_streak, session_start
    stats.update({
        'reps': 0,
        'accuracy': 0,
        'calories': 0,
        'form_status': 'Waiting for user...',
        'current_angle': 180
    })
    current_streak = 0
    session_start = time.time()
    return jsonify(stats)

@app.route('/get_workout_plan')
def get_workout_plan():
    plan = request.args.get('plan', 'beginner')
    return jsonify(workout_plans.get(plan, workout_plans['beginner']))

@app.route('/get_diet_plan')
def get_diet_plan():
    plan = request.args.get('plan', 'weight_loss')
    return jsonify(diet_plans.get(plan, diet_plans['weight_loss']))

@app.route('/get_exercises')
def get_exercises():
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    c.execute("SELECT name, category, description, muscle_group, image_url FROM exercise_library")
    exercises = [{'name': row[0], 'category': row[1], 'description': row[2], 
                  'muscle_group': row[3], 'image_url': row[4]} for row in c.fetchall()]
    conn.close()
    return jsonify(exercises)

@app.route('/save_custom_workout', methods=['POST'])
def save_custom_workout():
    data = request.json
    # In a real app, you would save this to database
    return jsonify({'status': 'success', 'message': 'Workout saved'})

@app.route('/update_progress', methods=['POST'])
def update_progress():
    data = request.json
    stats['current_weight'] = float(data.get('weight', 70))
    stats['current_body_fat'] = float(data.get('body_fat', 18))
    
    # Save to database
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    c.execute('''INSERT INTO progress (user_id, date, weight, body_fat, muscle_mass, measurements)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (current_user_id, data.get('date'), data.get('weight'), 
               data.get('body_fat'), data.get('muscle_mass'), '{}'))
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success'})

@app.route('/log_workout', methods=['POST'])
def log_workout():
    data = request.json
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    today = date.today().strftime("%Y-%m-%d")
    c.execute('''INSERT INTO workouts (user_id, date, workout_type, reps, calories, accuracy, duration)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (current_user_id, today, data['type'], data['reps'], 
               data['calories'], stats['accuracy'], 0))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})

@app.route('/log_meal', methods=['POST'])
def log_meal():
    data = request.json
    stats['daily_calories'] += float(data['calories'])
    stats['daily_protein'] += float(data['protein'])
    stats['daily_carbs'] += float(data['carbs'])
    stats['daily_fats'] += float(data['fats'])
    
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    today = date.today().strftime("%Y-%m-%d")
    c.execute('''INSERT INTO diet_logs (user_id, date, meal_type, food, calories, protein, carbs, fats)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (current_user_id, today, data['meal_type'], data['food'], 
               data['calories'], data['protein'], data['carbs'], data['fats']))
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success', 'stats': stats})

@app.route('/get_workout_history')
def get_workout_history():
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    c.execute('''SELECT date, workout_type, reps, calories, accuracy 
                 FROM workouts WHERE user_id = ? ORDER BY date DESC LIMIT 10''', 
              (current_user_id,))
    workouts = [{'date': row[0], 'workout_type': row[1], 'reps': row[2], 
                 'calories': row[3], 'accuracy': row[4]} for row in c.fetchall()]
    conn.close()
    return jsonify(workouts)

@app.route('/get_diet_history')
def get_diet_history():
    conn = sqlite3.connect('fitness.db')
    c = conn.cursor()
    c.execute('''SELECT date, meal_type, food, calories, protein 
                 FROM diet_logs WHERE user_id = ? ORDER BY date DESC LIMIT 10''', 
              (current_user_id,))
    meals = [{'date': row[0], 'meal_type': row[1], 'food': row[2], 
              'calories': row[3], 'protein': row[4]} for row in c.fetchall()]
    conn.close()
    return jsonify(meals)

if __name__ == '__main__':
    print("=" * 70)
    print("🤖 COMPLETE AI FITNESS TRAINER WITH ALL FORMS")
    print("=" * 70)
    print("📊 FEATURES INCLUDED:")
    print("  ✅ Workout Plans (Beginner, Intermediate, Advanced)")
    print("  ✅ Diet Plans (Weight Loss, Muscle Gain, Maintenance)")
    print("  ✅ Exercise Library with details")
    print("  ✅ Progress Tracking with charts")
    print("  ✅ Workout & Diet History")
    print("  ✅ Real-time Pose Detection")
    print("  ✅ Form Analysis & Rep Counting")
    print("=" * 70)
    print("🌐 Server: http://localhost:5000")
    print("💾 Database: fitness.db created")
    print("📸 Camera: Real-time tracking active")
    print("=" * 70)
    
    app.run(host='127.0.0.1', port=5000, debug=True)