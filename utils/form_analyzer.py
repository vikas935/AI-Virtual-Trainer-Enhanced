import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json

class FormIssue(Enum):
    NONE = "none"
    POOR_RANGE = "poor_range_of_motion"
    ASYMMETRY = "asymmetry"
    COMPENSATION = "compensation"
    MOMENTUM = "excessive_momentum"
    ALIGNMENT = "poor_alignment"
    STABILITY = "poor_stability"
    BREATHING = "improper_breathing"
    SPEED = "incorrect_speed"

@dataclass
class FormAnalysis:
    """Form analysis results"""
    accuracy: float  # 0-100%
    issues: List[FormIssue]
    suggestions: List[str]
    detailed_metrics: Dict[str, float]
    severity: str  # low, medium, high
    confidence: float  # 0-1

class FormAnalyzer:
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize form analyzer
        
        Args:
            config_path: Path to form analysis configuration file
        """
        self.config = self.load_config(config_path)
        
        # Default form thresholds
        self.default_thresholds = {
            'range_of_motion': 0.7,  # Minimum ROM percentage
            'symmetry': 0.85,         # Minimum symmetry score
            'stability': 0.8,         # Minimum stability score
            'alignment': 0.75,        # Minimum alignment score
            'speed': 0.6,             # Speed consistency
            'smoothness': 0.7         # Movement smoothness
        }
        
        # Exercise-specific form guidelines
        self.exercise_guidelines = {
            'squat': {
                'key_angles': ['knee', 'hip', 'ankle'],
                'ideal_ranges': {
                    'knee': (70, 170),
                    'hip': (80, 180),
                    'torso_lean': (0, 30)
                },
                'common_issues': ['knee_valgus', 'butt_wink', 'heels_rising', 'forward_lean'],
                'muscle_engagement': ['quads', 'glutes', 'hamstrings', 'core']
            },
            'pushup': {
                'key_angles': ['elbow', 'shoulder', 'hip'],
                'ideal_ranges': {
                    'elbow': (80, 170),
                    'shoulder': (160, 180),
                    'hip_angle': (170, 180)
                },
                'common_issues': ['elbow_flare', 'hip_sag', 'neck_strain', 'partial_range'],
                'muscle_engagement': ['chest', 'triceps', 'shoulders', 'core']
            },
            'bicep_curl': {
                'key_angles': ['elbow', 'shoulder'],
                'ideal_ranges': {
                    'elbow': (30, 160),
                    'shoulder': (170, 180)
                },
                'common_issues': ['shoulder_raise', 'elbow_forward', 'momentum', 'partial_range'],
                'muscle_engagement': ['biceps', 'forearms']
            },
            'lunges': {
                'key_angles': ['front_knee', 'back_knee', 'hip'],
                'ideal_ranges': {
                    'front_knee': (70, 120),
                    'back_knee': (70, 120),
                    'torso_lean': (0, 15)
                },
                'common_issues': ['front_knee_over_toes', 'torso_lean', 'instability', 'short_step'],
                'muscle_engagement': ['quads', 'glutes', 'hamstrings', 'calves']
            }
        }
    
    def load_config(self, config_path: Optional[str]) -> Dict:
        """Load configuration from file"""
        if config_path:
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def analyze(self, angles: Dict[str, float],
                exercise_type: str,
                thresholds: Optional[Dict] = None,
                additional_metrics: Optional[Dict] = None) -> FormAnalysis:
        """
        Analyze exercise form
        
        Args:
            angles: Dictionary of joint angles
            exercise_type: Type of exercise
            thresholds: Custom thresholds for analysis
            additional_metrics: Additional metrics like velocity, symmetry
            
        Returns:
            Form analysis results
        """
        if not angles:
            return FormAnalysis(
                accuracy=0.0,
                issues=[FormIssue.NONE],
                suggestions=["No angle data available"],
                detailed_metrics={},
                severity="low",
                confidence=0.0
            )
        
        # Get exercise-specific guidelines
        guidelines = self.exercise_guidelines.get(exercise_type.lower(), {})
        
        # Use custom thresholds or defaults
        analysis_thresholds = thresholds or self.default_thresholds
        
        # Analyze each aspect of form
        analysis_results = {
            'range_of_motion': self.analyze_range_of_motion(angles, guidelines),
            'symmetry': self.analyze_symmetry(angles, additional_metrics),
            'alignment': self.analyze_alignment(angles, guidelines),
            'stability': self.analyze_stability(angles, additional_metrics),
            'speed_consistency': self.analyze_speed(additional_metrics),
            'smoothness': self.analyze_smoothness(additional_metrics)
        }
        
        # Identify issues
        issues = self.identify_issues(analysis_results, analysis_thresholds, guidelines)
        
        # Calculate overall accuracy
        accuracy = self.calculate_accuracy(analysis_results, analysis_thresholds)
        
        # Generate suggestions
        suggestions = self.generate_suggestions(issues, guidelines, accuracy)
        
        # Determine severity
        severity = self.determine_severity(issues, accuracy)
        
        # Calculate confidence
        confidence = self.calculate_confidence(angles, additional_metrics)
        
        return FormAnalysis(
            accuracy=accuracy,
            issues=issues,
            suggestions=suggestions,
            detailed_metrics=analysis_results,
            severity=severity,
            confidence=confidence
        )
    
    def analyze_range_of_motion(self, angles: Dict[str, float],
                               guidelines: Dict) -> Dict:
        """
        Analyze range of motion
        
        Args:
            angles: Joint angles
            guidelines: Exercise guidelines
            
        Returns:
            ROM analysis results
        """
        rom_scores = {}
        ideal_ranges = guidelines.get('ideal_ranges', {})
        
        for joint, angle in angles.items():
            if joint in ideal_ranges:
                min_ideal, max_ideal = ideal_ranges[joint]
                range_size = max_ideal - min_ideal
                
                if range_size > 0:
                    # Calculate how close angle is to ideal range
                    if min_ideal <= angle <= max_ideal:
                        # Within ideal range - perfect score
                        distance_to_mid = abs(angle - ((min_ideal + max_ideal) / 2))
                        score = 1.0 - (distance_to_mid / (range_size / 2))
                    else:
                        # Outside ideal range - penalize based on distance
                        if angle < min_ideal:
                            distance = min_ideal - angle
                        else:
                            distance = angle - max_ideal
                        
                        # Normalize penalty
                        penalty = min(distance / range_size, 1.0)
                        score = 1.0 - penalty
                    
                    rom_scores[joint] = max(0.0, min(1.0, score))
                else:
                    rom_scores[joint] = 1.0 if angle == min_ideal else 0.5
            else:
                # No specific guidelines for this joint
                rom_scores[joint] = 0.7  # Default score
        
        # Calculate overall ROM score
        if rom_scores:
            overall_score = np.mean(list(rom_scores.values()))
        else:
            overall_score = 0.5
        
        return {
            'scores': rom_scores,
            'overall': float(overall_score),
            'angles': angles,
            'ideal_ranges': ideal_ranges
        }
    
    def analyze_symmetry(self, angles: Dict[str, float],
                        additional_metrics: Optional[Dict]) -> Dict:
        """
        Analyze symmetry between left and right sides
        
        Args:
            angles: Joint angles
            additional_metrics: Additional metrics
            
        Returns:
            Symmetry analysis results
        """
        symmetry_scores = {}
        
        # Group left and right joints
        left_joints = {}
        right_joints = {}
        
        for joint, angle in angles.items():
            joint_lower = joint.lower()
            if 'left' in joint_lower:
                base_name = joint_lower.replace('left', '').replace('_', '').strip()
                left_joints[base_name] = angle
            elif 'right' in joint_lower:
                base_name = joint_lower.replace('right', '').replace('_', '').strip()
                right_joints[base_name] = angle
        
        # Compare corresponding joints
        common_joints = set(left_joints.keys()).intersection(set(right_joints.keys()))
        
        for joint in common_joints:
            left_angle = left_joints[joint]
            right_angle = right_joints[joint]
            
            # Calculate symmetry score
            if left_angle == 0 and right_angle == 0:
                symmetry = 1.0
            else:
                max_angle = max(abs(left_angle), abs(right_angle))
                angle_diff = abs(left_angle - right_angle)
                symmetry = 1.0 - (angle_diff / max_angle)
            
            symmetry_scores[joint] = max(0.0, min(1.0, symmetry))
        
        # Calculate overall symmetry
        if symmetry_scores:
            overall_symmetry = np.mean(list(symmetry_scores.values()))
        else:
            overall_symmetry = 0.7  # Default if no paired joints
        
        return {
            'scores': symmetry_scores,
            'overall': float(overall_symmetry),
            'left_angles': left_joints,
            'right_angles': right_joints,
            'paired_joints': list(common_joints)
        }
    
    def analyze_alignment(self, angles: Dict[str, float],
                         guidelines: Dict) -> Dict:
        """
        Analyze body alignment
        
        Args:
            angles: Joint angles
            guidelines: Exercise guidelines
            
        Returns:
            Alignment analysis results
        """
        alignment_issues = []
        alignment_scores = {}
        
        # Check for common alignment issues based on exercise type
        exercise_type = guidelines.get('name', '').lower()
        
        if 'squat' in exercise_type:
            # Check knee alignment
            if 'knee_angle' in angles:
                knee_angle = angles['knee_angle']
                # Ideally knee should be around 90-120 degrees at bottom
                if knee_angle < 70:
                    alignment_issues.append('too_deep')
                    alignment_scores['depth'] = 0.3
                elif knee_angle > 150:
                    alignment_issues.append('too_shallow')
                    alignment_scores['depth'] = 0.5
                else:
                    alignment_scores['depth'] = 1.0
            
            # Check torso alignment
            if 'torso_angle' in angles:
                torso_angle = angles['torso_angle']
                if abs(torso_angle) > 45:  # Excessive forward lean
                    alignment_issues.append('excessive_forward_lean')
                    alignment_scores['torso'] = 0.4
                elif abs(torso_angle) > 30:
                    alignment_issues.append('moderate_forward_lean')
                    alignment_scores['torso'] = 0.7
                else:
                    alignment_scores['torso'] = 1.0
        
        elif 'pushup' in exercise_type:
            # Check body straightness
            if 'hip_angle' in angles:
                hip_angle = angles['hip_angle']
                if hip_angle < 170:  # Hips sagging
                    alignment_issues.append('hip_sag')
                    alignment_scores['body_line'] = 0.5
                else:
                    alignment_scores['body_line'] = 1.0
            
            # Check elbow alignment
            if 'elbow_angle' in angles:
                elbow_angle = angles['elbow_angle']
                if elbow_angle < 80:  # Too narrow
                    alignment_issues.append('elbow_flare')
                    alignment_scores['elbow'] = 0.6
                else:
                    alignment_scores['elbow'] = 1.0
        
        # Calculate overall alignment score
        if alignment_scores:
            overall_score = np.mean(list(alignment_scores.values()))
        else:
            overall_score = 0.8  # Default score
        
        return {
            'scores': alignment_scores,
            'overall': float(overall_score),
            'issues': alignment_issues,
            'exercise_type': exercise_type
        }
    
    def analyze_stability(self, angles: Dict[str, float],
                         additional_metrics: Optional[Dict]) -> Dict:
        """
        Analyze movement stability
        
        Args:
            angles: Joint angles
            additional_metrics: Additional metrics
            
        Returns:
            Stability analysis results
        """
        stability_scores = {}
        
        if additional_metrics and 'velocities' in additional_metrics:
            velocities = additional_metrics['velocities']
            
            # Calculate velocity variance
            if velocities:
                velocity_array = np.array(velocities)
                velocity_var = np.var(velocity_array)
                
                # Lower variance = more stable
                max_expected_var = 100.0  # Arbitrary threshold
                stability = 1.0 - min(velocity_var / max_expected_var, 1.0)
                stability_scores['velocity_consistency'] = stability
            else:
                stability_scores['velocity_consistency'] = 0.7
        else:
            stability_scores['velocity_consistency'] = 0.7
        
        # Check for angle stability (minimal fluctuation)
        if angles:
            # Simulate angle changes (in real use, would have angle history)
            angle_values = list(angles.values())
            if len(angle_values) > 1:
                angle_changes = np.abs(np.diff(angle_values))
                avg_change = np.mean(angle_changes) if len(angle_changes) > 0 else 0
                
                # Smaller changes = more stable
                max_expected_change = 10.0  # Degrees
                angle_stability = 1.0 - min(avg_change / max_expected_change, 1.0)
                stability_scores['angle_stability'] = angle_stability
            else:
                stability_scores['angle_stability'] = 0.8
        
        # Calculate overall stability
        if stability_scores:
            overall_stability = np.mean(list(stability_scores.values()))
        else:
            overall_stability = 0.75
        
        return {
            'scores': stability_scores,
            'overall': float(overall_stability),
            'metrics_used': list(stability_scores.keys())
        }
    
    def analyze_speed(self, additional_metrics: Optional[Dict]) -> Dict:
        """
        Analyze movement speed consistency
        
        Args:
            additional_metrics: Additional metrics
            
        Returns:
            Speed analysis results
        """
        if additional_metrics and 'durations' in additional_metrics:
            durations = additional_metrics['durations']
            
            if len(durations) >= 3:
                # Calculate consistency of rep durations
                durations_array = np.array(durations)
                mean_duration = np.mean(durations_array)
                std_duration = np.std(durations_array)
                
                if mean_duration > 0:
                    cv = std_duration / mean_duration  # Coefficient of variation
                    # Lower CV = more consistent
                    consistency = 1.0 - min(cv, 1.0)
                else:
                    consistency = 0.5
                
                # Check if speed is appropriate for exercise
                # Different exercises have different ideal tempos
                if mean_duration < 1.0:  # Too fast
                    speed_appropriateness = 0.4
                    speed_issue = 'too_fast'
                elif mean_duration > 5.0:  # Too slow
                    speed_appropriateness = 0.6
                    speed_issue = 'too_slow'
                else:
                    speed_appropriateness = 0.9
                    speed_issue = 'appropriate'
                
                return {
                    'consistency': float(consistency),
                    'appropriateness': float(speed_appropriateness),
                    'mean_duration': float(mean_duration),
                    'std_duration': float(std_duration),
                    'issue': speed_issue,
                    'durations': durations
                }
        
        # Default values if no data
        return {
            'consistency': 0.7,
            'appropriateness': 0.8,
            'mean_duration': 2.0,
            'std_duration': 0.5,
            'issue': 'unknown',
            'durations': []
        }
    
    def analyze_smoothness(self, additional_metrics: Optional[Dict]) -> Dict:
        """
        Analyze movement smoothness
        
        Args:
            additional_metrics: Additional metrics
            
        Returns:
            Smoothness analysis results
        """
        if additional_metrics and 'accelerations' in additional_metrics:
            accelerations = additional_metrics['accelerations']
            
            if accelerations:
                accel_array = np.array(accelerations)
                
                # Calculate jerk (rate of change of acceleration)
                if len(accel_array) >= 2:
                    jerk = np.abs(np.diff(accel_array))
                    mean_jerk = np.mean(jerk) if len(jerk) > 0 else 0
                else:
                    mean_jerk = 0
                
                # Lower jerk = smoother movement
                max_expected_jerk = 50.0  # Arbitrary threshold
                smoothness = 1.0 - min(mean_jerk / max_expected_jerk, 1.0)
                
                # Check for abrupt changes
                abrupt_changes = np.sum(np.abs(accel_array) > 20)  # Threshold for abrupt change
                change_ratio = abrupt_changes / len(accel_array) if accel_array.size > 0 else 0
                
                return {
                    'smoothness': float(smoothness),
                    'mean_jerk': float(mean_jerk),
                    'abrupt_changes': int(abrupt_changes),
                    'change_ratio': float(change_ratio),
                    'accelerations': accelerations
                }
        
        # Default values
        return {
            'smoothness': 0.8,
            'mean_jerk': 5.0,
            'abrupt_changes': 0,
            'change_ratio': 0.0,
            'accelerations': []
        }
    
    def identify_issues(self, analysis_results: Dict,
                       thresholds: Dict,
                       guidelines: Dict) -> List[FormIssue]:
        """
        Identify form issues based on analysis results
        
        Args:
            analysis_results: Analysis results from all components
            thresholds: Threshold values for issues
            guidelines: Exercise guidelines
            
        Returns:
            List of form issues
        """
        issues = []
        
        # Check range of motion
        rom_analysis = analysis_results.get('range_of_motion', {})
        rom_score = rom_analysis.get('overall', 1.0)
        if rom_score < thresholds.get('range_of_motion', 0.7):
            issues.append(FormIssue.POOR_RANGE)
        
        # Check symmetry
        symmetry_analysis = analysis_results.get('symmetry', {})
        symmetry_score = symmetry_analysis.get('overall', 1.0)
        if symmetry_score < thresholds.get('symmetry', 0.85):
            issues.append(FormIssue.ASYMMETRY)
        
        # Check alignment
        alignment_analysis = analysis_results.get('alignment', {})
        alignment_score = alignment_analysis.get('overall', 1.0)
        if alignment_score < thresholds.get('alignment', 0.75):
            issues.append(FormIssue.ALIGNMENT)
        
        # Check stability
        stability_analysis = analysis_results.get('stability', {})
        stability_score = stability_analysis.get('overall', 1.0)
        if stability_score < thresholds.get('stability', 0.8):
            issues.append(FormIssue.STABILITY)
        
        # Check speed
        speed_analysis = analysis_results.get('speed_consistency', {})
        speed_score = speed_analysis.get('consistency', 1.0) * speed_analysis.get('appropriateness', 1.0)
        if speed_score < thresholds.get('speed', 0.6):
            issues.append(FormIssue.SPEED)
        
        # Check smoothness
        smoothness_analysis = analysis_results.get('smoothness', {})
        smoothness_score = smoothness_analysis.get('smoothness', 1.0)
        if smoothness_score < thresholds.get('smoothness', 0.7):
            # If not smooth, could be due to momentum or compensation
            if 'momentum' in guidelines.get('common_issues', []):
                issues.append(FormIssue.MOMENTUM)
            else:
                issues.append(FormIssue.COMPENSATION)
        
        # Check for specific exercise issues
        common_issues = guidelines.get('common_issues', [])
        if common_issues:
            # Here you would add logic to detect specific issues
            # based on the exercise type and angle patterns
            pass
        
        if not issues:
            issues.append(FormIssue.NONE)
        
        return issues
    
    def calculate_accuracy(self, analysis_results: Dict,
                          thresholds: Dict) -> float:
        """
        Calculate overall form accuracy
        
        Args:
            analysis_results: Analysis results from all components
            thresholds: Threshold values
            
        Returns:
            Accuracy score (0-100)
        """
        component_weights = {
            'range_of_motion': 0.25,
            'symmetry': 0.20,
            'alignment': 0.25,
            'stability': 0.15,
            'speed_consistency': 0.10,
            'smoothness': 0.05
        }
        
        weighted_score = 0
        total_weight = 0
        
        for component, weight in component_weights.items():
            if component in analysis_results:
                component_data = analysis_results[component]
                component_score = component_data.get('overall', 0.5)
                weighted_score += component_score * weight
                total_weight += weight
        
        if total_weight > 0:
            normalized_score = weighted_score / total_weight
        else:
            normalized_score = 0.5
        
        # Convert to percentage
        accuracy = normalized_score * 100
        
        return round(accuracy, 1)
    
    def generate_suggestions(self, issues: List[FormIssue],
                            guidelines: Dict,
                            accuracy: float) -> List[str]:
        """
        Generate form improvement suggestions
        
        Args:
            issues: List of form issues
            guidelines: Exercise guidelines
            accuracy: Overall accuracy score
            
        Returns:
            List of suggestions
        """
        suggestions = []
        
        # General suggestions based on accuracy
        if accuracy < 60:
            suggestions.append("Focus on mastering the basic movement pattern before adding weight or speed.")
        elif accuracy < 80:
            suggestions.append("Good form! Make minor adjustments to perfect your technique.")
        else:
            suggestions.append("Excellent form! Maintain this technique as you progress.")
        
        # Issue-specific suggestions
        issue_suggestions = {
            FormIssue.POOR_RANGE: "Focus on achieving full range of motion. Don't sacrifice form for depth.",
            FormIssue.ASYMMETRY: "Pay attention to both sides equally. Consider unilateral exercises to address imbalances.",
            FormIssue.ALIGNMENT: "Maintain proper body alignment. Record yourself to check your form.",
            FormIssue.STABILITY: "Control the movement throughout. Avoid jerky or unstable motions.",
            FormIssue.SPEED: "Control the tempo. Aim for 2-3 seconds on the concentric and eccentric phases.",
            FormIssue.MOMENTUM: "Avoid using momentum. Control the weight throughout the entire movement.",
            FormIssue.COMPENSATION: "Focus on the target muscle. Avoid using other muscle groups to assist.",
            FormIssue.BREATHING: "Breathe consistently. Exhale during the hardest part of the movement."
        }
        
        for issue in issues:
            if issue != FormIssue.NONE and issue in issue_suggestions:
                suggestions.append(issue_suggestions[issue])
        
        # Exercise-specific suggestions
        exercise_type = guidelines.get('name', '').lower()
        
        if 'squat' in exercise_type:
            suggestions.append("For squats: Keep chest up, knees tracking over toes, and weight in heels.")
        
        elif 'pushup' in exercise_type:
            suggestions.append("For pushups: Keep body in straight line, elbows at 45 degrees, and full range of motion.")
        
        elif 'bicep_curl' in exercise_type:
            suggestions.append("For curls: Keep elbows stationary, avoid swinging, and squeeze at the top.")
        
        elif 'lunges' in exercise_type:
            suggestions.append("For lunges: Keep torso upright, front knee behind toes, and control the descent.")
        
        # Limit number of suggestions
        return suggestions[:5]  # Return top 5 most important suggestions
    
    def determine_severity(self, issues: List[FormIssue], accuracy: float) -> str:
        """
        Determine severity of form issues
        
        Args:
            issues: List of form issues
            accuracy: Overall accuracy score
            
        Returns:
            Severity level (low, medium, high)
        """
        if accuracy >= 85 and FormIssue.NONE in issues:
            return "low"
        elif accuracy >= 70 or (FormIssue.NONE in issues and accuracy >= 60):
            return "medium"
        else:
            return "high"
    
    def calculate_confidence(self, angles: Dict[str, float],
                            additional_metrics: Optional[Dict]) -> float:
        """
        Calculate confidence in analysis
        
        Args:
            angles: Joint angles
            additional_metrics: Additional metrics
            
        Returns:
            Confidence score (0-1)
        """
        confidence_factors = []
        
        # Factor 1: Number of angles available
        num_angles = len(angles)
        if num_angles >= 3:
            confidence_factors.append(1.0)
        elif num_angles >= 1:
            confidence_factors.append(0.7)
        else:
            confidence_factors.append(0.3)
        
        # Factor 2: Quality of additional metrics
        if additional_metrics:
            num_metrics = len(additional_metrics)
            if num_metrics >= 3:
                confidence_factors.append(0.9)
            elif num_metrics >= 1:
                confidence_factors.append(0.6)
            else:
                confidence_factors.append(0.3)
        else:
            confidence_factors.append(0.3)
        
        # Factor 3: Angle consistency (if we have history)
        # This would require angle history data
        
        # Calculate overall confidence
        if confidence_factors:
            confidence = np.mean(confidence_factors)
        else:
            confidence = 0.5
        
        return round(confidence, 2)
    
    def generate_form_report(self, analysis: FormAnalysis,
                            exercise_type: str,
                            rep_count: int) -> Dict:
        """
        Generate comprehensive form report
        
        Args:
            analysis: Form analysis results
            exercise_type: Type of exercise
            rep_count: Number of repetitions
            
        Returns:
            Comprehensive form report
        """
        report = {
            'exercise': exercise_type,
            'timestamp': self.get_current_timestamp(),
            'rep_count': rep_count,
            'accuracy': analysis.accuracy,
            'severity': analysis.severity,
            'confidence': analysis.confidence,
            'issues': [issue.value for issue in analysis.issues],
            'suggestions': analysis.suggestions,
            'detailed_metrics': analysis.detailed_metrics,
            'rating': self.calculate_form_rating(analysis.accuracy, analysis.severity),
            'improvement_tips': self.get_improvement_tips(exercise_type, analysis.issues)
        }
        
        return report
    
    def get_current_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def calculate_form_rating(self, accuracy: float, severity: str) -> str:
        """
        Calculate form rating
        
        Args:
            accuracy: Accuracy score
            severity: Severity level
            
        Returns:
            Form rating (Excellent, Good, Fair, Poor)
        """
        if accuracy >= 90 and severity == "low":
            return "Excellent"
        elif accuracy >= 75:
            return "Good"
        elif accuracy >= 60:
            return "Fair"
        else:
            return "Poor"
    
    def get_improvement_tips(self, exercise_type: str,
                            issues: List[FormIssue]) -> List[str]:
        """
        Get improvement tips for specific exercise and issues
        
        Args:
            exercise_type: Type of exercise
            issues: Form issues
            
        Returns:
            List of improvement tips
        """
        tips = []
        
        # General tips
        general_tips = {
            'practice': "Practice with lighter weights or bodyweight to focus on form.",
            'video': "Record yourself to visually check your form.",
            'tempo': "Slow down the movement to improve control and awareness.",
            'mirror': "Use a mirror to monitor your form in real-time.",
            'warmup': "Properly warm up to improve mobility and movement quality."
        }
        
        tips.extend(list(general_tips.values())[:2])  # Add first 2 general tips
        
        # Exercise-specific tips
        exercise_tips = {
            'squat': [
                "Practice box squats to learn proper depth.",
                "Work on ankle mobility if heels rise.",
                "Strengthen glutes to improve hip stability."
            ],
            'pushup': [
                "Start with incline pushups if full pushups are difficult.",
                "Focus on engaging your core throughout the movement.",
                "Practice plank holds to improve core stability."
            ],
            'bicep_curl': [
                "Keep your back against a wall to prevent swinging.",
                "Focus on the mind-muscle connection with your biceps.",
                "Use lighter weights to perfect the movement pattern."
            ],
            'lunges': [
                "Hold onto something for balance if needed.",
                "Focus on keeping your torso upright.",
                "Practice stationary lunges before walking lunges."
            ]
        }
        
        if exercise_type.lower() in exercise_tips:
            tips.extend(exercise_tips[exercise_type.lower()][:2])
        
        return tips[:5]  # Return top 5 tips