import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import time

class RepState(Enum):
    START = "start"
    DOWN = "down"
    UP = "up"
    PAUSE = "pause"
    COMPLETE = "complete"

@dataclass
class RepData:
    """Data for a single repetition"""
    rep_number: int
    start_time: float
    end_time: float
    duration: float
    peak_angle: float
    valley_angle: float
    range_of_motion: float
    form_accuracy: float
    issues: List[str]

@dataclass
class SetData:
    """Data for a set"""
    set_number: int
    reps: List[RepData]
    start_time: float
    end_time: float
    total_duration: float
    avg_form_accuracy: float
    total_volume: float  # reps * weight (if applicable)

class SmartRepCounter:
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize smart rep counter
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        
        # Counter state
        self.rep_count = 0
        self.set_count = 0
        self.current_rep_start = None
        self.last_rep_end = None
        self.current_state = RepState.START
        
        # History
        self.rep_history: List[RepData] = []
        self.set_history: List[SetData] = []
        self.current_set_reps: List[RepData] = []
        
        # Thresholds
        self.angle_thresholds = self.config.get('angle_thresholds', {
            'min_angle': 30,
            'max_angle': 160,
            'rep_threshold': 20  # Degrees change required for rep
        })
        
        # Timing
        self.min_rep_duration = self.config.get('min_rep_duration', 0.5)  # seconds
        self.max_rep_duration = self.config.get('max_rep_duration', 10.0)  # seconds
        
        # Smoothing
        self.angle_history: List[float] = []
        self.max_history_length = 10
        self.velocity_history: List[float] = []
        
        # Exercise-specific settings
        self.exercise_type = None
        self.exercise_config = {}
    
    def configure_exercise(self, exercise_type: str, config: Dict):
        """
        Configure counter for specific exercise
        
        Args:
            exercise_type: Type of exercise
            config: Exercise-specific configuration
        """
        self.exercise_type = exercise_type
        self.exercise_config = config
        
        # Update thresholds based on exercise
        if exercise_type in ['bicep_curl', 'tricep_extension']:
            self.angle_thresholds.update({
                'min_angle': config.get('min_angle', 30),
                'max_angle': config.get('max_angle', 160),
                'rep_threshold': 25
            })
        elif exercise_type in ['squat', 'lunges']:
            self.angle_thresholds.update({
                'min_angle': config.get('min_angle', 70),
                'max_angle': config.get('max_angle', 170),
                'rep_threshold': 30
            })
        elif exercise_type == 'pushup':
            self.angle_thresholds.update({
                'min_angle': config.get('min_angle', 80),
                'max_angle': config.get('max_angle', 170),
                'rep_threshold': 25
            })
    
    def update(self, angle: float, form_accuracy: float = 1.0, 
               timestamp: Optional[float] = None) -> Dict:
        """
        Update counter with new angle measurement
        
        Args:
            angle: Current joint angle in degrees
            form_accuracy: Current form accuracy (0-1)
            timestamp: Optional timestamp (defaults to current time)
            
        Returns:
            Dictionary with counter state and any detected events
        """
        if timestamp is None:
            timestamp = time.time()
        
        # Smooth angle using moving average
        smoothed_angle = self.smooth_angle(angle)
        
        # Calculate velocity
        velocity = self.calculate_velocity(smoothed_angle, timestamp)
        
        # Detect rep based on state machine
        events = self.detect_rep(smoothed_angle, velocity, timestamp, form_accuracy)
        
        return {
            'rep_count': self.rep_count,
            'set_count': self.set_count,
            'current_state': self.current_state.value,
            'current_angle': smoothed_angle,
            'velocity': velocity,
            'events': events,
            'rep_history': len(self.rep_history),
            'set_history': len(self.set_history)
        }
    
    def smooth_angle(self, angle: float) -> float:
        """
        Smooth angle using moving average
        
        Args:
            angle: Raw angle measurement
            
        Returns:
            Smoothed angle
        """
        self.angle_history.append(angle)
        if len(self.angle_history) > self.max_history_length:
            self.angle_history.pop(0)
        
        if self.angle_history:
            return np.mean(self.angle_history)
        else:
            return angle
    
    def calculate_velocity(self, angle: float, timestamp: float) -> float:
        """
        Calculate angular velocity
        
        Args:
            angle: Current angle
            timestamp: Current timestamp
            
        Returns:
            Angular velocity in degrees per second
        """
        if len(self.angle_history) >= 2:
            # Get previous angle and time
            prev_angle = self.angle_history[-2] if len(self.angle_history) >= 2 else angle
            
            # Estimate time difference (could be improved with actual timestamps)
            time_diff = 0.1  # Assume 100ms between updates
            
            velocity = (angle - prev_angle) / time_diff
            
            # Store velocity for smoothing
            self.velocity_history.append(velocity)
            if len(self.velocity_history) > self.max_history_length:
                self.velocity_history.pop(0)
            
            if self.velocity_history:
                return np.mean(self.velocity_history)
        
        return 0.0
    
    def detect_rep(self, angle: float, velocity: float, 
                   timestamp: float, form_accuracy: float) -> Dict:
        """
        Detect repetition using state machine
        
        Args:
            angle: Current angle
            velocity: Angular velocity
            timestamp: Current timestamp
            form_accuracy: Form accuracy
            
        Returns:
            Dictionary of detected events
        """
        events = {}
        min_angle = self.angle_thresholds['min_angle']
        max_angle = self.angle_thresholds['max_angle']
        rep_threshold = self.angle_thresholds['rep_threshold']
        
        # State machine for rep detection
        if self.current_state == RepState.START:
            # Looking for start of rep
            if angle < max_angle - rep_threshold:
                self.current_state = RepState.DOWN
                self.current_rep_start = timestamp
                events['rep_started'] = True
        
        elif self.current_state == RepState.DOWN:
            # Moving down (flexion for most exercises)
            if angle <= min_angle:
                self.current_state = RepState.UP
                events['bottom_reached'] = True
            
            # Check for sticking point (velocity near zero)
            if abs(velocity) < 5.0 and angle < max_angle - rep_threshold:
                events['sticking_point'] = True
        
        elif self.current_state == RepState.UP:
            # Moving up (extension for most exercises)
            if angle >= max_angle - rep_threshold:
                # Check if this was a valid rep
                if self.validate_rep(timestamp):
                    self.complete_rep(timestamp, form_accuracy)
                    events['rep_completed'] = True
                    self.current_state = RepState.START
                else:
                    # Invalid rep - reset
                    self.current_state = RepState.START
                    events['invalid_rep'] = True
            
            # Check for sticking point
            if abs(velocity) < 5.0 and angle > min_angle:
                events['sticking_point'] = True
        
        elif self.current_state == RepState.PAUSE:
            # In pause state (between reps)
            if angle < max_angle - rep_threshold:
                self.current_state = RepState.DOWN
                self.current_rep_start = timestamp
                events['rep_started'] = True
        
        # Check for pause between reps
        if self.current_state == RepState.START and self.last_rep_end:
            time_since_last_rep = timestamp - self.last_rep_end
            if time_since_last_rep > 3.0:  # 3 seconds of no movement
                self.current_state = RepState.PAUSE
                events['entered_pause'] = True
        
        return events
    
    def validate_rep(self, timestamp: float) -> bool:
        """
        Validate if detected movement qualifies as a rep
        
        Args:
            timestamp: Current timestamp
            
        Returns:
            True if valid rep, False otherwise
        """
        if self.current_rep_start is None:
            return False
        
        # Check rep duration
        rep_duration = timestamp - self.current_rep_start
        if (rep_duration < self.min_rep_duration or 
            rep_duration > self.max_rep_duration):
            return False
        
        # Check for sufficient range of motion
        if len(self.angle_history) >= 5:
            recent_angles = self.angle_history[-5:]
            angle_range = max(recent_angles) - min(recent_angles)
            if angle_range < self.angle_thresholds['rep_threshold'] * 0.5:
                return False
        
        return True
    
    def complete_rep(self, timestamp: float, form_accuracy: float):
        """
        Complete a rep and record data
        
        Args:
            timestamp: Rep completion timestamp
            form_accuracy: Form accuracy for this rep
        """
        if self.current_rep_start is None:
            return
        
        # Calculate rep metrics
        rep_duration = timestamp - self.current_rep_start
        
        # Get angle range for this rep
        rep_angles = self.angle_history[-self.max_history_length:]  # Last N angles
        peak_angle = max(rep_angles) if rep_angles else 0
        valley_angle = min(rep_angles) if rep_angles else 0
        rom = peak_angle - valley_angle
        
        # Create rep data
        rep_data = RepData(
            rep_number=self.rep_count + 1,
            start_time=self.current_rep_start,
            end_time=timestamp,
            duration=rep_duration,
            peak_angle=peak_angle,
            valley_angle=valley_angle,
            range_of_motion=rom,
            form_accuracy=form_accuracy,
            issues=self.detect_rep_issues(rep_duration, rom, form_accuracy)
        )
        
        # Update counters
        self.rep_count += 1
        self.rep_history.append(rep_data)
        self.current_set_reps.append(rep_data)
        self.last_rep_end = timestamp
        self.current_rep_start = None
        
        # Check for set completion
        target_reps = self.exercise_config.get('target_reps', 10)
        if len(self.current_set_reps) >= target_reps:
            self.complete_set(timestamp)
    
    def detect_rep_issues(self, duration: float, rom: float, 
                          form_accuracy: float) -> List[str]:
        """
        Detect issues with a rep
        
        Args:
            duration: Rep duration in seconds
            rom: Range of motion in degrees
            form_accuracy: Form accuracy (0-1)
            
        Returns:
            List of issues detected
        """
        issues = []
        
        # Check duration
        if duration < 1.0:
            issues.append('too_fast')
        elif duration > 5.0:
            issues.append('too_slow')
        
        # Check range of motion
        min_rom = self.angle_thresholds['rep_threshold'] * 0.7
        if rom < min_rom:
            issues.append('partial_rom')
        
        # Check form accuracy
        if form_accuracy < 0.7:
            issues.append('poor_form')
        
        return issues
    
    def complete_set(self, timestamp: float):
        """
        Complete a set and record data
        
        Args:
            timestamp: Set completion timestamp
        """
        if not self.current_set_reps:
            return
        
        # Calculate set metrics
        set_start = self.current_set_reps[0].start_time
        set_duration = timestamp - set_start
        
        # Calculate average form accuracy
        avg_form_accuracy = np.mean([rep.form_accuracy for rep in self.current_set_reps])
        
        # Calculate volume (if weight is known)
        weight = self.exercise_config.get('weight', 0)
        total_volume = len(self.current_set_reps) * weight
        
        # Create set data
        set_data = SetData(
            set_number=self.set_count + 1,
            reps=self.current_set_reps.copy(),
            start_time=set_start,
            end_time=timestamp,
            total_duration=set_duration,
            avg_form_accuracy=avg_form_accuracy,
            total_volume=total_volume
        )
        
        # Update counters
        self.set_count += 1
        self.set_history.append(set_data)
        self.current_set_reps.clear()
    
    def get_current_stats(self) -> Dict:
        """
        Get current counter statistics
        
        Returns:
            Dictionary of current stats
        """
        if not self.rep_history:
            return {
                'total_reps': 0,
                'total_sets': 0,
                'avg_form_accuracy': 0,
                'current_set_reps': 0,
                'workout_duration': 0
            }
        
        # Calculate average form accuracy
        if self.rep_history:
            avg_form_accuracy = np.mean([rep.form_accuracy for rep in self.rep_history])
        else:
            avg_form_accuracy = 0
        
        # Calculate workout duration
        if self.rep_history:
            workout_start = self.rep_history[0].start_time
            workout_duration = time.time() - workout_start
        else:
            workout_duration = 0
        
        return {
            'total_reps': self.rep_count,
            'total_sets': self.set_count,
            'avg_form_accuracy': round(avg_form_accuracy, 2),
            'current_set_reps': len(self.current_set_reps),
            'workout_duration': round(workout_duration, 1),
            'current_state': self.current_state.value
        }
    
    def get_detailed_analysis(self) -> Dict:
        """
        Get detailed analysis of all reps
        
        Returns:
            Detailed analysis dictionary
        """
        if not self.rep_history:
            return {}
        
        # Calculate rep statistics
        rep_durations = [rep.duration for rep in self.rep_history]
        rep_roms = [rep.range_of_motion for rep in self.rep_history]
        rep_accuracies = [rep.form_accuracy for rep in self.rep_history]
        
        # Calculate consistency metrics
        duration_consistency = 1.0 - (np.std(rep_durations) / np.mean(rep_durations)) if rep_durations else 0
        rom_consistency = 1.0 - (np.std(rep_roms) / np.mean(rep_roms)) if rep_roms else 0
        
        # Detect fatigue (increasing rep durations or decreasing ROM)
        fatigue_trend = 0
        if len(rep_durations) >= 3:
            # Simple linear trend
            x = np.arange(len(rep_durations))
            duration_trend = np.polyfit(x, rep_durations, 1)[0]
            rom_trend = np.polyfit(x, rep_roms, 1)[0] if len(rep_roms) >= 3 else 0
            
            # Positive duration trend or negative ROM trend indicates fatigue
            if duration_trend > 0.1 or rom_trend < -1.0:
                fatigue_trend = 1
        
        return {
            'total_reps': self.rep_count,
            'total_sets': self.set_count,
            'avg_rep_duration': round(np.mean(rep_durations), 2) if rep_durations else 0,
            'avg_rom': round(np.mean(rep_roms), 1) if rep_roms else 0,
            'avg_form_accuracy': round(np.mean(rep_accuracies), 2) if rep_accuracies else 0,
            'duration_consistency': round(duration_consistency, 2),
            'rom_consistency': round(rom_consistency, 2),
            'fatigue_detected': bool(fatigue_trend),
            'best_rep': max(self.rep_history, key=lambda r: r.form_accuracy).rep_number if self.rep_history else 0,
            'worst_rep': min(self.rep_history, key=lambda r: r.form_accuracy).rep_number if self.rep_history else 0,
            'rep_by_rep_data': [
                {
                    'rep': rep.rep_number,
                    'duration': round(rep.duration, 2),
                    'rom': round(rep.range_of_motion, 1),
                    'accuracy': round(rep.form_accuracy, 2),
                    'issues': rep.issues
                }
                for rep in self.rep_history[-10:]  # Last 10 reps
            ]
        }
    
    def get_performance_score(self) -> float:
        """
        Calculate overall performance score
        
        Returns:
            Performance score (0-100)
        """
        if not self.rep_history:
            return 0.0
        
        # Weights for different factors
        weights = {
            'form_accuracy': 0.4,
            'consistency': 0.3,
            'rom_quality': 0.2,
            'fatigue_resistance': 0.1
        }
        
        # Calculate individual scores
        form_scores = [rep.form_accuracy for rep in self.rep_history]
        form_score = np.mean(form_scores) * 100 if form_scores else 0
        
        # Consistency score (based on rep duration and ROM consistency)
        rep_durations = [rep.duration for rep in self.rep_history]
        if len(rep_durations) >= 2:
            duration_cv = np.std(rep_durations) / np.mean(rep_durations)
            consistency_score = max(0, 100 - (duration_cv * 100))
        else:
            consistency_score = 80  # Default
        
        # ROM quality score
        target_rom = self.angle_thresholds['max_angle'] - self.angle_thresholds['min_angle']
        rom_scores = []
        for rep in self.rep_history:
            rom_ratio = rep.range_of_motion / target_rom if target_rom > 0 else 1.0
            rom_score = min(rom_ratio, 1.0) * 100
            rom_scores.append(rom_score)
        
        rom_quality_score = np.mean(rom_scores) if rom_scores else 0
        
        # Fatigue resistance score
        if len(self.rep_history) >= 5:
            first_half = self.rep_history[:len(self.rep_history)//2]
            second_half = self.rep_history[len(self.rep_history)//2:]
            
            first_avg = np.mean([rep.form_accuracy for rep in first_half])
            second_avg = np.mean([rep.form_accuracy for rep in second_half])
            
            fatigue_resistance = (second_avg / first_avg) * 100 if first_avg > 0 else 100
            fatigue_score = min(fatigue_resistance, 100)
        else:
            fatigue_score = 90  # Default
        
        # Calculate weighted score
        total_score = (
            weights['form_accuracy'] * form_score +
            weights['consistency'] * consistency_score +
            weights['rom_quality'] * rom_quality_score +
            weights['fatigue_resistance'] * fatigue_score
        )
        
        return round(total_score, 1)
    
    def reset(self):
        """Reset the counter"""
        self.rep_count = 0
        self.set_count = 0
        self.current_rep_start = None
        self.last_rep_end = None
        self.current_state = RepState.START
        self.rep_history.clear()
        self.set_history.clear()
        self.current_set_reps.clear()
        self.angle_history.clear()
        self.velocity_history.clear()
    
    def export_data(self) -> Dict:
        """
        Export all counter data
        
        Returns:
            Dictionary with all counter data
        """
        return {
            'exercise_type': self.exercise_type,
            'exercise_config': self.exercise_config,
            'rep_count': self.rep_count,
            'set_count': self.set_count,
            'rep_history': [
                {
                    'rep_number': rep.rep_number,
                    'start_time': rep.start_time,
                    'end_time': rep.end_time,
                    'duration': rep.duration,
                    'peak_angle': rep.peak_angle,
                    'valley_angle': rep.valley_angle,
                    'range_of_motion': rep.range_of_motion,
                    'form_accuracy': rep.form_accuracy,
                    'issues': rep.issues
                }
                for rep in self.rep_history
            ],
            'set_history': [
                {
                    'set_number': set_data.set_number,
                    'rep_count': len(set_data.reps),
                    'start_time': set_data.start_time,
                    'end_time': set_data.end_time,
                    'total_duration': set_data.total_duration,
                    'avg_form_accuracy': set_data.avg_form_accuracy,
                    'total_volume': set_data.total_volume
                }
                for set_data in self.set_history
            ],
            'performance_score': self.get_performance_score(),
            'detailed_analysis': self.get_detailed_analysis(),
            'timestamp': time.time()
        }