import random
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime

class FeedbackType(Enum):
    POSITIVE = "positive"
    CORRECTIVE = "corrective"
    WARNING = "warning"
    ENCOURAGEMENT = "encouragement"
    TECHNICAL = "technical"
    SAFETY = "safety"

class FeedbackPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class Feedback:
    """Feedback data structure"""
    type: FeedbackType
    priority: FeedbackPriority
    message: str
    timestamp: str
    exercise: str
    rep_number: int
    metrics: Dict[str, float]
    suggestions: List[str]
    audio_cue: Optional[str] = None
    visual_cue: Optional[str] = None

class RealTimeFeedback:
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize real-time feedback generator
        
        Args:
            config_path: Path to feedback configuration file
        """
        self.config = self.load_config(config_path)
        
        # Feedback templates
        self.templates = self.load_templates()
        
        # Feedback history
        self.feedback_history: List[Feedback] = []
        self.max_history = 100
        
        # Recent feedback tracking (to avoid repetition)
        self.recent_feedback: List[str] = []
        self.max_recent = 10
        
        # User adaptation
        self.user_preferences = {}
        self.feedback_frequency = 0.5  # How often to give feedback (0-1)
        
        # Exercise-specific feedback rules
        self.exercise_rules = self.load_exercise_rules()
    
    def load_config(self, config_path: Optional[str]) -> Dict:
        """Load configuration from file"""
        if config_path:
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def load_templates(self) -> Dict:
        """Load feedback templates"""
        return {
            FeedbackType.POSITIVE: [
                "Perfect form! Keep it up!",
                "Excellent technique!",
                "Great control on that rep!",
                "Beautiful range of motion!",
                "That's textbook form!",
                "Perfect execution!",
                "Great mind-muscle connection!",
                "Excellent tempo control!",
                "Perfect breathing pattern!",
                "Outstanding form consistency!"
            ],
            FeedbackType.CORRECTIVE: [
                "Try to {action} for better form.",
                "Focus on {focus_area} during the movement.",
                "Adjust your {body_part} position slightly.",
                "To improve form: {suggestion}",
                "Pay attention to your {joint} alignment.",
                "Work on {correction} for better results.",
                "For proper form, ensure {requirement}.",
                "Correct your {aspect} by {adjustment}."
            ],
            FeedbackType.WARNING: [
                "Warning: {issue} detected. Adjust immediately.",
                "Caution: {issue}. This could lead to injury.",
                "Be careful with your {body_part} position.",
                "Warning: Form breakdown detected on rep {rep}.",
                "Attention: {issue} needs correction.",
                "Form alert: {issue} requires immediate attention."
            ],
            FeedbackType.ENCOURAGEMENT: [
                "You're getting better with each rep!",
                "Great effort! Keep pushing!",
                "You're making excellent progress!",
                "Stay focused, you're doing great!",
                "The effort shows! Keep it up!",
                "You're building great habits!",
                "Consistency is key - you've got this!",
                "Every rep counts - great work!"
            ],
            FeedbackType.TECHNICAL: [
                "Technical tip: {tip}",
                "For optimal muscle engagement: {advice}",
                "Physics tip: {physics_concept} improves efficiency.",
                "Biomechanics note: {note}",
                "Training science: {science_fact}",
                "Advanced technique: {technique}"
            ],
            FeedbackType.SAFETY: [
                "Safety first: {safety_rule}",
                "Important: {safety_reminder} to prevent injury.",
                "For joint health: {joint_protection}",
                "Injury prevention: {prevention_tip}",
                "Recovery tip: {recovery_advice} between sets."
            ]
        }
    
    def load_exercise_rules(self) -> Dict:
        """Load exercise-specific feedback rules"""
        return {
            'squat': {
                'common_issues': {
                    'knee_valgus': {
                        'detection': {'knee_alignment': 0.7},
                        'feedback': "Keep knees tracking over toes, not caving inward.",
                        'priority': FeedbackPriority.HIGH,
                        'correction': "Imagine spreading the floor with your feet."
                    },
                    'heels_rising': {
                        'detection': {'ankle_mobility': 0.6},
                        'feedback': "Keep weight in your heels, not toes.",
                        'priority': FeedbackPriority.MEDIUM,
                        'correction': "Focus on sitting back into the squat."
                    },
                    'butt_wink': {
                        'detection': {'hip_mobility': 0.5},
                        'feedback': "Maintain neutral spine at the bottom.",
                        'priority': FeedbackPriority.MEDIUM,
                        'correction': "Don't go deeper than your mobility allows."
                    }
                },
                'positive_cues': [
                    "Chest up, back straight!",
                    "Drive through your heels!",
                    "Brace your core!",
                    "Hips back first!"
                ]
            },
            'pushup': {
                'common_issues': {
                    'hip_sag': {
                        'detection': {'body_alignment': 0.7},
                        'feedback': "Keep your body in a straight line.",
                        'priority': FeedbackPriority.HIGH,
                        'correction': "Engage your core and glutes."
                    },
                    'elbow_flare': {
                        'detection': {'elbow_angle': 0.6},
                        'feedback': "Keep elbows at 45-degree angle.",
                        'priority': FeedbackPriority.MEDIUM,
                        'correction': "Imagine making an arrow with your body."
                    },
                    'neck_strain': {
                        'detection': {'neck_position': 0.8},
                        'feedback': "Keep neck neutral, looking slightly ahead.",
                        'priority': FeedbackPriority.LOW,
                        'correction': "Focus on a spot on the floor."
                    }
                },
                'positive_cues': [
                    "Body straight like a plank!",
                    "Full range of motion!",
                    "Control the descent!",
                    "Squeeze at the top!"
                ]
            },
            'bicep_curl': {
                'common_issues': {
                    'shoulder_raise': {
                        'detection': {'shoulder_stability': 0.7},
                        'feedback': "Keep shoulders down and back.",
                        'priority': FeedbackPriority.MEDIUM,
                        'correction': "Imagine holding pencils under your armpits."
                    },
                    'elbow_forward': {
                        'detection': {'elbow_position': 0.6},
                        'feedback': "Keep elbows stationary at your sides.",
                        'priority': FeedbackPriority.MEDIUM,
                        'correction': "Pin your elbows to your rib cage."
                    },
                    'swinging': {
                        'detection': {'momentum': 0.5},
                        'feedback': "Control the weight, don't use momentum.",
                        'priority': FeedbackPriority.HIGH,
                        'correction': "Use lighter weight if needed."
                    }
                },
                'positive_cues': [
                    "Squeeze the bicep at the top!",
                    "Control the negative!",
                    "Full extension at the bottom!",
                    "Mind-muscle connection!"
                ]
            }
        }
    
    def generate(self, form_analysis: Dict, rep_data: Dict,
                exercise_type: str, rep_number: int) -> Optional[Feedback]:
        """
        Generate real-time feedback
        
        Args:
            form_analysis: Form analysis results
            rep_data: Repetition data
            exercise_type: Type of exercise
            rep_number: Current rep number
            
        Returns:
            Feedback object or None if no feedback needed
        """
        # Check if we should give feedback (avoid feedback overload)
        if not self.should_give_feedback(rep_number):
            return None
        
        # Analyze form to determine feedback type
        feedback_type, priority, message, suggestions = self.analyze_form(
            form_analysis, rep_data, exercise_type, rep_number
        )
        
        if not message:
            return None
        
        # Check if similar feedback was recently given
        if self.is_recent_feedback(message):
            return None
        
        # Create feedback object
        feedback = Feedback(
            type=feedback_type,
            priority=priority,
            message=message,
            timestamp=datetime.now().isoformat(),
            exercise=exercise_type,
            rep_number=rep_number,
            metrics=form_analysis.get('detailed_metrics', {}),
            suggestions=suggestions,
            audio_cue=self.get_audio_cue(feedback_type, priority),
            visual_cue=self.get_visual_cue(feedback_type, priority)
        )
        
        # Store in history
        self.feedback_history.append(feedback)
        if len(self.feedback_history) > self.max_history:
            self.feedback_history.pop(0)
        
        # Add to recent feedback
        self.recent_feedback.append(message)
        if len(self.recent_feedback) > self.max_recent:
            self.recent_feedback.pop(0)
        
        return feedback
    
    def should_give_feedback(self, rep_number: int) -> bool:
        """
        Determine if feedback should be given
        
        Args:
            rep_number: Current rep number
            
        Returns:
            True if feedback should be given
        """
        # Don't give feedback on first few reps
        if rep_number <= 2:
            return False
        
        # Randomize feedback frequency
        if random.random() > self.feedback_frequency:
            return False
        
        # Don't give feedback too frequently
        if len(self.feedback_history) >= 3:
            last_feedback = self.feedback_history[-1]
            time_since_last = datetime.now().isoformat() > last_feedback.timestamp
            
            # Very rough time check (in production, use actual timestamps)
            if rep_number - last_feedback.rep_number < 3:
                return False
        
        return True
    
    def analyze_form(self, form_analysis: Dict, rep_data: Dict,
                    exercise_type: str, rep_number: int) -> Tuple:
        """
        Analyze form to generate appropriate feedback
        
        Returns:
            Tuple of (feedback_type, priority, message, suggestions)
        """
        accuracy = form_analysis.get('accuracy', 100)
        issues = form_analysis.get('issues', [])
        severity = form_analysis.get('severity', 'low')
        
        # Get exercise-specific rules
        exercise_rules = self.exercise_rules.get(exercise_type.lower(), {})
        
        # Check for critical issues first
        critical_issues = self.detect_critical_issues(form_analysis, exercise_rules)
        if critical_issues:
            issue = critical_issues[0]
            rule = exercise_rules.get('common_issues', {}).get(issue, {})
            
            message = self.format_feedback(
                FeedbackType.WARNING,
                issue=rule.get('feedback', 'Form issue detected'),
                rep=rep_number
            )
            
            return (
                FeedbackType.WARNING,
                FeedbackPriority.CRITICAL,
                message,
                [rule.get('correction', 'Adjust form immediately')]
            )
        
        # Check accuracy level
        if accuracy >= 90:
            # Excellent form - give positive feedback
            if rep_number % 5 == 0:  # Every 5th excellent rep
                message = random.choice(self.templates[FeedbackType.POSITIVE])
                return (
                    FeedbackType.POSITIVE,
                    FeedbackPriority.LOW,
                    message,
                    ["Keep up the great work!"]
                )
        
        elif accuracy >= 75:
            # Good form - occasional encouragement or minor corrections
            if random.random() < 0.3:  # 30% chance
                if issues:
                    # Give minor correction
                    issue = issues[0]
                    correction = self.get_correction_suggestion(issue, exercise_rules)
                    
                    message = self.format_feedback(
                        FeedbackType.CORRECTIVE,
                        action=correction,
                        focus_area=self.get_focus_area(issue),
                        suggestion=correction
                    )
                    
                    return (
                        FeedbackType.CORRECTIVE,
                        FeedbackPriority.LOW,
                        message,
                        [correction]
                    )
                else:
                    # Give encouragement
                    message = random.choice(self.templates[FeedbackType.ENCOURAGEMENT])
                    return (
                        FeedbackType.ENCOURAGEMENT,
                        FeedbackPriority.LOW,
                        message,
                        []
                    )
        
        else:
            # Poor form - needs correction
            if issues:
                # Get the most important issue
                main_issue = self.get_main_issue(issues, exercise_rules)
                
                # Get correction
                correction = self.get_correction_suggestion(main_issue, exercise_rules)
                
                # Determine priority based on severity
                priority = FeedbackPriority.HIGH if severity == 'high' else FeedbackPriority.MEDIUM
                
                message = self.format_feedback(
                    FeedbackType.CORRECTIVE,
                    action=correction,
                    body_part=self.get_body_part(main_issue),
                    correction=correction,
                    aspect=main_issue.replace('_', ' ')
                )
                
                return (
                    FeedbackType.CORRECTIVE,
                    priority,
                    message,
                    [correction, "Focus on quality over quantity"]
                )
        
        # Default: no feedback needed
        return None, None, None, []
    
    def detect_critical_issues(self, form_analysis: Dict,
                              exercise_rules: Dict) -> List[str]:
        """
        Detect critical form issues that require immediate attention
        
        Args:
            form_analysis: Form analysis results
            exercise_rules: Exercise-specific rules
            
        Returns:
            List of critical issues
        """
        critical_issues = []
        
        # Check for safety issues
        metrics = form_analysis.get('detailed_metrics', {})
        
        # Example critical issues detection
        if 'alignment' in metrics:
            alignment_score = metrics['alignment'].get('overall', 1.0)
            if alignment_score < 0.5:
                critical_issues.append('poor_alignment')
        
        if 'range_of_motion' in metrics:
            rom_score = metrics['range_of_motion'].get('overall', 1.0)
            if rom_score < 0.4:
                critical_issues.append('dangerous_range')
        
        # Check exercise-specific critical issues
        common_issues = exercise_rules.get('common_issues', {})
        for issue, rule in common_issues.items():
            if rule.get('priority') == FeedbackPriority.CRITICAL:
                # Check if this issue is present
                detection_metrics = rule.get('detection', {})
                for metric, threshold in detection_metrics.items():
                    if metric in metrics:
                        metric_value = metrics[metric].get('overall', 1.0)
                        if metric_value < threshold:
                            critical_issues.append(issue)
                            break
        
        return critical_issues
    
    def get_main_issue(self, issues: List[str], exercise_rules: Dict) -> str:
        """
        Get the most important issue to address
        
        Args:
            issues: List of form issues
            exercise_rules: Exercise-specific rules
            
        Returns:
            Main issue to address
        """
        if not issues:
            return ""
        
        # Prioritize based on exercise rules
        common_issues = exercise_rules.get('common_issues', {})
        
        for issue in issues:
            if issue in common_issues:
                priority = common_issues[issue].get('priority', FeedbackPriority.MEDIUM)
                if priority in [FeedbackPriority.HIGH, FeedbackPriority.CRITICAL]:
                    return issue
        
        # Return first issue if no priorities found
        return issues[0]
    
    def get_correction_suggestion(self, issue: str, exercise_rules: Dict) -> str:
        """
        Get correction suggestion for an issue
        
        Args:
            issue: Form issue
            exercise_rules: Exercise-specific rules
            
        Returns:
            Correction suggestion
        """
        # Check exercise-specific corrections
        common_issues = exercise_rules.get('common_issues', {})
        if issue in common_issues:
            return common_issues[issue].get('correction', 'Adjust your form')
        
        # Default corrections
        default_corrections = {
            'poor_range': "Focus on full range of motion",
            'asymmetry': "Pay equal attention to both sides",
            'alignment': "Maintain proper body alignment",
            'stability': "Control the movement throughout",
            'speed': "Slow down and control the tempo",
            'momentum': "Avoid swinging, use muscle control"
        }
        
        return default_corrections.get(issue, "Focus on proper form")
    
    def get_focus_area(self, issue: str) -> str:
        """Get focus area for an issue"""
        focus_areas = {
            'poor_range': "range of motion",
            'asymmetry': "both sides equally",
            'alignment': "body positioning",
            'stability': "movement control",
            'speed': "tempo",
            'momentum': "controlled movement"
        }
        
        return focus_areas.get(issue, "form")
    
    def get_body_part(self, issue: str) -> str:
        """Get body part for an issue"""
        body_parts = {
            'knee_valgus': "knees",
            'heels_rising': "feet",
            'hip_sag': "hips",
            'elbow_flare': "elbows",
            'shoulder_raise': "shoulders",
            'neck_strain': "neck"
        }
        
        return body_parts.get(issue, "form")
    
    def format_feedback(self, feedback_type: FeedbackType, **kwargs) -> str:
        """
        Format feedback message with placeholders
        
        Args:
            feedback_type: Type of feedback
            **kwargs: Values for placeholders
            
        Returns:
            Formatted feedback message
        """
        templates = self.templates.get(feedback_type, [])
        if not templates:
            return ""
        
        # Select random template
        template = random.choice(templates)
        
        # Replace placeholders
        for key, value in kwargs.items():
            placeholder = f"{{{key}}}"
            if placeholder in template:
                template = template.replace(placeholder, str(value))
        
        return template
    
    def is_recent_feedback(self, message: str) -> bool:
        """
        Check if similar feedback was recently given
        
        Args:
            message: Feedback message
            
        Returns:
            True if similar feedback was recent
        """
        # Simple check for message similarity
        for recent in self.recent_feedback:
            # Check if messages are similar (same first few words)
            recent_start = ' '.join(recent.split()[:3])
            message_start = ' '.join(message.split()[:3])
            
            if recent_start == message_start:
                return True
        
        return False
    
    def get_audio_cue(self, feedback_type: FeedbackType,
                     priority: FeedbackPriority) -> Optional[str]:
        """
        Get audio cue for feedback
        
        Args:
            feedback_type: Type of feedback
            priority: Feedback priority
            
        Returns:
            Audio cue identifier or None
        """
        audio_cues = {
            FeedbackType.POSITIVE: {
                FeedbackPriority.LOW: "positive_beep",
                FeedbackPriority.MEDIUM: "double_beep",
                FeedbackPriority.HIGH: "triple_beep"
            },
            FeedbackType.CORRECTIVE: {
                FeedbackPriority.LOW: "gentle_alert",
                FeedbackPriority.MEDIUM: "medium_alert",
                FeedbackPriority.HIGH: "urgent_alert",
                FeedbackPriority.CRITICAL: "critical_alert"
            },
            FeedbackType.WARNING: {
                FeedbackPriority.MEDIUM: "warning_tone",
                FeedbackPriority.HIGH: "urgent_warning",
                FeedbackPriority.CRITICAL: "critical_warning"
            }
        }
        
        if feedback_type in audio_cues and priority in audio_cues[feedback_type]:
            return audio_cues[feedback_type][priority]
        
        return None
    
    def get_visual_cue(self, feedback_type: FeedbackType,
                      priority: FeedbackPriority) -> Optional[str]:
        """
        Get visual cue for feedback
        
        Args:
            feedback_type: Type of feedback
            priority: Feedback priority
            
        Returns:
            Visual cue identifier or None
        """
        visual_cues = {
            FeedbackType.POSITIVE: {
                FeedbackPriority.LOW: "green_highlight",
                FeedbackPriority.MEDIUM: "green_pulse",
                FeedbackPriority.HIGH: "green_flash"
            },
            FeedbackType.CORRECTIVE: {
                FeedbackPriority.LOW: "yellow_highlight",
                FeedbackPriority.MEDIUM: "yellow_pulse",
                FeedbackPriority.HIGH: "orange_flash",
                FeedbackPriority.CRITICAL: "red_flash"
            },
            FeedbackType.WARNING: {
                FeedbackPriority.MEDIUM: "orange_pulse",
                FeedbackPriority.HIGH: "red_pulse",
                FeedbackPriority.CRITICAL: "red_strobe"
            }
        }
        
        if feedback_type in visual_cues and priority in visual_cues[feedback_type]:
            return visual_cues[feedback_type][priority]
        
        return None
    
    def get_feedback_summary(self, num_reps: int = 10) -> Dict:
        """
        Get summary of recent feedback
        
        Args:
            num_reps: Number of recent reps to include
            
        Returns:
            Feedback summary
        """
        if not self.feedback_history:
            return {
                'total_feedback': 0,
                'feedback_by_type': {},
                'most_common_issue': None,
                'improvement_trend': None
            }
        
        # Get recent feedback
        recent_feedback = self.feedback_history[-min(num_reps, len(self.feedback_history)):]
        
        # Count by type
        feedback_by_type = {}
        for feedback in recent_feedback:
            ftype = feedback.type.value
            feedback_by_type[ftype] = feedback_by_type.get(ftype, 0) + 1
        
        # Find most common issue (for corrective feedback)
        corrective_messages = [
            f.message for f in recent_feedback 
            if f.type == FeedbackType.CORRECTIVE
        ]
        
        most_common_issue = None
        if corrective_messages:
            # Simple word frequency analysis
            words = ' '.join(corrective_messages).lower().split()
            common_words = ['knee', 'elbow', 'shoulder', 'hip', 'back', 'form']
            
            for word in common_words:
                if word in words:
                    most_common_issue = word
                    break
        
        # Calculate improvement trend
        improvement_trend = self.calculate_improvement_trend(recent_feedback)
        
        return {
            'total_feedback': len(recent_feedback),
            'feedback_by_type': feedback_by_type,
            'most_common_issue': most_common_issue,
            'improvement_trend': improvement_trend,
            'recent_feedback': [
                {
                    'message': f.message,
                    'type': f.type.value,
                    'priority': f.priority.value,
                    'rep': f.rep_number
                }
                for f in recent_feedback[-5:]  # Last 5 feedback items
            ]
        }
    
    def calculate_improvement_trend(self, recent_feedback: List[Feedback]) -> str:
        """
        Calculate improvement trend from feedback
        
        Args:
            recent_feedback: List of recent feedback
            
        Returns:
            Improvement trend (improving, stable, declining)
        """
        if len(recent_feedback) < 3:
            return "insufficient_data"
        
        # Categorize feedback by half
        first_half = recent_feedback[:len(recent_feedback)//2]
        second_half = recent_feedback[len(recent_feedback)//2:]
        
        # Count positive vs corrective feedback
        def count_feedback_types(feedback_list):
            positive = sum(1 for f in feedback_list if f.type == FeedbackType.POSITIVE)
            corrective = sum(1 for f in feedback_list if f.type == FeedbackType.CORRECTIVE)
            warning = sum(1 for f in feedback_list if f.type == FeedbackType.WARNING)
            return positive, corrective, warning
        
        first_positive, first_corrective, first_warning = count_feedback_types(first_half)
        second_positive, second_corrective, second_warning = count_feedback_types(second_half)
        
        # Calculate ratios
        first_total = len(first_half)
        second_total = len(second_half)
        
        if first_total == 0 or second_total == 0:
            return "insufficient_data"
        
        first_positive_ratio = first_positive / first_total
        second_positive_ratio = second_positive / second_total
        
        first_warning_ratio = first_warning / first_total
        second_warning_ratio = second_warning / second_total
        
        # Determine trend
        if second_positive_ratio > first_positive_ratio + 0.1:
            return "improving"
        elif second_warning_ratio > first_warning_ratio + 0.1:
            return "declining"
        else:
            return "stable"
    
    def generate_workout_summary(self) -> Dict:
        """
        Generate workout summary based on feedback
        
        Returns:
            Workout summary with recommendations
        """
        if not self.feedback_history:
            return {
                'overall_assessment': 'No data available',
                'strengths': [],
                'areas_for_improvement': [],
                'recommendations': [],
                'next_session_focus': 'Continue practicing'
            }
        
        # Analyze feedback
        feedback_summary = self.get_feedback_summary()
        
        # Extract corrective feedback
        corrective_feedback = [
            f for f in self.feedback_history 
            if f.type == FeedbackType.CORRECTIVE
        ]
        
        # Extract positive feedback
        positive_feedback = [
            f for f in self.feedback_history 
            if f.type == FeedbackType.POSITIVE
        ]
        
        # Identify strengths
        strengths = []
        if positive_feedback:
            # Look for patterns in positive feedback
            positive_messages = ' '.join([f.message for f in positive_feedback]).lower()
            
            strength_keywords = {
                'control': 'Movement control',
                'form': 'Technique execution',
                'range': 'Range of motion',
                'consist': 'Consistency',
                'tempo': 'Tempo control',
                'breath': 'Breathing pattern'
            }
            
            for keyword, strength in strength_keywords.items():
                if keyword in positive_messages:
                    strengths.append(strength)
        
        if not strengths:
            strengths = ['Good effort and persistence']
        
        # Identify areas for improvement
        areas_for_improvement = []
        if corrective_feedback:
            # Extract common issues from corrective feedback
            issue_patterns = {
                'knee': 'Knee alignment and stability',
                'elbow': 'Elbow positioning',
                'shoulder': 'Shoulder stability',
                'hip': 'Hip alignment and mobility',
                'back': 'Back positioning and core engagement',
                'form': 'Overall technique',
                'range': 'Range of motion',
                'speed': 'Movement tempo'
            }
            
            corrective_messages = ' '.join([f.message for f in corrective_feedback]).lower()
            
            for keyword, area in issue_patterns.items():
                if keyword in corrective_messages and area not in areas_for_improvement:
                    areas_for_improvement.append(area)
        
        if not areas_for_improvement:
            areas_for_improvement = ['Continue refining technique']
        
        # Generate recommendations
        recommendations = []
        
        if 'Knee alignment and stability' in areas_for_improvement:
            recommendations.append("Include knee stability exercises in warm-up")
            recommendations.append("Focus on mind-muscle connection with glutes")
        
        if 'Shoulder stability' in areas_for_improvement:
            recommendations.append("Add shoulder prehab exercises to routine")
            recommendations.append("Practice scapular retraction drills")
        
        if 'Overall technique' in areas_for_improvement:
            recommendations.append("Record your form for self-analysis")
            recommendations.append("Practice with lighter weights to focus on form")
        
        if not recommendations:
            recommendations.append("Continue current training with focus on consistency")
        
        # Determine next session focus
        if areas_for_improvement:
            next_focus = f"Focus on {areas_for_improvement[0].lower()}"
        else:
            next_focus = "Maintain current form with gradual progression"
        
        # Overall assessment
        positive_ratio = len(positive_feedback) / len(self.feedback_history) if self.feedback_history else 0
        
        if positive_ratio >= 0.7:
            overall_assessment = "Excellent form throughout workout"
        elif positive_ratio >= 0.5:
            overall_assessment = "Good form with room for improvement"
        else:
            overall_assessment = "Focus on form improvement in next session"
        
        return {
            'overall_assessment': overall_assessment,
            'strengths': strengths[:3],  # Top 3 strengths
            'areas_for_improvement': areas_for_improvement[:3],  # Top 3 areas
            'recommendations': recommendations[:3],  # Top 3 recommendations
            'next_session_focus': next_focus,
            'feedback_statistics': feedback_summary
        }