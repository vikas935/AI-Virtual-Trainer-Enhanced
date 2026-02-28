import numpy as np
from typing import Dict, List, Optional, Tuple
import json
from dataclasses import dataclass
from enum import Enum

class ExerciseType(Enum):
    BICEP_CURL = "bicep_curl"
    SQUAT = "squat"
    PUSHUP = "pushup"
    PULLUP = "pullup"
    LUNGES = "lunges"
    PLANK = "plank"
    SHOULDER_PRESS = "shoulder_press"
    CRUNCH = "crunch"
    LEG_RAISE = "leg_raise"
    RUSSIAN_TWIST = "russian_twist"
    JUMPING_JACKS = "jumping_jacks"
    HIGH_KNEES = "high_knees"
    MOUNTAIN_CLIMBERS = "mountain_climbers"

@dataclass
class ExerciseConfig:
    """Configuration for an exercise"""
    name: str
    type: ExerciseType
    keypoints: List[int]
    angle_calculations: List[Tuple[int, int, int]]  # (a, b, c) for angle calculation
    thresholds: Dict[str, float]
    difficulty: str
    muscle_groups: List[str]

class ExerciseClassifier:
    def __init__(self, config_path: str = None):
        """
        Initialize exercise classifier
        
        Args:
            config_path: Path to exercise configuration JSON file
        """
        self.exercises = {}
        self.load_default_exercises()
        
        if config_path:
            self.load_config_from_file(config_path)
    
    def load_default_exercises(self):
        """Load default exercise configurations"""
        # Bicep Curl
        self.exercises[ExerciseType.BICEP_CURL.value] = ExerciseConfig(
            name="Bicep Curl",
            type=ExerciseType.BICEP_CURL,
            keypoints=[11, 13, 15, 12, 14, 16],  # Left shoulder, elbow, wrist, right shoulder, elbow, wrist
            angle_calculations=[(11, 13, 15), (12, 14, 16)],  # Left elbow, right elbow
            thresholds={
                'min_angle': 30,
                'max_angle': 160,
                'target_angle': 90,
                'range_threshold': 0.8
            },
            difficulty="beginner",
            muscle_groups=["biceps", "forearms"]
        )
        
        # Squat
        self.exercises[ExerciseType.SQUAT.value] = ExerciseConfig(
            name="Squat",
            type=ExerciseType.SQUAT,
            keypoints=[23, 25, 27, 24, 26, 28, 11, 12],  # Left hip, knee, ankle, right hip, knee, ankle, shoulders
            angle_calculations=[(23, 25, 27), (24, 26, 28)],  # Left knee, right knee
            thresholds={
                'min_angle': 70,
                'max_angle': 170,
                'target_angle': 120,
                'depth_threshold': 0.7,
                'knee_tracking': 0.9
            },
            difficulty="beginner",
            muscle_groups=["quadriceps", "glutes", "hamstrings", "core"]
        )
        
        # Pushup
        self.exercises[ExerciseType.PUSHUP.value] = ExerciseConfig(
            name="Pushup",
            type=ExerciseType.PUSHUP,
            keypoints=[11, 13, 15, 12, 14, 16, 23, 24],  # Shoulders, elbows, wrists, hips
            angle_calculations=[(11, 13, 15), (12, 14, 16)],  # Left elbow, right elbow
            thresholds={
                'min_angle': 80,
                'max_angle': 170,
                'target_angle': 90,
                'body_alignment': 0.85,
                'hip_stability': 0.8
            },
            difficulty="beginner",
            muscle_groups=["chest", "shoulders", "triceps", "core"]
        )
        
        # Lunges
        self.exercises[ExerciseType.LUNGES.value] = ExerciseConfig(
            name="Lunges",
            type=ExerciseType.LUNGES,
            keypoints=[23, 25, 27, 24, 26, 28],  # Hips, knees, ankles
            angle_calculations=[(23, 25, 27), (24, 26, 28)],  # Left knee, right knee
            thresholds={
                'min_angle': 70,
                'max_angle': 120,
                'target_angle': 90,
                'balance_threshold': 0.75,
                'step_length': 0.6
            },
            difficulty="beginner",
            muscle_groups=["quadriceps", "glutes", "hamstrings", "calves"]
        )
        
        # Add more exercises as needed...
    
    def load_config_from_file(self, config_path: str):
        """
        Load exercise configurations from JSON file
        
        Args:
            config_path: Path to JSON configuration file
        """
        try:
            with open(config_path, 'r') as f:
                config_data = json.load(f)
            
            for exercise_name, exercise_data in config_data.get('exercises', {}).items():
                try:
                    exercise_type = ExerciseType(exercise_name.lower())
                    
                    self.exercises[exercise_type.value] = ExerciseConfig(
                        name=exercise_data.get('name', exercise_name),
                        type=exercise_type,
                        keypoints=exercise_data.get('keypoints', []),
                        angle_calculations=exercise_data.get('angle_calculations', []),
                        thresholds=exercise_data.get('thresholds', {}),
                        difficulty=exercise_data.get('difficulty', 'beginner'),
                        muscle_groups=exercise_data.get('muscle_groups', [])
                    )
                except ValueError:
                    print(f"Warning: Unknown exercise type: {exercise_name}")
                    continue
                    
        except FileNotFoundError:
            print(f"Warning: Config file not found: {config_path}")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in config file: {config_path}")
    
    def classify_exercise(self, landmarks: List, 
                         movement_pattern: Optional[np.ndarray] = None) -> Tuple[str, float]:
        """
        Classify exercise based on pose landmarks
        
        Args:
            landmarks: List of pose landmarks
            movement_pattern: Optional movement pattern over time
            
        Returns:
            Tuple of (exercise_name, confidence_score)
        """
        if not landmarks or len(landmarks) < 10:
            return "unknown", 0.0
        
        # Extract key features from current pose
        features = self.extract_features(landmarks)
        
        # Calculate similarity to each exercise
        similarities = {}
        for exercise_name, exercise_config in self.exercises.items():
            similarity = self.calculate_similarity(features, exercise_config)
            similarities[exercise_name] = similarity
        
        # Find best match
        if similarities:
            best_exercise = max(similarities, key=similarities.get)
            confidence = similarities[best_exercise]
            
            # Apply confidence threshold
            if confidence > 0.6:
                return best_exercise, confidence
        
        return "unknown", 0.0
    
    def extract_features(self, landmarks: List) -> Dict[str, float]:
        """
        Extract features from pose landmarks
        
        Args:
            landmarks: List of pose landmarks
            
        Returns:
            Dictionary of extracted features
        """
        features = {}
        
        if not landmarks:
            return features
        
        # Convert landmarks to numpy array for easier calculations
        landmarks_np = np.array([(lm.x, lm.y, lm.z) for lm in landmarks])
        
        # Calculate basic angles
        features['left_elbow_angle'] = self.calculate_angle(
            landmarks_np[11], landmarks_np[13], landmarks_np[15]
        ) if len(landmarks_np) > 15 else 0
        
        features['right_elbow_angle'] = self.calculate_angle(
            landmarks_np[12], landmarks_np[14], landmarks_np[16]
        ) if len(landmarks_np) > 16 else 0
        
        features['left_knee_angle'] = self.calculate_angle(
            landmarks_np[23], landmarks_np[25], landmarks_np[27]
        ) if len(landmarks_np) > 27 else 0
        
        features['right_knee_angle'] = self.calculate_angle(
            landmarks_np[24], landmarks_np[26], landmarks_np[28]
        ) if len(landmarks_np) > 28 else 0
        
        # Calculate body proportions
        if len(landmarks_np) > 28:
            # Torso length (shoulder to hip)
            left_shoulder = landmarks_np[11]
            left_hip = landmarks_np[23]
            torso_length = np.linalg.norm(left_shoulder - left_hip)
            
            # Leg length (hip to ankle)
            left_ankle = landmarks_np[27]
            leg_length = np.linalg.norm(left_hip - left_ankle)
            
            features['torso_leg_ratio'] = torso_length / leg_length if leg_length > 0 else 0
            
            # Arm span ratio
            left_wrist = landmarks_np[15]
            right_wrist = landmarks_np[16]
            arm_span = np.linalg.norm(left_wrist - right_wrist)
            shoulder_width = np.linalg.norm(landmarks_np[11] - landmarks_np[12])
            
            features['arm_span_ratio'] = arm_span / shoulder_width if shoulder_width > 0 else 0
        
        # Calculate symmetry
        if 'left_elbow_angle' in features and 'right_elbow_angle' in features:
            features['elbow_symmetry'] = 1.0 - abs(
                features['left_elbow_angle'] - features['right_elbow_angle']
            ) / 180.0
        
        if 'left_knee_angle' in features and 'right_knee_angle' in features:
            features['knee_symmetry'] = 1.0 - abs(
                features['left_knee_angle'] - features['right_knee_angle']
            ) / 180.0
        
        return features
    
    def calculate_similarity(self, features: Dict[str, float], 
                           exercise_config: ExerciseConfig) -> float:
        """
        Calculate similarity between features and exercise configuration
        
        Args:
            features: Extracted features
            exercise_config: Exercise configuration
            
        Returns:
            Similarity score (0-1)
        """
        if not features:
            return 0.0
        
        similarity_scores = []
        
        # Check angle similarities
        if 'left_elbow_angle' in features and 'min_angle' in exercise_config.thresholds:
            # Check if elbow angle is in expected range
            min_angle = exercise_config.thresholds.get('min_angle', 0)
            max_angle = exercise_config.thresholds.get('max_angle', 180)
            target_angle = exercise_config.thresholds.get('target_angle', 90)
            
            if min_angle <= features['left_elbow_angle'] <= max_angle:
                # Calculate proximity to target angle
                angle_range = max_angle - min_angle
                if angle_range > 0:
                    distance_to_target = abs(features['left_elbow_angle'] - target_angle)
                    angle_score = 1.0 - (distance_to_target / (angle_range / 2))
                    angle_score = max(0, min(1, angle_score))
                    similarity_scores.append(angle_score * 0.4)
        
        # Check knee angles for lower body exercises
        if exercise_config.type in [ExerciseType.SQUAT, ExerciseType.LUNGES]:
            if 'left_knee_angle' in features:
                min_angle = exercise_config.thresholds.get('min_angle', 0)
                max_angle = exercise_config.thresholds.get('max_angle', 180)
                
                if min_angle <= features['left_knee_angle'] <= max_angle:
                    knee_score = 1.0 - abs(features['left_knee_angle'] - 90) / 90
                    knee_score = max(0, min(1, knee_score))
                    similarity_scores.append(knee_score * 0.4)
        
        # Check symmetry
        if 'elbow_symmetry' in features:
            symmetry_threshold = exercise_config.thresholds.get('symmetry_threshold', 0.8)
            if features['elbow_symmetry'] >= symmetry_threshold:
                similarity_scores.append(0.2)
        
        if 'knee_symmetry' in features:
            symmetry_threshold = exercise_config.thresholds.get('symmetry_threshold', 0.8)
            if features['knee_symmetry'] >= symmetry_threshold:
                similarity_scores.append(0.2)
        
        # Calculate average similarity
        if similarity_scores:
            return np.mean(similarity_scores)
        
        return 0.0
    
    def calculate_angle(self, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
        """
        Calculate angle between three points
        
        Args:
            a, b, c: Points as numpy arrays [x, y, z]
            
        Returns:
            Angle in degrees
        """
        ba = a - b
        bc = c - b
        
        cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-10)
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        
        return np.degrees(angle)
    
    def get_exercise_config(self, exercise_type: str) -> Optional[ExerciseConfig]:
        """
        Get configuration for specific exercise type
        
        Args:
            exercise_type: Exercise type string
            
        Returns:
            ExerciseConfig if found, None otherwise
        """
        return self.exercises.get(exercise_type)
    
    def get_all_exercises(self) -> List[str]:
        """
        Get list of all supported exercises
        
        Returns:
            List of exercise names
        """
        return list(self.exercises.keys())
    
    def get_key_points(self, landmarks, exercise_type: str) -> Dict[str, List[float]]:
        """
        Get key points for specific exercise
        
        Args:
            landmarks: MediaPipe landmarks
            exercise_type: Type of exercise
            
        Returns:
            Dictionary of key points
        """
        key_points = {}
        
        if not landmarks:
            return key_points
        
        exercise_config = self.get_exercise_config(exercise_type)
        if not exercise_config:
            return key_points
        
        # Map MediaPipe indices to body parts
        index_mapping = {
            11: 'left_shoulder', 12: 'right_shoulder',
            13: 'left_elbow', 14: 'right_elbow',
            15: 'left_wrist', 16: 'right_wrist',
            23: 'left_hip', 24: 'right_hip',
            25: 'left_knee', 26: 'right_knee',
            27: 'left_ankle', 28: 'right_ankle'
        }
        
        for idx in exercise_config.keypoints:
            if idx < len(landmarks.landmark):
                landmark = landmarks.landmark[idx]
                point_name = index_mapping.get(idx, f'point_{idx}')
                key_points[point_name] = [landmark.x, landmark.y]
        
        return key_points