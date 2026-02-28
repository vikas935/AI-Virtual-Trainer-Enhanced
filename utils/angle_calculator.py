import numpy as np
from typing import List, Tuple, Optional
import math

def calculate_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """
    Calculate the angle between three points (a -> b -> c)
    
    Args:
        a: First point [x, y] or [x, y, z]
        b: Mid point (vertex) [x, y] or [x, y, z]
        c: End point [x, y] or [x, y, z]
        
    Returns:
        Angle in degrees (0-180)
    """
    # Convert to numpy arrays
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    
    # Ensure arrays have same dimensions
    min_len = min(len(a), len(b), len(c))
    a = a[:min_len]
    b = b[:min_len]
    c = c[:min_len]
    
    # Calculate vectors
    ba = a - b
    bc = c - b
    
    # Calculate cosine of angle
    cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-10)
    
    # Clip to valid range and calculate angle
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    angle_rad = np.arccos(cosine_angle)
    angle_deg = np.degrees(angle_rad)
    
    # Ensure angle is between 0 and 180
    return min(angle_deg, 180.0)

def calculate_angle_3d(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> Tuple[float, float, float]:
    """
    Calculate 3D angles (flexion/extension, abduction/adduction, rotation)
    
    Args:
        a, b, c: Points in 3D space [x, y, z]
        
    Returns:
        Tuple of (flexion_angle, abduction_angle, rotation_angle) in degrees
    """
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    
    # Ensure 3D points
    if len(a) < 3 or len(b) < 3 or len(c) < 3:
        return 0.0, 0.0, 0.0
    
    # Calculate vectors
    ba = a - b
    bc = c - b
    
    # Normalize vectors
    ba_norm = ba / (np.linalg.norm(ba) + 1e-10)
    bc_norm = bc / (np.linalg.norm(bc) + 1e-10)
    
    # Flexion/Extension (angle in sagittal plane)
    # Project onto YZ plane (assuming X is lateral, Y is vertical, Z is anterior-posterior)
    ba_sagittal = np.array([ba[1], ba[2]])  # Y, Z components
    bc_sagittal = np.array([bc[1], bc[2]])
    flexion_angle = calculate_angle_simple(ba_sagittal, bc_sagittal)
    
    # Abduction/Adduction (angle in frontal plane)
    # Project onto XZ plane
    ba_frontal = np.array([ba[0], ba[2]])  # X, Z components
    bc_frontal = np.array([bc[0], bc[2]])
    abduction_angle = calculate_angle_simple(ba_frontal, bc_frontal)
    
    # Rotation (angle in transverse plane)
    # Project onto XY plane
    ba_transverse = np.array([ba[0], ba[1]])  # X, Y components
    bc_transverse = np.array([bc[0], bc[1]])
    rotation_angle = calculate_angle_simple(ba_transverse, bc_transverse)
    
    return flexion_angle, abduction_angle, rotation_angle

def calculate_angle_simple(a: np.ndarray, b: np.ndarray) -> float:
    """
    Simple 2D angle calculation
    
    Args:
        a, b: 2D vectors
        
    Returns:
        Angle in degrees
    """
    dot_product = np.dot(a, b)
    norm_product = np.linalg.norm(a) * np.linalg.norm(b) + 1e-10
    cosine = dot_product / norm_product
    cosine = np.clip(cosine, -1.0, 1.0)
    return np.degrees(np.arccos(cosine))

def calculate_joint_angles(landmarks: np.ndarray, 
                          joint_pairs: List[Tuple[int, int, int]]) -> Dict[str, float]:
    """
    Calculate multiple joint angles at once
    
    Args:
        landmarks: Array of landmarks [N x 2] or [N x 3]
        joint_pairs: List of (a_idx, b_idx, c_idx) for each joint
        
    Returns:
        Dictionary mapping joint names to angles
    """
    angles = {}
    
    for i, (a_idx, b_idx, c_idx) in enumerate(joint_pairs):
        if (a_idx < len(landmarks) and b_idx < len(landmarks) and c_idx < len(landmarks)):
            a = landmarks[a_idx]
            b = landmarks[b_idx]
            c = landmarks[c_idx]
            
            angle = calculate_angle(a, b, c)
            angles[f'joint_{i}'] = angle
    
    return angles

def calculate_spine_angle(shoulder_landmarks: np.ndarray, 
                         hip_landmarks: np.ndarray) -> float:
    """
    Calculate spine angle (posture assessment)
    
    Args:
        shoulder_landmarks: Shoulder landmarks [left, right]
        hip_landmarks: Hip landmarks [left, right]
        
    Returns:
        Spine angle in degrees (0 = straight, >0 = forward lean)
    """
    if len(shoulder_landmarks) < 2 or len(hip_landmarks) < 2:
        return 0.0
    
    # Calculate midpoints
    shoulder_mid = np.mean(shoulder_landmarks, axis=0)
    hip_mid = np.mean(hip_landmarks, axis=0)
    
    # Vertical reference vector (straight up)
    vertical_ref = np.array([0, -1])  # Negative Y is up in image coordinates
    
    # Spine vector (shoulder to hip)
    spine_vec = hip_mid - shoulder_mid
    
    # Calculate angle between spine and vertical
    angle = calculate_angle(spine_vec, np.array([0, 0]), vertical_ref)
    
    return angle

def calculate_knee_valgus(hip: np.ndarray, 
                         knee: np.ndarray, 
                         ankle: np.ndarray) -> float:
    """
    Calculate knee valgus angle (knee caving in)
    
    Args:
        hip, knee, ankle: Landmark coordinates
        
    Returns:
        Valgus angle in degrees (positive = valgus, negative = varus)
    """
    # Calculate vectors
    hip_to_knee = knee - hip
    knee_to_ankle = ankle - knee
    
    # Project onto frontal plane (XZ for 3D, X for 2D)
    if len(hip) >= 3:
        # 3D: Use X and Z components
        hip_to_knee_frontal = np.array([hip_to_knee[0], hip_to_knee[2]])
        knee_to_ankle_frontal = np.array([knee_to_ankle[0], knee_to_ankle[2]])
    else:
        # 2D: Use X component only
        hip_to_knee_frontal = np.array([hip_to_knee[0], 0])
        knee_to_ankle_frontal = np.array([knee_to_ankle[0], 0])
    
    # Calculate angle
    angle = calculate_angle(hip_to_knee_frontal, np.array([0, 0]), knee_to_ankle_frontal)
    
    # Determine sign based on direction
    if knee_to_ankle[0] < hip_to_knee[0]:  # Knee moves inward relative to hip
        return angle
    else:
        return -angle

def calculate_elbow_carrying_angle(shoulder: np.ndarray,
                                  elbow: np.ndarray,
                                  wrist: np.ndarray) -> float:
    """
    Calculate elbow carrying angle
    
    Args:
        shoulder, elbow, wrist: Landmark coordinates
        
    Returns:
        Carrying angle in degrees
    """
    # Calculate vectors
    shoulder_to_elbow = elbow - shoulder
    elbow_to_wrist = wrist - elbow
    
    # For 3D, use appropriate plane projection
    if len(shoulder) >= 3:
        # Use frontal plane (XZ)
        se_frontal = np.array([shoulder_to_elbow[0], shoulder_to_elbow[2]])
        ew_frontal = np.array([elbow_to_wrist[0], elbow_to_wrist[2]])
    else:
        # 2D
        se_frontal = shoulder_to_elbow
        ew_frontal = elbow_to_wrist
    
    # Calculate angle
    angle = calculate_angle(se_frontal, np.array([0, 0]), ew_frontal)
    
    return angle

def calculate_torso_twist(left_shoulder: np.ndarray,
                         right_shoulder: np.ndarray,
                         left_hip: np.ndarray,
                         right_hip: np.ndarray) -> float:
    """
    Calculate torso twist/rotation
    
    Args:
        left_shoulder, right_shoulder: Shoulder landmarks
        left_hip, right_hip: Hip landmarks
        
    Returns:
        Twist angle in degrees
    """
    # Calculate shoulder and hip lines
    shoulder_line = right_shoulder - left_shoulder
    hip_line = right_hip - left_hip
    
    # Project onto transverse plane (XY for 3D)
    if len(left_shoulder) >= 3:
        shoulder_xy = np.array([shoulder_line[0], shoulder_line[1]])
        hip_xy = np.array([hip_line[0], hip_line[1]])
    else:
        shoulder_xy = shoulder_line
        hip_xy = hip_line
    
    # Calculate angle between lines
    angle = calculate_angle(shoulder_xy, np.array([0, 0]), hip_xy)
    
    return angle

def calculate_symmetry(left_angles: Dict[str, float], 
                      right_angles: Dict[str, float]) -> Dict[str, float]:
    """
    Calculate symmetry between left and right sides
    
    Args:
        left_angles: Dictionary of left side angles
        right_angles: Dictionary of right side angles
        
    Returns:
        Dictionary of symmetry scores (0-1, higher = more symmetric)
    """
    symmetry_scores = {}
    
    for joint in left_angles:
        if joint in right_angles:
            left_angle = left_angles[joint]
            right_angle = right_angles[joint]
            
            # Calculate symmetry score (1 - normalized difference)
            max_angle = max(abs(left_angle), abs(right_angle))
            if max_angle > 0:
                diff = abs(left_angle - right_angle)
                symmetry = 1.0 - (diff / max_angle)
                symmetry = max(0.0, min(1.0, symmetry))
            else:
                symmetry = 1.0
            
            symmetry_scores[joint] = symmetry
    
    return symmetry_scores

def calculate_distance(point1: np.ndarray, point2: np.ndarray) -> float:
    """
    Calculate Euclidean distance between two points
    
    Args:
        point1: First point [x, y] or [x, y, z]
        point2: Second point [x, y] or [x, y, z]
        
    Returns:
        Euclidean distance
    """
    point1 = np.array(point1)
    point2 = np.array(point2)
    
    # Ensure same dimensions
    min_len = min(len(point1), len(point2))
    point1 = point1[:min_len]
    point2 = point2[:min_len]
    
    return np.linalg.norm(point1 - point2)

def calculate_slope(point1: np.ndarray, point2: np.ndarray) -> Optional[float]:
    """
    Calculate slope between two points (2D only)
    
    Args:
        point1: First point [x, y]
        point2: Second point [x, y]
        
    Returns:
        Slope (dy/dx) or None if vertical line
    """
    if len(point1) < 2 or len(point2) < 2:
        return None
    
    dx = point2[0] - point1[0]
    dy = point2[1] - point1[1]
    
    if abs(dx) < 1e-10:  # Vertical line
        return None
    
    return dy / dx

def calculate_velocity(current_pos: np.ndarray, 
                      previous_pos: np.ndarray,
                      time_delta: float) -> float:
    """
    Calculate movement velocity
    
    Args:
        current_pos: Current position
        previous_pos: Previous position
        time_delta: Time difference in seconds
        
    Returns:
        Velocity magnitude
    """
    if time_delta <= 0:
        return 0.0
    
    displacement = calculate_distance(current_pos, previous_pos)
    return displacement / time_delta

def calculate_acceleration(current_vel: float,
                          previous_vel: float,
                          time_delta: float) -> float:
    """
    Calculate acceleration
    
    Args:
        current_vel: Current velocity
        previous_vel: Previous velocity
        time_delta: Time difference in seconds
        
    Returns:
        Acceleration magnitude
    """
    if time_delta <= 0:
        return 0.0
    
    return (current_vel - previous_vel) / time_delta

def calculate_range_of_motion(angles_over_time: List[float]) -> Dict[str, float]:
    """
    Calculate range of motion metrics
    
    Args:
        angles_over_time: List of angles over time
        
    Returns:
        Dictionary with ROM metrics
    """
    if not angles_over_time:
        return {
            'min': 0.0,
            'max': 0.0,
            'range': 0.0,
            'mean': 0.0,
            'std': 0.0
        }
    
    angles_array = np.array(angles_over_time)
    
    return {
        'min': float(np.min(angles_array)),
        'max': float(np.max(angles_array)),
        'range': float(np.max(angles_array) - np.min(angles_array)),
        'mean': float(np.mean(angles_array)),
        'std': float(np.std(angles_array)),
        'median': float(np.median(angles_array))
    }

def normalize_angle(angle: float, target_range: Tuple[float, float] = (0, 180)) -> float:
    """
    Normalize angle to target range
    
    Args:
        angle: Input angle in degrees
        target_range: Target range (min, max)
        
    Returns:
        Normalized angle
    """
    min_val, max_val = target_range
    range_size = max_val - min_val
    
    # Normalize to 0-360
    normalized = angle % 360
    
    # Map to target range
    if normalized > 180:
        normalized = 360 - normalized
    
    # Scale to target range
    if range_size > 0:
        scaled = min_val + (normalized / 180.0) * range_size
    else:
        scaled = normalized
    
    return scaled

def calculate_angular_velocity(current_angle: float,
                              previous_angle: float,
                              time_delta: float) -> float:
    """
    Calculate angular velocity
    
    Args:
        current_angle: Current angle in degrees
        previous_angle: Previous angle in degrees
        time_delta: Time difference in seconds
        
    Returns:
        Angular velocity in degrees per second
    """
    if time_delta <= 0:
        return 0.0
    
    # Handle angle wrap-around
    angle_diff = abs(current_angle - previous_angle)
    if angle_diff > 180:
        angle_diff = 360 - angle_diff
    
    return angle_diff / time_delta

def calculate_movement_smoothness(velocities: List[float]) -> float:
    """
    Calculate movement smoothness (lower acceleration = smoother)
    
    Args:
        velocities: List of velocities over time
        
    Returns:
        Smoothness score (0-1, higher = smoother)
    """
    if len(velocities) < 3:
        return 1.0
    
    # Calculate accelerations
    accelerations = []
    for i in range(1, len(velocities)):
        acc = velocities[i] - velocities[i-1]
        accelerations.append(abs(acc))
    
    if not accelerations:
        return 1.0
    
    # Normalize by max acceleration
    max_acc = max(accelerations)
    if max_acc > 0:
        avg_acc = np.mean(accelerations)
        smoothness = 1.0 - (avg_acc / max_acc)
    else:
        smoothness = 1.0
    
    return max(0.0, min(1.0, smoothness))