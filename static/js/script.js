// AI Virtual Personal Trainer - Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize application
    initApp();
    
    // Setup event listeners
    setupEventListeners();
    
    // Initialize WebRTC for camera access
    initCamera();
    
    // Load initial data
    loadInitialData();
});

// Application State
const AppState = {
    currentView: 'dashboard',
    workoutActive: false,
    currentExercise: null,
    repCount: 0,
    formAccuracy: 0,
    caloriesBurned: 0,
    startTime: null,
    userProfile: null,
    workoutHistory: [],
    feedbackHistory: []
};

// Initialize Application
function initApp() {
    console.log('Initializing AI Virtual Personal Trainer...');
    
    // Check for WebRTC support
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showAlert('Your browser does not support camera access. Please use Chrome, Firefox, or Edge.', 'danger');
        return;
    }
    
    // Check for WebSocket support
    if (!window.WebSocket) {
        showAlert('Your browser does not support WebSockets. Some features may be limited.', 'warning');
    }
    
    // Initialize UI components
    initUIComponents();
    
    // Load user profile from localStorage
    loadUserProfile();
    
    // Initialize charts
    initCharts();
}

// Initialize UI Components
function initUIComponents() {
    // Setup navigation
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const view = this.getAttribute('data-view');
            switchView(view);
            
            // Update active state
            navLinks.forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });
    
    // Setup workout controls
    const startBtn = document.getElementById('start-workout');
    const pauseBtn = document.getElementById('pause-workout');
    const stopBtn = document.getElementById('stop-workout');
    
    if (startBtn) {
        startBtn.addEventListener('click', startWorkout);
    }
    
    if (pauseBtn) {
        pauseBtn.addEventListener('click', pauseWorkout);
    }
    
    if (stopBtn) {
        stopBtn.addEventListener('click', stopWorkout);
    }
    
    // Setup exercise selection
    const exerciseSelect = document.getElementById('exercise-select');
    if (exerciseSelect) {
        exerciseSelect.addEventListener('change', function() {
            AppState.currentExercise = this.value;
            updateExerciseDisplay();
        });
    }
    
    // Setup form submission
    const profileForm = document.getElementById('profile-form');
    if (profileForm) {
        profileForm.addEventListener('submit', saveUserProfile);
    }
    
    const workoutForm = document.getElementById('workout-form');
    if (workoutForm) {
        workoutForm.addEventListener('submit', saveWorkoutPlan);
    }
    
    const dietForm = document.getElementById('diet-form');
    if (dietForm) {
        dietForm.addEventListener('submit', saveDietPlan);
    }
}

// Setup Event Listeners
function setupEventListeners() {
    // Real-time metrics updates
    setInterval(updateRealTimeMetrics, 1000);
    
    // Form validation
    setupFormValidation();
    
    // Keyboard shortcuts
    document.addEventListener('keydown', handleKeyboardShortcuts);
    
    // Window events
    window.addEventListener('beforeunload', handleBeforeUnload);
    window.addEventListener('resize', handleResize);
    
    // Service Worker for offline capability
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/service-worker.js')
            .then(registration => {
                console.log('Service Worker registered:', registration);
            })
            .catch(error => {
                console.log('Service Worker registration failed:', error);
            });
    }
}

// Initialize Camera
async function initCamera() {
    try {
        const constraints = {
            video: {
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: 'user',
                frameRate: { ideal: 30 }
            },
            audio: false
        };
        
        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        const videoElement = document.getElementById('video-feed');
        
        if (videoElement) {
            videoElement.srcObject = stream;
            
            // Wait for video to load
            videoElement.onloadedmetadata = () => {
                console.log('Camera initialized successfully');
                startPoseDetection();
            };
        }
        
        // Handle camera errors
        stream.getTracks().forEach(track => {
            track.onended = () => {
                showAlert('Camera disconnected. Please check your camera connection.', 'warning');
            };
        });
        
    } catch (error) {
        console.error('Camera initialization error:', error);
        showAlert(`Camera error: ${error.message}. Please allow camera access.`, 'danger');
        
        // Show placeholder for camera
        showCameraPlaceholder();
    }
}

// Start Pose Detection
function startPoseDetection() {
    console.log('Starting pose detection...');
    
    // Initialize MediaPipe or other pose detection library
    // This is a placeholder for actual implementation
    setTimeout(() => {
        if (AppState.workoutActive) {
            simulatePoseDetection();
        }
    }, 1000);
}

// Simulate Pose Detection (for demo purposes)
function simulatePoseDetection() {
    if (!AppState.workoutActive) return;
    
    // Simulate angle calculation
    const angle = 90 + Math.random() * 40 - 20; // Random angle around 90 degrees
    
    // Update metrics
    updateExerciseMetrics(angle);
    
    // Generate feedback
    generateFeedback(angle);
    
    // Continue simulation
    setTimeout(simulatePoseDetection, 100);
}

// Update Exercise Metrics
function updateExerciseMetrics(angle) {
    // Update rep count based on angle
    if (angle < 30 && AppState.lastAngle > 160) {
        AppState.repCount++;
        updateRepDisplay();
        playSound('rep');
    }
    
    // Update form accuracy
    const idealAngle = 90;
    const accuracy = 100 - Math.abs(angle - idealAngle);
    AppState.formAccuracy = Math.max(0, Math.min(100, accuracy));
    
    // Update calories (simulated)
    if (AppState.workoutActive) {
        const timeElapsed = (Date.now() - AppState.startTime) / 1000 / 60; // minutes
        AppState.caloriesBurned = Math.round(timeElapsed * 8); // 8 calories per minute
    }
    
    AppState.lastAngle = angle;
    
    // Update UI
    updateMetricsDisplay();
}

// Generate Feedback
function generateFeedback(angle) {
    const feedbackTypes = ['positive', 'corrective', 'warning'];
    const randomType = feedbackTypes[Math.floor(Math.random() * feedbackTypes.length)];
    
    let feedback = '';
    let suggestions = [];
    
    switch (randomType) {
        case 'positive':
            feedback = 'Great form! Keep it up!';
            break;
        case 'corrective':
            if (angle < 80) {
                feedback = 'Try to extend your arm more at the bottom.';
                suggestions = ['Focus on full range of motion', 'Control the descent'];
            } else if (angle > 100) {
                feedback = 'Bring the weight closer to your shoulder at the top.';
                suggestions = ['Squeeze at the top of the movement', 'Focus on muscle contraction'];
            }
            break;
        case 'warning':
            if (Math.abs(angle - 90) > 30) {
                feedback = 'Warning: Poor form detected. Adjust immediately.';
                suggestions = ['Reduce weight if needed', 'Focus on technique over weight'];
            }
            break;
    }
    
    if (feedback) {
        displayFeedback(feedback, randomType, suggestions);
        AppState.feedbackHistory.push({
            timestamp: new Date().toISOString(),
            type: randomType,
            message: feedback,
            suggestions: suggestions
        });
    }
}

// Switch View
function switchView(view) {
    AppState.currentView = view;
    
    // Hide all views
    document.querySelectorAll('.view').forEach(view => {
        view.classList.add('d-none');
    });
    
    // Show selected view
    const targetView = document.getElementById(`${view}-view`);
    if (targetView) {
        targetView.classList.remove('d-none');
        
        // Load view-specific data
        switch (view) {
            case 'dashboard':
                loadDashboardData();
                break;
            case 'workout':
                loadWorkoutData();
                break;
            case 'diet':
                loadDietData();
                break;
            case 'progress':
                loadProgressData();
                break;
            case 'exercises':
                loadExercisesData();
                break;
            case 'profile':
                loadProfileData();
                break;
        }
    }
    
    // Update URL
    history.pushState({ view: view }, '', `#${view}`);
}

// Start Workout
function startWorkout() {
    if (AppState.workoutActive) return;
    
    AppState.workoutActive = true;
    AppState.startTime = Date.now();
    AppState.repCount = 0;
    AppState.formAccuracy = 0;
    AppState.caloriesBurned = 0;
    
    // Update UI
    document.getElementById('start-workout').disabled = true;
    document.getElementById('pause-workout').disabled = false;
    document.getElementById('stop-workout').disabled = false;
    
    // Show workout metrics
    document.getElementById('workout-metrics').classList.remove('d-none');
    
    // Start timer
    startWorkoutTimer();
    
    // Start pose detection
    startPoseDetection();
    
    showAlert('Workout started! Good luck!', 'success');
    
    // Log workout start
    logWorkoutEvent('start');
}

// Pause Workout
function pauseWorkout() {
    AppState.workoutActive = !AppState.workoutActive;
    
    const pauseBtn = document.getElementById('pause-workout');
    if (AppState.workoutActive) {
        pauseBtn.textContent = '⏸️ Pause';
        showAlert('Workout resumed', 'info');
        startPoseDetection();
        logWorkoutEvent('resume');
    } else {
        pauseBtn.textContent = '▶️ Resume';
        showAlert('Workout paused', 'warning');
        logWorkoutEvent('pause');
    }
}

// Stop Workout
function stopWorkout() {
    AppState.workoutActive = false;
    
    // Update UI
    document.getElementById('start-workout').disabled = false;
    document.getElementById('pause-workout').disabled = true;
    document.getElementById('stop-workout').disabled = true;
    
    // Hide workout metrics
    document.getElementById('workout-metrics').classList.add('d-none');
    
    // Calculate workout summary
    const duration = (Date.now() - AppState.startTime) / 1000 / 60; // minutes
    const summary = {
        date: new Date().toISOString(),
        exercise: AppState.currentExercise,
        duration: Math.round(duration),
        reps: AppState.repCount,
        avgAccuracy: Math.round(AppState.formAccuracy),
        calories: AppState.caloriesBurned
    };
    
    // Save workout
    saveWorkout(summary);
    
    // Show summary
    showWorkoutSummary(summary);
    
    // Reset state
    AppState.startTime = null;
    AppState.repCount = 0;
    AppState.formAccuracy = 0;
    AppState.caloriesBurned = 0;
    
    showAlert('Workout completed! Great job!', 'success');
    logWorkoutEvent('stop');
}

// Update Real-time Metrics
function updateRealTimeMetrics() {
    if (!AppState.workoutActive) return;
    
    // Update timer
    updateTimer();
    
    // Update progress bar
    updateProgressBar();
    
    // Update intensity indicator
    updateIntensityIndicator();
}

// Update Timer Display
function updateTimer() {
    if (!AppState.startTime) return;
    
    const elapsed = Date.now() - AppState.startTime;
    const minutes = Math.floor(elapsed / 60000);
    const seconds = Math.floor((elapsed % 60000) / 1000);
    
    const timerElement = document.getElementById('workout-timer');
    if (timerElement) {
        timerElement.textContent = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }
}

// Update Rep Display
function updateRepDisplay() {
    const repElement = document.getElementById('rep-count');
    if (repElement) {
        repElement.textContent = AppState.repCount;
        
        // Add animation
        repElement.classList.add('pulse');
        setTimeout(() => {
            repElement.classList.remove('pulse');
        }, 500);
    }
}

// Update Metrics Display
function updateMetricsDisplay() {
    // Update form accuracy
    const accuracyElement = document.getElementById('form-accuracy');
    if (accuracyElement) {
        accuracyElement.textContent = `${Math.round(AppState.formAccuracy)}%`;
        
        // Color code based on accuracy
        if (AppState.formAccuracy >= 90) {
            accuracyElement.style.color = '#4cc9f0'; // Success color
        } else if (AppState.formAccuracy >= 70) {
            accuracyElement.style.color = '#f8961e'; // Warning color
        } else {
            accuracyElement.style.color = '#f94144'; // Danger color
        }
    }
    
    // Update calories
    const caloriesElement = document.getElementById('calories-burned');
    if (caloriesElement) {
        caloriesElement.textContent = AppState.caloriesBurned;
    }
    
    // Update angle display (for demo)
    const angleElement = document.getElementById('current-angle');
    if (angleElement && AppState.lastAngle) {
        angleElement.textContent = `${Math.round(AppState.lastAngle)}°`;
    }
}

// Display Feedback
function displayFeedback(message, type, suggestions = []) {
    const feedbackElement = document.getElementById('feedback-display');
    if (!feedbackElement) return;
    
    // Create feedback HTML
    let feedbackHTML = `
        <div class="feedback-panel fade-in">
            <div class="feedback-header">
                <div class="feedback-title">Form Feedback</div>
                <div class="feedback-type ${type}">${type.toUpperCase()}</div>
            </div>
            <div class="feedback-content">${message}</div>
    `;
    
    if (suggestions.length > 0) {
        feedbackHTML += `
            <div class="feedback-suggestions">
                <strong>Suggestions:</strong>
                <ul>
                    ${suggestions.map(s => `<li>${s}</li>`).join('')}
                </ul>
            </div>
        `;
    }
    
    feedbackHTML += `</div>`;
    
    // Update feedback display
    feedbackElement.innerHTML = feedbackHTML;
    
    // Add to feedback history
    const historyElement = document.getElementById('feedback-history');
    if (historyElement) {
        const historyItem = document.createElement('div');
        historyItem.className = 'feedback-history-item';
        historyItem.innerHTML = `
            <small>${new Date().toLocaleTimeString()}</small>
            <div>${message}</div>
        `;
        historyElement.prepend(historyItem);
        
        // Limit history length
        if (historyElement.children.length > 10) {
            historyElement.removeChild(historyElement.lastChild);
        }
    }
    
    // Play feedback sound
    playFeedbackSound(type);
}

// Play Sound
function playSound(soundType) {
    // In a real implementation, you would play actual audio files
    console.log(`Playing sound: ${soundType}`);
    
    // For rep count, you could use:
    if (soundType === 'rep') {
        // Play beep sound
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);
        
        oscillator.frequency.value = 800;
        oscillator.type = 'sine';
        
        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1);
        
        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.1);
    }
}

// Play Feedback Sound
function playFeedbackSound(feedbackType) {
    const sounds = {
        positive: 'positive',
        corrective: 'alert',
        warning: 'warning'
    };
    
    if (sounds[feedbackType]) {
        playSound(sounds[feedbackType]);
    }
}

// Show Alert
function showAlert(message, type = 'info') {
    // Remove existing alerts
    const existingAlerts = document.querySelectorAll('.alert');
    existingAlerts.forEach(alert => alert.remove());
    
    // Create alert element
    const alertElement = document.createElement('div');
    alertElement.className = `alert alert-${type} fade-in`;
    alertElement.innerHTML = `
        <div class="alert-icon">
            ${getAlertIcon(type)}
        </div>
        <div class="alert-message">${message}</div>
        <button class="alert-close" onclick="this.parentElement.remove()">&times;</button>
    `;
    
    // Add to page
    const container = document.querySelector('.app-container');
    if (container) {
        container.insertBefore(alertElement, container.firstChild);
    }
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (alertElement.parentElement) {
            alertElement.remove();
        }
    }, 5000);
}

// Get Alert Icon
function getAlertIcon(type) {
    const icons = {
        success: '✓',
        warning: '⚠',
        danger: '✗',
        info: 'ℹ'
    };
    return icons[type] || 'ℹ';
}

// Show Camera Placeholder
function showCameraPlaceholder() {
    const cameraContainer = document.querySelector('.camera-container');
    if (cameraContainer) {
        cameraContainer.innerHTML = `
            <div class="camera-placeholder">
                <div class="placeholder-icon">📷</div>
                <div class="placeholder-text">Camera Not Available</div>
                <button class="btn btn-primary mt-3" onclick="initCamera()">
                    Retry Camera Access
                </button>
            </div>
        `;
    }
}

// Load User Profile
function loadUserProfile() {
    const savedProfile = localStorage.getItem('userProfile');
    if (savedProfile) {
        try {
            AppState.userProfile = JSON.parse(savedProfile);
            updateProfileDisplay();
        } catch (error) {
            console.error('Error loading user profile:', error);
        }
    }
}

// Save User Profile
function saveUserProfile(event) {
    if (event) event.preventDefault();
    
    const profileForm = document.getElementById('profile-form');
    if (!profileForm) return;
    
    const formData = new FormData(profileForm);
    const profile = {
        name: formData.get('name'),
        age: parseInt(formData.get('age')),
        weight: parseFloat(formData.get('weight')),
        height: parseFloat(formData.get('height')),
        gender: formData.get('gender'),
        goal: formData.get('goal'),
        fitnessLevel: formData.get('fitness-level'),
        equipment: Array.from(formData.getAll('equipment')),
        allergies: formData.get('allergies'),
        injuries: formData.get('injuries'),
        dietType: formData.get('diet-type'),
        mealsPerDay: parseInt(formData.get('meals-per-day')),
        activityLevel: formData.get('activity-level'),
        updatedAt: new Date().toISOString()
    };
    
    // Validate
    if (!profile.name || !profile.age || !profile.weight || !profile.height) {
        showAlert('Please fill in all required fields', 'warning');
        return;
    }
    
    // Save to localStorage
    localStorage.setItem('userProfile', JSON.stringify(profile));
    AppState.userProfile = profile;
    
    // Update display
    updateProfileDisplay();
    
    showAlert('Profile saved successfully!', 'success');
    
    // Generate recommendations based on new profile
    generateRecommendations();
}

// Update Profile Display
function updateProfileDisplay() {
    if (!AppState.userProfile) return;
    
    const profile = AppState.userProfile;
    
    // Update profile in header
    const profileName = document.getElementById('profile-name');
    const profileLevel = document.getElementById('profile-level');
    
    if (profileName) profileName.textContent = profile.name;
    if (profileLevel) {
        profileLevel.textContent = profile.fitnessLevel;
        profileLevel.className = `profile-level level-${profile.fitnessLevel.toLowerCase()}`;
    }
    
    // Update form fields
    const form = document.getElementById('profile-form');
    if (form) {
        Object.keys(profile).forEach(key => {
            const input = form.querySelector(`[name="${key}"]`);
            if (input) {
                if (input.type === 'checkbox' && Array.isArray(profile[key])) {
                    // Handle checkboxes
                    profile[key].forEach(value => {
                        const checkbox = form.querySelector(`[value="${value}"]`);
                        if (checkbox) checkbox.checked = true;
                    });
                } else {
                    input.value = profile[key];
                }
            }
        });
    }
}

// Save Workout
function saveWorkout(summary) {
    // Get existing workouts
    let workouts = JSON.parse(localStorage.getItem('workouts') || '[]');
    
    // Add new workout
    workouts.push(summary);
    
    // Keep only last 100 workouts
    if (workouts.length > 100) {
        workouts = workouts.slice(-100);
    }
    
    // Save to localStorage
    localStorage.setItem('workouts', JSON.stringify(workouts));
    
    // Update state
    AppState.workoutHistory = workouts;
    
    // Update progress charts
    updateProgressCharts();
}

// Show Workout Summary
function showWorkoutSummary(summary) {
    const summaryHTML = `
        <div class="workout-summary fade-in">
            <h3>Workout Summary</h3>
            <div class="summary-grid">
                <div class="summary-item">
                    <div class="summary-label">Exercise</div>
                    <div class="summary-value">${summary.exercise || 'Not specified'}</div>
                </div>
                <div class="summary-item">
                    <div class="summary-label">Duration</div>
                    <div class="summary-value">${summary.duration} minutes</div>
                </div>
                <div class="summary-item">
                    <div class="summary-label">Reps</div>
                    <div class="summary-value">${summary.reps}</div>
                </div>
                <div class="summary-item">
                    <div class="summary-label">Avg Form</div>
                    <div class="summary-value">${summary.avgAccuracy}%</div>
                </div>
                <div class="summary-item">
                    <div class="summary-label">Calories</div>
                    <div class="summary-value">${summary.calories}</div>
                </div>
            </div>
            <div class="summary-actions">
                <button class="btn btn-primary" onclick="shareWorkoutSummary()">
                    📤 Share Results
                </button>
                <button class="btn btn-outline" onclick="saveWorkoutPlan()">
                    💾 Save as Template
                </button>
            </div>
        </div>
    `;
    
    const workoutView = document.getElementById('workout-view');
    if (workoutView) {
        workoutView.insertAdjacentHTML('beforeend', summaryHTML);
    }
}

// Initialize Charts
function initCharts() {
    // Initialize progress chart
    initProgressChart();
    
    // Initialize calories chart
    initCaloriesChart();
    
    // Initialize consistency chart
    initConsistencyChart();
}

// Initialize Progress Chart
function initProgressChart() {
    const ctx = document.getElementById('progress-chart');
    if (!ctx) return;
    
    // Sample data - in real app, load from localStorage or API
    const data = {
        labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4', 'Week 5', 'Week 6'],
        datasets: [{
            label: 'Weight (kg)',
            data: [75, 74, 73.5, 73, 72.5, 72],
            borderColor: '#4361ee',
            backgroundColor: 'rgba(67, 97, 238, 0.1)',
            tension: 0.4
        }, {
            label: 'Body Fat %',
            data: [22, 21, 20.5, 20, 19.5, 19],
            borderColor: '#f72585',
            backgroundColor: 'rgba(247, 37, 133, 0.1)',
            tension: 0.4
        }]
    };
    
    new Chart(ctx, {
        type: 'line',
        data: data,
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'top',
                },
                title: {
                    display: true,
                    text: 'Progress Over Time'
                }
            },
            scales: {
                y: {
                    beginAtZero: false
                }
            }
        }
    });
}

// Load Dashboard Data
function loadDashboardData() {
    // Load today's stats
    loadTodayStats();
    
    // Load recent workouts
    loadRecentWorkouts();
    
    // Load recommendations
    loadRecommendations();
}

// Load Today's Stats
function loadTodayStats() {
    const workouts = JSON.parse(localStorage.getItem('workouts') || '[]');
    const today = new Date().toDateString();
    
    const todayWorkouts = workouts.filter(w => {
        const workoutDate = new Date(w.date).toDateString();
        return workoutDate === today;
    });
    
    const stats = {
        workouts: todayWorkouts.length,
        totalReps: todayWorkouts.reduce((sum, w) => sum + (w.reps || 0), 0),
        totalCalories: todayWorkouts.reduce((sum, w) => sum + (w.calories || 0), 0),
        totalTime: todayWorkouts.reduce((sum, w) => sum + (w.duration || 0), 0)
    };
    
    // Update dashboard cards
    updateDashboardCards(stats);
}

// Update Dashboard Cards
function updateDashboardCards(stats) {
    const cards = {
        'workouts-today': stats.workouts,
        'total-reps': stats.totalReps,
        'calories-burned': stats.totalCalories,
        'workout-time': `${stats.totalTime} min`
    };
    
    Object.keys(cards).forEach(cardId => {
        const element = document.getElementById(cardId);
        if (element) {
            element.textContent = cards[cardId];
        }
    });
}

// Generate Recommendations
function generateRecommendations() {
    if (!AppState.userProfile) return;
    
    const profile = AppState.userProfile;
    const recommendations = [];
    
    // Based on goal
    switch (profile.goal) {
        case 'weight_loss':
            recommendations.push({
                title: 'Weight Loss Focus',
                message: 'Aim for 3-4 cardio sessions per week combined with strength training.',
                icon: '⚖️'
            });
            break;
        case 'muscle_gain':
            recommendations.push({
                title: 'Muscle Building',
                message: 'Focus on progressive overload and ensure adequate protein intake.',
                icon: '💪'
            });
            break;
        case 'strength':
            recommendations.push({
                title: 'Strength Training',
                message: 'Prioritize compound movements with lower reps and heavier weights.',
                icon: '🏋️'
            });
            break;
    }
    
    // Based on fitness level
    if (profile.fitnessLevel === 'beginner') {
        recommendations.push({
            title: 'Beginner Tips',
            message: 'Focus on form over weight. Start with 2-3 workouts per week.',
            icon: '🎯'
        });
    }
    
    // Update recommendations display
    updateRecommendationsDisplay(recommendations);
}

// Update Recommendations Display
function updateRecommendationsDisplay(recommendations) {
    const container = document.getElementById('recommendations-container');
    if (!container) return;
    
    container.innerHTML = recommendations.map(rec => `
        <div class="recommendation-card">
            <div class="recommendation-icon">${rec.icon}</div>
            <div class="recommendation-content">
                <div class="recommendation-title">${rec.title}</div>
                <div class="recommendation-message">${rec.message}</div>
            </div>
        </div>
    `).join('');
}

// Handle Keyboard Shortcuts
function handleKeyboardShortcuts(event) {
    // Don't trigger shortcuts when user is typing
    if (event.target.tagName === 'INPUT' || event.target.tagName === 'TEXTAREA') {
        return;
    }
    
    switch (event.key) {
        case ' ':
            // Space to start/pause workout
            event.preventDefault();
            if (AppState.workoutActive) {
                pauseWorkout();
            } else {
                startWorkout();
            }
            break;
            
        case 'Escape':
            // Escape to stop workout
            if (AppState.workoutActive) {
                stopWorkout();
            }
            break;
            
        case '1':
        case '2':
        case '3':
        case '4':
        case '5':
        case '6':
            // Number keys to switch views
            const views = ['dashboard', 'workout', 'diet', 'progress', 'exercises', 'profile'];
            const viewIndex = parseInt(event.key) - 1;
            if (viewIndex < views.length) {
                switchView(views[viewIndex]);
            }
            break;
    }
}

// Handle Before Unload
function handleBeforeUnload(event) {
    if (AppState.workoutActive) {
        event.preventDefault();
        event.returnValue = 'You have an active workout. Are you sure you want to leave?';
    }
}

// Handle Resize
function handleResize() {
    // Adjust UI elements based on screen size
    const isMobile = window.innerWidth < 768;
    
    // Update UI for mobile
    document.body.classList.toggle('mobile-view', isMobile);
}

// Log Workout Event
function logWorkoutEvent(eventType) {
    const logEntry = {
        timestamp: new Date().toISOString(),
        event: eventType,
        exercise: AppState.currentExercise,
        reps: AppState.repCount,
        accuracy: AppState.formAccuracy
    };
    
    console.log('Workout Event:', logEntry);
    
    // In a real app, you might send this to a server
    // For now, just log to console
}

// Share Workout Summary
function shareWorkoutSummary() {
    if (navigator.share) {
        const summary = {
            title: 'My Workout Results',
            text: `Just completed a ${AppState.currentExercise} workout! ${AppState.repCount} reps with ${Math.round(AppState.formAccuracy)}% form accuracy.`,
            url: window.location.href
        };
        
        navigator.share(summary)
            .then(() => console.log('Shared successfully'))
            .catch(error => console.log('Error sharing:', error));
    } else {
        // Fallback: copy to clipboard
        const text = `Workout Results:\nExercise: ${AppState.currentExercise}\nReps: ${AppState.repCount}\nForm Accuracy: ${Math.round(AppState.formAccuracy)}%\nCalories: ${AppState.caloriesBurned}`;
        
        navigator.clipboard.writeText(text)
            .then(() => showAlert('Results copied to clipboard!', 'success'))
            .catch(() => showAlert('Could not copy results', 'warning'));
    }
}

// Export Data
function exportData(format = 'json') {
    const data = {
        profile: AppState.userProfile,
        workouts: AppState.workoutHistory,
        feedback: AppState.feedbackHistory,
        exportedAt: new Date().toISOString()
    };
    
    let content, mimeType, filename;
    
    if (format === 'json') {
        content = JSON.stringify(data, null, 2);
        mimeType = 'application/json';
        filename = `fitness-data-${new Date().toISOString().split('T')[0]}.json`;
    } else if (format === 'csv') {
        // Convert to CSV (simplified)
        const workoutsCSV = data.workouts.map(w => 
            `${w.date},${w.exercise},${w.reps},${w.avgAccuracy},${w.calories}`
        ).join('\n');
        
        content = `Date,Exercise,Reps,Accuracy,Calories\n${workoutsCSV}`;
        mimeType = 'text/csv';
        filename = `workouts-${new Date().toISOString().split('T')[0]}.csv`;
    }
    
    // Create download link
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    showAlert(`Data exported as ${format.toUpperCase()}`, 'success');
}

// Import Data
function importData(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        try {
            const data = JSON.parse(e.target.result);
            
            // Validate data structure
            if (data.profile && data.workouts) {
                // Import data
                if (confirm('Replace existing data with imported data?')) {
                    localStorage.setItem('userProfile', JSON.stringify(data.profile));
                    localStorage.setItem('workouts', JSON.stringify(data.workouts));
                    
                    // Reload application state
                    loadUserProfile();
                    AppState.workoutHistory = data.workouts;
                    
                    showAlert('Data imported successfully!', 'success');
                    location.reload(); // Refresh to apply changes
                }
            } else {
                showAlert('Invalid data format', 'danger');
            }
        } catch (error) {
            showAlert('Error importing data: ' + error.message, 'danger');
        }
    };
    
    reader.readAsText(file);
    
    // Reset file input
    event.target.value = '';
}

// Reset Application Data
function resetData() {
    if (confirm('Are you sure you want to reset all data? This cannot be undone.')) {
        localStorage.clear();
        showAlert('All data has been reset', 'info');
        location.reload();
    }
}

// Check for Updates
function checkForUpdates() {
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.ready.then(registration => {
            registration.update();
        });
    }
    
    // Check for app updates (simplified)
    const lastUpdateCheck = localStorage.getItem('lastUpdateCheck');
    const now = Date.now();
    
    if (!lastUpdateCheck || now - lastUpdateCheck > 86400000) { // 24 hours
        // In a real app, you would check with a server
        console.log('Checking for updates...');
        localStorage.setItem('lastUpdateCheck', now.toString());
    }
}

// Initialize Offline Detection
function initOfflineDetection() {
    window.addEventListener('online', () => {
        showAlert('Back online! Syncing data...', 'success');
        syncData();
    });
    
    window.addEventListener('offline', () => {
        showAlert('You are offline. Some features may be limited.', 'warning');
    });
}

// Sync Data (placeholder)
function syncData() {
    // In a real app, this would sync with a server
    console.log('Syncing data...');
}

// Initialize Analytics (placeholder)
function initAnalytics() {
    // In a real app, you would initialize analytics tracking
    console.log('Analytics initialized');
}

// Error Handling
window.addEventListener('error', function(event) {
    console.error('Application error:', event.error);
    
    // Show user-friendly error message
    showAlert('An error occurred. Please try refreshing the page.', 'danger');
    
    // Log error (in real app, send to error tracking service)
    if (navigator.onLine) {
        // Send error to server
        const errorData = {
            message: event.error.message,
            stack: event.error.stack,
            url: window.location.href,
            timestamp: new Date().toISOString()
        };
        
        // You would typically send this to an error tracking service
        console.log('Error logged:', errorData);
    }
});

// Initialize when DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initApp);
} else {
    initApp();
}

// Make functions available globally
window.startWorkout = startWorkout;
window.pauseWorkout = pauseWorkout;
window.stopWorkout = stopWorkout;
window.switchView = switchView;
window.exportData = exportData;
window.resetData = resetData;
window.shareWorkoutSummary = shareWorkoutSummary;