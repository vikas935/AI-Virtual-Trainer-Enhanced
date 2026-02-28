import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models
import numpy as np
import pandas as pd
import cv2
import mediapipe as mp
import os
import json
import yaml
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load configuration
with open('config.yaml', 'r') as f:
    config = yaml.safe_load(f)

class ExerciseModelTrainer:
    """Trainer for exercise classification and pose estimation models"""
    
    def __init__(self, config):
        self.config = config
        self.model_dir = config['model']['save_dir']
        self.data_dir = config['data']['dir']
        
        # Create directories
        os.makedirs(self.model_dir, exist_ok=True)
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Initialize MediaPipe
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        logger.info("ExerciseModelTrainer initialized")
    
    def extract_landmarks_from_video(self, video_path, max_frames=100):
        """Extract pose landmarks from video file"""
        cap = cv2.VideoCapture(video_path)
        landmarks_sequence = []
        
        frame_count = 0
        while cap.isOpened() and frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Convert BGR to RGB
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image_rgb.flags.writeable = False
            
            # Make detection
            results = self.pose.process(image_rgb)
            
            if results.pose_landmarks:
                frame_landmarks = []
                for landmark in results.pose_landmarks.landmark:
                    # Extract x, y, z coordinates and visibility
                    frame_landmarks.extend([
                        landmark.x, landmark.y, landmark.z, landmark.visibility
                    ])
                landmarks_sequence.append(frame_landmarks)
            else:
                # If no pose detected, add zeros
                landmarks_sequence.append([0] * (33 * 4))  # 33 landmarks * 4 features
            
            frame_count += 1
        
        cap.release()
        
        # Pad or truncate to fixed length
        if len(landmarks_sequence) < max_frames:
            padding = [[0] * (33 * 4) for _ in range(max_frames - len(landmarks_sequence))]
            landmarks_sequence.extend(padding)
        elif len(landmarks_sequence) > max_frames:
            landmarks_sequence = landmarks_sequence[:max_frames]
        
        return np.array(landmarks_sequence)
    
    def extract_landmarks_from_image(self, image_path):
        """Extract pose landmarks from single image"""
        image = cv2.imread(image_path)
        if image is None:
            return None
        
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image_rgb.flags.writeable = False
        
        # Make detection
        results = self.pose.process(image_rgb)
        
        if results.pose_landmarks:
            landmarks = []
            for landmark in results.pose_landmarks.landmark:
                landmarks.extend([
                    landmark.x, landmark.y, landmark.z, landmark.visibility
                ])
            return np.array(landmarks)
        
        return None
    
    def create_lstm_model(self, input_shape, num_classes):
        """Create LSTM model for exercise classification"""
        model = models.Sequential([
            layers.LSTM(256, return_sequences=True, input_shape=input_shape),
            layers.Dropout(0.3),
            layers.BatchNormalization(),
            
            layers.LSTM(128, return_sequences=True),
            layers.Dropout(0.3),
            layers.BatchNormalization(),
            
            layers.LSTM(64),
            layers.Dropout(0.3),
            layers.BatchNormalization(),
            
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.3),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.3),
            layers.Dense(num_classes, activation='softmax')
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy', keras.metrics.Precision(), keras.metrics.Recall()]
        )
        
        return model
    
    def create_cnn_model(self, input_shape, num_classes):
        """Create CNN model for exercise classification"""
        model = models.Sequential([
            layers.Conv1D(64, 3, activation='relu', input_shape=input_shape),
            layers.BatchNormalization(),
            layers.MaxPooling1D(2),
            
            layers.Conv1D(128, 3, activation='relu'),
            layers.BatchNormalization(),
            layers.MaxPooling1D(2),
            
            layers.Conv1D(256, 3, activation='relu'),
            layers.BatchNormalization(),
            layers.GlobalAveragePooling1D(),
            
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(num_classes, activation='softmax')
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def create_hybrid_model(self, input_shape, num_classes):
        """Create hybrid CNN-LSTM model"""
        inputs = layers.Input(shape=input_shape)
        
        # CNN part
        x = layers.Conv1D(64, 3, activation='relu')(inputs)
        x = layers.BatchNormalization()(x)
        x = layers.MaxPooling1D(2)(x)
        
        x = layers.Conv1D(128, 3, activation='relu')(x)
        x = layers.BatchNormalization()(x)
        x = layers.MaxPooling1D(2)(x)
        
        # LSTM part
        x = layers.LSTM(128, return_sequences=True)(x)
        x = layers.Dropout(0.3)(x)
        x = layers.LSTM(64)(x)
        x = layers.Dropout(0.3)(x)
        
        # Dense layers
        x = layers.Dense(128, activation='relu')(x)
        x = layers.Dropout(0.5)(x)
        x = layers.Dense(64, activation='relu')(x)
        x = layers.Dropout(0.5)(x)
        
        outputs = layers.Dense(num_classes, activation='softmax')(x)
        
        model = models.Model(inputs=inputs, outputs=outputs)
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def load_dataset(self, dataset_path):
        """Load dataset from directory structure"""
        X = []
        y = []
        label_map = {}
        
        if not os.path.exists(dataset_path):
            logger.error(f"Dataset path not found: {dataset_path}")
            return None, None, None
        
        # List exercise directories
        exercises = [d for d in os.listdir(dataset_path) 
                    if os.path.isdir(os.path.join(dataset_path, d))]
        
        for idx, exercise in enumerate(exercises):
            label_map[exercise] = idx
            exercise_dir = os.path.join(dataset_path, exercise)
            
            # Process video files
            video_files = [f for f in os.listdir(exercise_dir) 
                          if f.endswith(('.mp4', '.avi', '.mov'))]
            
            for video_file in video_files[:10]:  # Limit per exercise for demo
                video_path = os.path.join(exercise_dir, video_file)
                logger.info(f"Processing: {video_path}")
                
                landmarks = self.extract_landmarks_from_video(video_path)
                if landmarks is not None:
                    X.append(landmarks)
                    y.append(idx)
        
        if len(X) == 0:
            logger.error("No data loaded!")
            return None, None, None
        
        X = np.array(X)
        y = np.array(y)
        
        logger.info(f"Dataset loaded: {X.shape[0]} samples, {len(label_map)} classes")
        
        return X, y, label_map
    
    def augment_data(self, X, y):
        """Apply data augmentation"""
        X_augmented = []
        y_augmented = []
        
        for i in range(len(X)):
            # Original data
            X_augmented.append(X[i])
            y_augmented.append(y[i])
            
            # Add noise
            noise = np.random.normal(0, 0.01, X[i].shape)
            X_augmented.append(X[i] + noise)
            y_augmented.append(y[i])
            
            # Scale variation
            scale = np.random.uniform(0.9, 1.1)
            X_augmented.append(X[i] * scale)
            y_augmented.append(y[i])
        
        return np.array(X_augmented), np.array(y_augmented)
    
    def train_exercise_classifier(self, model_type='hybrid'):
        """Main training function for exercise classifier"""
        logger.info("Starting exercise classifier training...")
        
        # Load dataset
        dataset_path = os.path.join(self.data_dir, 'videos')
        X, y, label_map = self.load_dataset(dataset_path)
        
        if X is None:
            logger.error("Failed to load dataset. Using synthetic data for demo.")
            # Create synthetic data for demo
            num_samples = 100
            num_frames = 100
            num_features = 33 * 4  # 33 landmarks * 4 features
            num_classes = 4  # squat, pushup, lunge, pullup
            
            X = np.random.randn(num_samples, num_frames, num_features)
            y = np.random.randint(0, num_classes, num_samples)
            label_map = {str(i): i for i in range(num_classes)}
        
        # Save label map
        with open(os.path.join(self.model_dir, 'label_map.json'), 'w') as f:
            json.dump(label_map, f)
        
        # Encode labels
        label_encoder = LabelEncoder()
        y_encoded = label_encoder.fit_transform(y)
        y_onehot = keras.utils.to_categorical(y_encoded)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_onehot, test_size=0.2, random_state=42, stratify=y
        )
        
        # Data augmentation
        if config['training']['augment']:
            X_train, y_train = self.augment_data(X_train, y_train)
        
        logger.info(f"Training data shape: {X_train.shape}")
        logger.info(f"Test data shape: {X_test.shape}")
        
        # Create model
        input_shape = (X_train.shape[1], X_train.shape[2])
        num_classes = y_onehot.shape[1]
        
        if model_type == 'lstm':
            model = self.create_lstm_model(input_shape, num_classes)
        elif model_type == 'cnn':
            model = self.create_cnn_model(input_shape, num_classes)
        else:  # hybrid
            model = self.create_hybrid_model(input_shape, num_classes)
        
        model.summary()
        
        # Callbacks
        callbacks = [
            keras.callbacks.EarlyStopping(
                patience=config['training']['early_stopping_patience'],
                restore_best_weights=True
            ),
            keras.callbacks.ModelCheckpoint(
                os.path.join(self.model_dir, 'best_model.h5'),
                save_best_only=True,
                monitor='val_accuracy'
            ),
            keras.callbacks.ReduceLROnPlateau(
                factor=0.5,
                patience=5,
                min_lr=0.00001
            ),
            keras.callbacks.TensorBoard(
                log_dir=os.path.join(self.model_dir, 'logs'),
                histogram_freq=1
            )
        ]
        
        # Train model
        logger.info("Training model...")
        history = model.fit(
            X_train, y_train,
            validation_data=(X_test, y_test),
            epochs=config['training']['epochs'],
            batch_size=config['training']['batch_size'],
            callbacks=callbacks,
            verbose=1
        )
        
        # Evaluate model
        test_loss, test_acc = model.evaluate(X_test, y_test, verbose=0)
        logger.info(f"\nTest accuracy: {test_acc:.4f}")
        
        # Save final model
        model_path = os.path.join(self.model_dir, 'exercise_classifier.h5')
        model.save(model_path)
        logger.info(f"Model saved to: {model_path}")
        
        # Save training history
        history_path = os.path.join(self.model_dir, 'training_history.json')
        with open(history_path, 'w') as f:
            json.dump({
                'accuracy': [float(x) for x in history.history['accuracy']],
                'val_accuracy': [float(x) for x in history.history['val_accuracy']],
                'loss': [float(x) for x in history.history['loss']],
                'val_loss': [float(x) for x in history.history['val_loss']],
                'test_accuracy': float(test_acc),
                'test_loss': float(test_loss)
            }, f)
        
        return model, history
    
    def train_form_analyzer(self):
        """Train model for form analysis"""
        logger.info("Starting form analyzer training...")
        
        # This would require labeled data with good/bad form examples
        # For demo, we'll create a simple rule-based analyzer
        
        form_rules = {
            'squat': {
                'good_range': {'knee_angle': (70, 110)},
                'feedback': {
                    'too_shallow': 'Go deeper, aim for thighs parallel to ground',
                    'too_deep': 'Don\'t go too deep to protect knees',
                    'knees_in': 'Keep knees aligned with toes',
                    'back_straight': 'Maintain straight back'
                }
            },
            'pushup': {
                'good_range': {'elbow_angle': (80, 100)},
                'feedback': {
                    'elbows_out': 'Keep elbows closer to body',
                    'sagging_hips': 'Keep hips in line with body',
                    'head_down': 'Keep head neutral, look at floor',
                    'partial_range': 'Go all the way down'
                }
            },
            'lunge': {
                'good_range': {'front_knee_angle': (80, 100)},
                'feedback': {
                    'knee_over_toes': 'Don\'t let knee go past toes',
                    'leaning_forward': 'Keep torso upright',
                    'uneven_stance': 'Maintain balanced stance'
                }
            }
        }
        
        # Save form rules
        rules_path = os.path.join(self.model_dir, 'form_rules.json')
        with open(rules_path, 'w') as f:
            json.dump(form_rules, f)
        
        logger.info(f"Form rules saved to: {rules_path}")
        
        return form_rules
    
    def train_calorie_estimator(self):
        """Train model for calorie estimation"""
        logger.info("Starting calorie estimator training...")
        
        # This would require data with exercise type, duration, and calories burned
        # For demo, we'll create a simple estimator
        
        calorie_rates = {
            'squat': 0.3,      # calories per rep
            'pushup': 0.2,
            'lunge': 0.25,
            'pullup': 0.4,
            'plank': 0.1,      # calories per second
            'jumping_jacks': 0.15
        }
        
        # Save calorie rates
        rates_path = os.path.join(self.model_dir, 'calorie_rates.json')
        with open(rates_path, 'w') as f:
            json.dump(calorie_rates, f)
        
        logger.info(f"Calorie rates saved to: {rates_path}")
        
        return calorie_rates
    
    def run_full_training(self):
        """Run complete training pipeline"""
        logger.info("=" * 50)
        logger.info("Starting full training pipeline")
        logger.info("=" * 50)
        
        start_time = datetime.now()
        
        try:
            # 1. Train exercise classifier
            logger.info("\n1. Training Exercise Classifier...")
            classifier_model, classifier_history = self.train_exercise_classifier()
            
            # 2. Train form analyzer
            logger.info("\n2. Training Form Analyzer...")
            form_rules = self.train_form_analyzer()
            
            # 3. Train calorie estimator
            logger.info("\n3. Training Calorie Estimator...")
            calorie_rates = self.train_calorie_estimator()
            
            # 4. Create metadata file
            metadata = {
                'training_date': start_time.isoformat(),
                'training_duration': str(datetime.now() - start_time),
                'model_version': '1.0.0',
                'exercises_supported': list(form_rules.keys()),
                'accuracy': classifier_history.history['val_accuracy'][-1] if classifier_history else 0
            }
            
            metadata_path = os.path.join(self.model_dir, 'metadata.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f)
            
            logger.info("\n" + "=" * 50)
            logger.info("Training completed successfully!")
            logger.info(f"Total time: {datetime.now() - start_time}")
            logger.info(f"Models saved to: {self.model_dir}")
            logger.info("=" * 50)
            
            return True
            
        except Exception as e:
            logger.error(f"Training failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

def main():
    """Main function"""
    trainer = ExerciseModelTrainer(config)
    
    # Run training
    success = trainer.run_full_training()
    
    if success:
        print("\n✅ Training completed successfully!")
        print(f"Models saved to: {trainer.model_dir}")
    else:
        print("\n❌ Training failed!")

if __name__ == "__main__":
    main()