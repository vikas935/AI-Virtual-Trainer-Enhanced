# working_app.py - SIMPLE WORKING VERSION
from flask import Flask, Response, jsonify
import cv2
import threading
import time

app = Flask(__name__)

# Global variables
camera = None
camera_lock = threading.Lock()
stats = {'reps': 0, 'accuracy': 85, 'calories': 0}

def init_camera():
    """Initialize camera once"""
    global camera
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(0)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        time.sleep(2)  # Let camera warm up

def generate_frames():
    """Generate camera frames"""
    init_camera()
    
    while True:
        with camera_lock:
            if camera is None:
                break
            success, frame = camera.read()
        
        if not success:
            break
        
        # Add simple text overlay
        cv2.putText(frame, f"Reps: {stats['reps']}", (20, 40), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, "AI Trainer - Camera WORKING!", (20, 80), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        # Draw a target circle
        height, width = frame.shape[:2]
        cv2.circle(frame, (width//2, height//2), 50, (0, 0, 255), 2)
        cv2.putText(frame, "STAND HERE", (width//2 - 70, height//2 - 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Encode frame
        ret, buffer = cv2.imencode('.jpg', frame)
        if ret:
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        else:
            break

@app.route('/')
def home():
    """Simple home page"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Trainer - WORKING</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                background: linear-gradient(to right, #667eea, #764ba2);
                color: white;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: rgba(255,255,255,0.1);
                padding: 30px;
                border-radius: 20px;
                backdrop-filter: blur(10px);
            }
            h1 {
                text-align: center;
                color: white;
            }
            .video-container {
                background: black;
                border-radius: 10px;
                overflow: hidden;
                margin: 20px 0;
            }
            .controls {
                text-align: center;
                margin: 20px;
            }
            .btn {
                padding: 12px 24px;
                background: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                cursor: pointer;
                margin: 5px;
            }
            .btn:hover {
                background: #45a049;
            }
            .status {
                padding: 10px;
                background: rgba(0,0,0,0.3);
                border-radius: 5px;
                margin: 10px 0;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎥 AI Virtual Trainer - WORKING VERSION</h1>
            
            <div class="status" id="status">
                ✅ Server is running. Camera should appear below.
            </div>
            
            <div class="video-container">
                <img src="/video" width="100%" height="480" alt="Camera Feed">
            </div>
            
            <div class="controls">
                <button class="btn" onclick="addRep()">➕ Add Rep</button>
                <button class="btn" onclick="reset()">🔄 Reset</button>
                <button class="btn" onclick="location.reload()">🔄 Reload Page</button>
            </div>
            
            <div style="text-align: center; margin-top: 20px;">
                <h3>Stats:</h3>
                <p>Reps: <span id="reps">0</span></p>
                <p>Accuracy: <span id="accuracy">85%</span></p>
                <p>Calories: <span id="calories">0</span></p>
            </div>
            
            <div class="status" style="background: rgba(255,193,7,0.2);">
                <strong>If camera doesn't show:</strong>
                <ol>
                    <li>Allow camera permissions when browser asks</li>
                    <li>Refresh the page</li>
                    <li>Make sure no other app is using camera</li>
                </ol>
            </div>
        </div>
        
        <script>
            // Update stats
            function updateStats() {
                fetch('/stats')
                    .then(response => response.json())
                    .then(data => {
                        document.getElementById('reps').textContent = data.reps;
                        document.getElementById('accuracy').textContent = data.accuracy + '%';
                        document.getElementById('calories').textContent = data.calories.toFixed(1);
                    })
                    .catch(err => {
                        console.log('Error:', err);
                    });
            }
            
            function addRep() {
                fetch('/add_rep').then(() => updateStats());
            }
            
            function reset() {
                fetch('/reset').then(() => updateStats());
            }
            
            // Auto-refresh if image fails
            const videoImg = document.querySelector('img[src="/video"]');
            videoImg.onerror = function() {
                console.log('Video stream error, reloading...');
                setTimeout(() => location.reload(), 2000);
            };
            
            // Update stats every 2 seconds
            setInterval(updateStats, 2000);
            updateStats();
            
            // Check camera access
            if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
                navigator.mediaDevices.getUserMedia({ video: true })
                    .then(() => {
                        document.getElementById('status').innerHTML = 
                            '✅ Camera access granted! Stream should appear.';
                    })
                    .catch(err => {
                        document.getElementById('status').innerHTML = 
                            '⚠️ Camera blocked: ' + err.message + 
                            '<br>Please allow camera permissions.';
                    });
            }
        </script>
    </body>
    </html>
    '''

@app.route('/video')
def video():
    """Video stream route"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/stats')
def get_stats():
    return jsonify(stats)

@app.route('/add_rep')
def add_rep():
    stats['reps'] += 1
    stats['calories'] = stats['reps'] * 0.2
    return jsonify(stats)

@app.route('/reset')
def reset():
    stats.update({'reps': 0, 'calories': 0})
    return jsonify(stats)

@app.teardown_appcontext
def close_camera(exception=None):
    """Close camera when app closes"""
    global camera
    if camera is not None:
        camera.release()
        camera = None

if __name__ == '__main__':
    print("=" * 50)
    print("🤖 AI VIRTUAL TRAINER - SIMPLE WORKING VERSION")
    print("=" * 50)
    print("🌐 Open: http://localhost:5000")
    print("📸 Camera will work on HTTP (no SSL needed)")
    print("=" * 50)
    
    # Test camera
    print("Testing camera...")
    test_cam = cv2.VideoCapture(0)
    if test_cam.isOpened():
        print("✅ Camera detected and working!")
        test_cam.release()
    else:
        print("⚠️ Camera not detected. Make sure it's connected.")
    
    # Run app on port 5000 (standard Flask port)
    app.run(host='0.0.0.0', port=5000, debug=True)