# 🏋️ AI Virtual Trainer Enhanced

An AI-powered fitness assistant that detects human body posture in real-time, counts exercise repetitions, analyzes form accuracy, and provides intelligent feedback using Computer Vision and Machine Learning.

---

## 📌 Project Overview

AI Virtual Trainer Enhanced is a smart fitness application built using Python, Flask, MediaPipe, and OpenCV.  

It uses real-time camera input to:
- Detect body landmarks
- Calculate joint angles
- Count repetitions
- Analyze exercise form
- Provide corrective feedback
- Estimate calories burned
- Suggest workout and diet plans

This project demonstrates practical implementation of AI in healthcare and fitness technology.

---

## 🚀 Features

- 🎥 Real-time pose detection using MediaPipe
- 🔢 Automatic repetition counter
- 📐 Joint angle calculation system
- 🧠 AI-based form correction feedback
- 🔥 Calorie estimation module
- 🥗 Personalized diet planning
- 🏋️ Workout recommendation engine
- 📊 Progress tracking
- 🗄️ SQLite database integration
- 🌐 Web interface using Flask

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|------------|
| Programming Language | Python |
| Backend | Flask |
| Computer Vision | OpenCV |
| Pose Detection | MediaPipe |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |

---

## 📂 Project Structure

```
AI-Virtual-Trainer-Enhanced/
│
├── app.py
├── working_app.py
├── train_model.py
├── requirements.txt
├── config.yaml
├── fitness.db
│
├── models/
│   ├── pose_detector.py
│   ├── exercise_classifier.py
│   ├── workout_recommender.py
│   └── diet_planner.py
│
├── utils/
│   ├── angle_calculator.py
│   ├── counter.py
│   ├── feedback_generator.py
│   └── progress_tracker.py
│
├── templates/
├── static/
└── README.md
```

---

## ⚙️ Installation Guide

### 1️⃣ Clone Repository

```bash
git clone https://github.com/vikas935/AI-Virtual-Trainer-Enhanced.git
cd AI-Virtual-Trainer-Enhanced
```

### 2️⃣ Create Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Run Application

```bash
python app.py
```

Open browser and visit:

```
http://127.0.0.1:5000
```

---

## 🧠 How It Works

1. Camera captures live video feed.
2. MediaPipe detects body landmarks.
3. Joint angles are calculated.
4. Exercise repetitions are counted.
5. AI module evaluates posture accuracy.
6. Real-time feedback is displayed.
7. Calories burned are estimated.
8. Data is stored in SQLite database.

---

## 📊 Use Cases

- Home fitness monitoring
- Gym training assistance
- Rehabilitation monitoring
- Smart fitness applications
- AI-based health solutions

---

## 🔐 Security Note

Sensitive files such as `.env`, API keys, and virtual environments are excluded using `.gitignore`.

---

## 🎯 Future Improvements

- Deep Learning based advanced form detection
- Multi-exercise auto detection
- Cloud deployment (Render / AWS)
- Mobile application integration
- User authentication system
- AI-powered fitness analytics dashboard

---

## 👨‍💻 Author

**Vikas CR**  
AI & Machine Learning Enthusiast  
GitHub: https://github.com/vikas935

---

## ⭐ Support

If you found this project useful, consider giving it a ⭐ on GitHub!