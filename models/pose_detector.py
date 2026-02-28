import cv2
import mediapipe as mp
import numpy as np
from typing import Dict, List, Optional, Tuple
import time

class EnhancedPoseDetector:
    def __init__(self, min_detection_confidence: float = 0.7, 
                 min_tracking_confidence: float = 0.7):
        """
        Initialize enhanced pose detector with MediaPipe
        
        Args:
            min_detection_confidence: Minimum confidence for person detection
            min_tracking_confidence: Minimum confidence for pose tracking
        """
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Initialize pose estimator with enhanced settings
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,  # Highest accuracy
            smooth_landmarks=True,
            enable_segmentation=False,
            smooth_segmentation=True,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        
        # Custom drawing specs for better visualization
        self.landmark_drawing_spec = self.mp_drawing.DrawingSpec(
            color=(0, 255, 0),  # Green
            thickness=2,
            circle_radius=2
        )
        
        self.connection_drawing_spec = self.mp_drawing.DrawingSpec(
            color=(255, 0, 0),  # Blue
            thickness=2,
            circle_radius=1
        )
        
        # Tracking variables
        self.pose_history = []
        self.max_history_length = 10
        
    def detect(self, image: np.ndarray) -> mp.solutions.pose.Pose:
        """
        Detect pose in an image frame
        
        Args:
            image: RGB image array (height, width, 3)
            
        Returns:
            MediaPipe pose results
        """
        # Convert to RGB if needed
        if len(image.shape) == 3 and image.shape[2] == 3:
            if image.dtype == np.uint8:
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                image_rgb = image
        else:
            raise ValueError("Image must be 3-channel RGB or BGR")
        
        # Process image
        image_rgb.flags.writeable = False
        results = self.pose.process(image_rgb)
        image_rgb.flags.writeable = True
        
        # Store in history
        if results.pose_landmarks:
            self.pose_history.append(results)
            if len(self.pose_history) > self.max_history_length:
                self.pose_history.pop(0)
        
        return results
    
    def draw_landmarks(self, image: np.ndarray, 
                      results: mp.solutions.pose.Pose,
                      draw_connections: bool = True,
                      draw_landmarks: bool = True) -> np.ndarray:
        """
        Draw pose landmarks on image
        
        Args:
            image: BGR image array
            results: MediaPipe pose results
            draw_connections: Whether to draw connections between landmarks
            draw_landmarks: Whether to draw individual landmarks
            
        Returns:
            Annotated image
        """
        annotated_image = image.copy()
        
        if results.pose_landmarks:
            if draw_connections and draw_landmarks:
                self.mp_drawing.draw_landmarks(
                    annotated_image,
                    results.pose_landmarks,
                    self.mp_pose.POSE_CONNECTIONS,
                    landmark_drawing_spec=self.landmark_drawing_spec,
                    connection_drawing_spec=self.connection_drawing_spec
                )
            elif draw_landmarks:
                for landmark in results.pose_landmarks.landmark:
                    height, width = annotated_image.shape[:2]
                    x = int(landmark.x * width)
                    y = int(landmark.y * height)
                    cv2.circle(annotated_image, (x, y), 
                              self.landmark_drawing_spec.circle_radius,
                              self.landmark_drawing_spec.color,
                              self.landmark_drawing_spec.thickness)
        
        return annotated_image
    
    def get_landmark_coordinates(self, results: mp.solutions.pose.Pose, 
                                landmark_idx: int, 
                                image_shape: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """
        Get pixel coordinates of specific landmark
        
        Args:
            results: MediaPipe pose results
            landmark_idx: Index of landmark
            image_shape: Shape of original image (height, width)
            
        Returns:
            (x, y) coordinates in pixels, or None if not detected
        """
        if results.pose_landmarks and landmark_idx < len(results.pose_landmarks.landmark):
            landmark = results.pose_landmarks.landmark[landmark_idx]
            height, width = image_shape[:2]
            
            x = int(landmark.x * width)
            y = int(landmark.y * height)
            
            return (x, y)
        
        return None
    
    def extract_all_keypoints(self, results: mp.solutions.pose.Pose) -> Optional[np.ndarray]:
        """
        Extract all keypoints from pose results
        
        Args:
            results: MediaPipe pose results
            
        Returns:
            Numpy array of keypoint coordinates [x, y, z, visibility] for each landmark
        """
        if not results.pose_landmarks:
            return None
        
        keypoints = []
        for landmark in results.pose_landmarks.landmark:
            keypoints.extend([landmark.x, landmark.y, landmark.z, landmark.visibility])
        
        return np.array(keypoints).reshape(-1, 4)
    
    def get_specific_keypoints(self, results: mp.solutions.pose.Pose,
                              landmark_indices: List[int]) -> Dict[int, List[float]]:
        """
        Get specific landmarks by indices
        
        Args:
            results: MediaPipe pose results
            landmark_indices: List of landmark indices to extract
            
        Returns:
            Dictionary mapping landmark index to [x, y, z, visibility]
        """
        keypoints = {}
        
        if results.pose_landmarks:
            for idx in landmark_indices:
                if idx < len(results.pose_landmarks.landmark):
                    landmark = results.pose_landmarks.landmark[idx]
                    keypoints[idx] = [landmark.x, landmark.y, landmark.z, landmark.visibility]
        
        return keypoints
    
    def calculate_smoothness(self, min_frames: int = 5) -> float:
        """
        Calculate movement smoothness from pose history
        
        Args:
            min_frames: Minimum number of frames needed for calculation
            
        Returns:
            Smoothness score (0-1, higher is smoother)
        """
        if len(self.pose_history) < min_frames:
            return 1.0
        
        # Calculate velocity changes between frames
        velocities = []
        for i in range(1, len(self.pose_history)):
            prev = self.pose_history[i-1]
            curr = self.pose_history[i]
            
            if prev.pose_landmarks and curr.pose_landmarks:
                # Calculate average landmark movement
                movement = 0
                count = 0
                for j in range(min(len(prev.pose_landmarks.landmark), 
                                  len(curr.pose_landmarks.landmark))):
                    prev_landmark = prev.pose_landmarks.landmark[j]
                    curr_landmark = curr.pose_landmarks.landmark[j]
                    
                    dx = curr_landmark.x - prev_landmark.x
                    dy = curr_landmark.y - prev_landmark.y
                    dz = curr_landmark.z - prev_landmark.z
                    
                    movement += np.sqrt(dx**2 + dy**2 + dz**2)
                    count += 1
                
                if count > 0:
                    velocities.append(movement / count)
        
        if len(velocities) < 2:
            return 1.0
        
        # Calculate acceleration (change in velocity)
        accelerations = np.abs(np.diff(velocities))
        
        # Smoothness is inverse of acceleration (lower acceleration = smoother)
        if np.max(accelerations) > 0:
            smoothness = 1.0 - (np.mean(accelerations) / np.max(accelerations))
        else:
            smoothness = 1.0
        
        return max(0.0, min(1.0, smoothness))
    
    def estimate_depth(self, results: mp.solutions.pose.Pose) -> Optional[float]:
        """
        Estimate relative depth/distance from camera
        
        Args:
            results: MediaPipe pose results
            
        Returns:
            Estimated depth (0-1, where 1 is closest), or None
        """
        if not results.pose_landmarks:
            return None
        
        # Use average z-coordinate (MediaPipe provides relative depth)
        z_values = [landmark.z for landmark in results.pose_landmarks.landmark]
        
        # Normalize to 0-1 range (closer = higher value)
        avg_z = np.mean(z_values)
        depth = 1.0 - ((avg_z + 1.0) / 2.0)  # MediaPipe z is in [-1, 1]
        
        return max(0.0, min(1.0, depth))
    
    def detect_movement_quality(self, results: mp.solutions.pose.Pose) -> Dict[str, float]:
        """
        Analyze quality of movement
        
        Args:
            results: MediaPipe pose results
            
        Returns:
            Dictionary with quality metrics
        """
        quality_metrics = {
            'stability': 1.0,
            'symmetry': 1.0,
            'posture': 1.0,
            'overall': 1.0
        }
        
        if not results.pose_landmarks:
            return quality_metrics
        
        landmarks = results.pose_landmarks.landmark
        
        # Calculate symmetry (left-right comparison)
        left_right_pairs = [
            (self.mp_pose.PoseLandmark.LEFT_SHOULDER, self.mp_pose.PoseLandmark.RIGHT_SHOULDER),
            (self.mp_pose.PoseLandmark.LEFT_ELBOW, self.mp_pose.PoseLandmark.RIGHT_ELBOW),
            (self.mp_pose.PoseLandmark.LEFT_WRIST, self.mp_pose.PoseLandmark.RIGHT_WRIST),
            (self.mp_pose.PoseLandmark.LEFT_HIP, self.mp_pose.PoseLandmark.RIGHT_HIP),
            (self.mp_pose.PoseLandmark.LEFT_KNEE, self.mp_pose.PoseLandmark.RIGHT_KNEE),
            (self.mp_pose.PoseLandmark.LEFT_ANKLE, self.mp_pose.PoseLandmark.RIGHT_ANKLE)
        ]
        
        symmetry_scores = []
        for left_idx, right_idx in left_right_pairs:
            left_landmark = landmarks[left_idx.value]
            right_landmark = landmarks[right_idx.value]
            
            # Compare y-coordinate (height symmetry)
            height_diff = abs(left_landmark.y - right_landmark.y)
            symmetry_scores.append(1.0 - min(height_diff * 10, 1.0))
        
        if symmetry_scores:
            quality_metrics['symmetry'] = np.mean(symmetry_scores)
        
        # Calculate posture (spine alignment)
        shoulder_avg_y = (landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y + 
                         landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y) / 2
        hip_avg_y = (landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y + 
                    landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value].y) / 2
        
        # Shoulders should be above hips for good posture
        if shoulder_avg_y < hip_avg_y:
            posture_score = 1.0 - min((hip_avg_y - shoulder_avg_y) * 5, 0.5)
        else:
            posture_score = 0.5  # Poor posture if shoulders are at or below hips
        
        quality_metrics['posture'] = posture_score
        
        # Overall quality (weighted average)
        weights = {'symmetry': 0.4, 'posture': 0.4, 'stability': 0.2}
        quality_metrics['overall'] = (
            weights['symmetry'] * quality_metrics['symmetry'] +
            weights['posture'] * quality_metrics['posture'] +
            weights['stability'] * quality_metrics['stability']
        )
        
        return quality_metrics
    
    def get_body_dimensions(self, results: mp.solutions.pose.Pose, 
                           image_shape: Tuple[int, int]) -> Dict[str, float]:
        """
        Estimate body dimensions from pose
        
        Args:
            results: MediaPipe pose results
            image_shape: Image dimensions (height, width)
            
        Returns:
            Dictionary with estimated body dimensions
        """
        dimensions = {
            'height_pixels': 0,
            'torso_length': 0,
            'arm_length': 0,
            'leg_length': 0,
            'shoulder_width': 0
        }
        
        if not results.pose_landmarks:
            return dimensions
        
        landmarks = results.pose_landmarks.landmark
        height, width = image_shape[:2]
        
        # Convert normalized coordinates to pixels
        def to_pixels(x_norm, y_norm):
            return (int(x_norm * width), int(y_norm * height))
        
        # Calculate height (nose to ankles)
        nose = landmarks[self.mp_pose.PoseLandmark.NOSE.value]
        left_ankle = landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value]
        right_ankle = landmarks[self.mp_pose.PoseLandmark.RIGHT_ANKLE.value]
        
        ankle_avg_y = (left_ankle.y + right_ankle.y) / 2
        dimensions['height_pixels'] = (ankle_avg_y - nose.y) * height
        
        # Calculate torso length (shoulder to hip)
        left_shoulder = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value]
        right_shoulder = landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        left_hip = landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value]
        right_hip = landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value]
        
        shoulder_avg_y = (left_shoulder.y + right_shoulder.y) / 2
        hip_avg_y = (left_hip.y + right_hip.y) / 2
        dimensions['torso_length'] = abs(hip_avg_y - shoulder_avg_y) * height
        
        # Calculate arm length (shoulder to wrist)
        left_wrist = landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value]
        right_wrist = landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST.value]
        
        left_arm_len = np.sqrt(
            (left_shoulder.x - left_wrist.x)**2 + 
            (left_shoulder.y - left_wrist.y)**2
        ) * width
        
        right_arm_len = np.sqrt(
            (right_shoulder.x - right_wrist.x)**2 + 
            (right_shoulder.y - right_wrist.y)**2
        ) * width
        
        dimensions['arm_length'] = (left_arm_len + right_arm_len) / 2
        
        # Calculate leg length (hip to ankle)
        left_leg_len = np.sqrt(
            (left_hip.x - left_ankle.x)**2 + 
            (left_hip.y - left_ankle.y)**2
        ) * width
        
        right_leg_len = np.sqrt(
            (right_hip.x - right_ankle.x)**2 + 
            (right_hip.y - right_ankle.y)**2
        ) * width
        
        dimensions['leg_length'] = (left_leg_len + right_leg_len) / 2
        
        # Calculate shoulder width
        dimensions['shoulder_width'] = abs(left_shoulder.x - right_shoulder.x) * width
        
        return dimensions
    
    def release(self):
        """Release resources"""
        self.pose.close()
        self.pose_history.clear()
    
    def __del__(self):
        """Destructor to ensure resources are released"""
        self.release()