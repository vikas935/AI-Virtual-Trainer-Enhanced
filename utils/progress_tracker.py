import json
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

class ProgressMetric(Enum):
    WEIGHT = "weight"
    BODY_FAT = "body_fat"
    MUSCLE_MASS = "muscle_mass"
    STRENGTH = "strength"
    ENDURANCE = "endurance"
    FLEXIBILITY = "flexibility"
    WORKOUT_VOLUME = "workout_volume"
    CALORIES_BURNED = "calories_burned"
    CONSISTENCY = "consistency"

class GoalStatus(Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    ACHIEVED = "achieved"
    BEHIND_SCHEDULE = "behind_schedule"
    FAILED = "failed"

@dataclass
class Measurement:
    """Single measurement data point"""
    timestamp: str
    metric: ProgressMetric
    value: float
    unit: str
    notes: Optional[str] = None
    confidence: float = 1.0

@dataclass
class Goal:
    """Fitness goal"""
    id: str
    name: str
    metric: ProgressMetric
    target_value: float
    current_value: float
    start_date: str
    target_date: str
    status: GoalStatus
    progress_percentage: float
    milestones: List[Dict]

@dataclass
class ProgressSnapshot:
    """Progress snapshot at a point in time"""
    timestamp: str
    measurements: Dict[ProgressMetric, float]
    workout_data: Dict
    body_measurements: Dict
    mood: Optional[str] = None
    energy_level: Optional[int] = None
    sleep_hours: Optional[float] = None

class ProgressTracker:
    def __init__(self, storage_path: Optional[str] = None):
        """
        Initialize progress tracker
        
        Args:
            storage_path: Path to storage file (JSON)
        """
        self.storage_path = storage_path
        self.measurements: List[Measurement] = []
        self.goals: List[Goal] = []
        self.snapshots: List[ProgressSnapshot] = []
        
        # Load existing data if storage path provided
        if storage_path:
            self.load_data()
        
        # Default metrics configuration
        self.metric_config = {
            ProgressMetric.WEIGHT: {
                'unit': 'kg',
                'direction': 'decrease',  # or 'increase'
                'precision': 1,
                'min_value': 30,
                'max_value': 200
            },
            ProgressMetric.BODY_FAT: {
                'unit': '%',
                'direction': 'decrease',
                'precision': 1,
                'min_value': 5,
                'max_value': 50
            },
            ProgressMetric.MUSCLE_MASS: {
                'unit': 'kg',
                'direction': 'increase',
                'precision': 1,
                'min_value': 10,
                'max_value': 100
            },
            ProgressMetric.STRENGTH: {
                'unit': 'points',
                'direction': 'increase',
                'precision': 0,
                'min_value': 0,
                'max_value': 1000
            },
            ProgressMetric.ENDURANCE: {
                'unit': 'minutes',
                'direction': 'increase',
                'precision': 1,
                'min_value': 0,
                'max_value': 180
            },
            ProgressMetric.FLEXIBILITY: {
                'unit': 'cm',
                'direction': 'increase',
                'precision': 1,
                'min_value': 0,
                'max_value': 100
            },
            ProgressMetric.WORKOUT_VOLUME: {
                'unit': 'sets',
                'direction': 'increase',
                'precision': 0,
                'min_value': 0,
                'max_value': 1000
            },
            ProgressMetric.CALORIES_BURNED: {
                'unit': 'kcal',
                'direction': 'increase',
                'precision': 0,
                'min_value': 0,
                'max_value': 5000
            },
            ProgressMetric.CONSISTENCY: {
                'unit': '%',
                'direction': 'increase',
                'precision': 1,
                'min_value': 0,
                'max_value': 100
            }
        }
    
    def load_data(self):
        """Load data from storage file"""
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
                
                # Load measurements
                if 'measurements' in data:
                    for m_data in data['measurements']:
                        measurement = Measurement(
                            timestamp=m_data['timestamp'],
                            metric=ProgressMetric(m_data['metric']),
                            value=m_data['value'],
                            unit=m_data['unit'],
                            notes=m_data.get('notes'),
                            confidence=m_data.get('confidence', 1.0)
                        )
                        self.measurements.append(measurement)
                
                # Load goals
                if 'goals' in data:
                    for g_data in data['goals']:
                        goal = Goal(
                            id=g_data['id'],
                            name=g_data['name'],
                            metric=ProgressMetric(g_data['metric']),
                            target_value=g_data['target_value'],
                            current_value=g_data['current_value'],
                            start_date=g_data['start_date'],
                            target_date=g_data['target_date'],
                            status=GoalStatus(g_data['status']),
                            progress_percentage=g_data['progress_percentage'],
                            milestones=g_data.get('milestones', [])
                        )
                        self.goals.append(goal)
                
                # Load snapshots
                if 'snapshots' in data:
                    for s_data in data['snapshots']:
                        snapshot = ProgressSnapshot(
                            timestamp=s_data['timestamp'],
                            measurements={
                                ProgressMetric(k): v 
                                for k, v in s_data['measurements'].items()
                            },
                            workout_data=s_data['workout_data'],
                            body_measurements=s_data['body_measurements'],
                            mood=s_data.get('mood'),
                            energy_level=s_data.get('energy_level'),
                            sleep_hours=s_data.get('sleep_hours')
                        )
                        self.snapshots.append(snapshot)
                        
        except FileNotFoundError:
            # File doesn't exist yet, that's OK
            pass
        except json.JSONDecodeError:
            print(f"Warning: Could not decode JSON from {self.storage_path}")
    
    def save_data(self):
        """Save data to storage file"""
        if not self.storage_path:
            return
        
        data = {
            'measurements': [
                {
                    'timestamp': m.timestamp,
                    'metric': m.metric.value,
                    'value': m.value,
                    'unit': m.unit,
                    'notes': m.notes,
                    'confidence': m.confidence
                }
                for m in self.measurements
            ],
            'goals': [
                {
                    'id': g.id,
                    'name': g.name,
                    'metric': g.metric.value,
                    'target_value': g.target_value,
                    'current_value': g.current_value,
                    'start_date': g.start_date,
                    'target_date': g.target_date,
                    'status': g.status.value,
                    'progress_percentage': g.progress_percentage,
                    'milestones': g.milestones
                }
                for g in self.goals
            ],
            'snapshots': [
                {
                    'timestamp': s.timestamp,
                    'measurements': {
                        k.value: v for k, v in s.measurements.items()
                    },
                    'workout_data': s.workout_data,
                    'body_measurements': s.body_measurements,
                    'mood': s.mood,
                    'energy_level': s.energy_level,
                    'sleep_hours': s.sleep_hours
                }
                for s in self.snapshots
            ]
        }
        
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def add_measurement(self, metric: ProgressMetric, value: float,
                       notes: Optional[str] = None,
                       timestamp: Optional[str] = None):
        """
        Add a new measurement
        
        Args:
            metric: Type of measurement
            value: Measurement value
            notes: Optional notes
            timestamp: Optional timestamp (default: current time)
        """
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        
        # Validate metric
        if metric not in self.metric_config:
            raise ValueError(f"Unknown metric: {metric}")
        
        config = self.metric_config[metric]
        
        # Validate value range
        if value < config['min_value'] or value > config['max_value']:
            raise ValueError(
                f"Value {value} out of range for {metric}. "
                f"Must be between {config['min_value']} and {config['max_value']}"
            )
        
        # Round to appropriate precision
        value = round(value, config['precision'])
        
        # Create measurement
        measurement = Measurement(
            timestamp=timestamp,
            metric=metric,
            value=value,
            unit=config['unit'],
            notes=notes,
            confidence=1.0
        )
        
        self.measurements.append(measurement)
        self.save_data()
    
    def create_goal(self, name: str, metric: ProgressMetric,
                   target_value: float, target_date: str,
                   start_value: Optional[float] = None,
                   milestones: Optional[List[Dict]] = None) -> Goal:
        """
        Create a new fitness goal
        
        Args:
            name: Goal name
            metric: Metric to track
            target_value: Target value
            target_date: Target completion date (YYYY-MM-DD)
            start_value: Starting value (optional, will use current if not provided)
            milestones: Optional list of milestones
            
        Returns:
            Created goal
        """
        # Get current value if not provided
        if start_value is None:
            start_value = self.get_current_value(metric)
        
        # Calculate initial progress
        config = self.metric_config[metric]
        direction = config['direction']
        
        if direction == 'increase':
            progress = ((start_value - 0) / (target_value - 0)) * 100
        else:  # decrease
            # For decrease goals, we need a reasonable starting max
            start_max = max(start_value, target_value * 2)
            progress = ((start_max - start_value) / (start_max - target_value)) * 100
        
        progress = max(0, min(100, progress))
        
        # Determine initial status
        status = GoalStatus.IN_PROGRESS if progress < 100 else GoalStatus.ACHIEVED
        
        # Create goal
        goal = Goal(
            id=f"goal_{len(self.goals) + 1}_{datetime.now().timestamp()}",
            name=name,
            metric=metric,
            target_value=target_value,
            current_value=start_value,
            start_date=datetime.now().strftime('%Y-%m-%d'),
            target_date=target_date,
            status=status,
            progress_percentage=round(progress, 1),
            milestones=milestones or []
        )
        
        self.goals.append(goal)
        self.save_data()
        
        return goal
    
    def update_goal_progress(self, goal_id: str, new_value: float):
        """
        Update goal progress with new measurement
        
        Args:
            goal_id: Goal ID
            new_value: New measurement value
        """
        goal = self.get_goal_by_id(goal_id)
        if not goal:
            raise ValueError(f"Goal not found: {goal_id}")
        
        # Update current value
        goal.current_value = new_value
        
        # Calculate progress
        config = self.metric_config[goal.metric]
        direction = config['direction']
        
        # For simplicity, assume linear progress from start to target
        # In reality, you might want to track the actual start value
        if direction == 'increase':
            progress = ((new_value - 0) / (goal.target_value - 0)) * 100
        else:  # decrease
            # For decrease, assume starting from current value at goal creation
            # This is simplified - you might want to store the actual start value
            start_value = goal.current_value  # This should be stored separately
            progress = ((start_value - new_value) / (start_value - goal.target_value)) * 100
        
        goal.progress_percentage = max(0, min(100, round(progress, 1)))
        
        # Update status
        if goal.progress_percentage >= 100:
            goal.status = GoalStatus.ACHIEVED
        else:
            # Check if behind schedule
            target_date = datetime.strptime(goal.target_date, '%Y-%m-%d')
            days_remaining = (target_date - datetime.now()).days
            
            if days_remaining < 0:
                goal.status = GoalStatus.BEHIND_SCHEDULE
            else:
                expected_progress = 100 * (1 - days_remaining / 
                                         ((target_date - datetime.strptime(goal.start_date, '%Y-%m-%d')).days))
                
                if goal.progress_percentage < expected_progress * 0.8:
                    goal.status = GoalStatus.BEHIND_SCHEDULE
                else:
                    goal.status = GoalStatus.IN_PROGRESS
        
        self.save_data()
    
    def get_goal_by_id(self, goal_id: str) -> Optional[Goal]:
        """Get goal by ID"""
        for goal in self.goals:
            if goal.id == goal_id:
                return goal
        return None
    
    def get_current_value(self, metric: ProgressMetric) -> float:
        """
        Get current value for a metric
        
        Args:
            metric: Metric to get
            
        Returns:
            Current value (latest measurement)
        """
        # Get all measurements for this metric, sorted by timestamp
        metric_measurements = [
            m for m in self.measurements 
            if m.metric == metric
        ]
        
        if not metric_measurements:
            # Return default based on metric config
            config = self.metric_config[metric]
            return (config['min_value'] + config['max_value']) / 2
        
        # Sort by timestamp (newest first)
        metric_measurements.sort(key=lambda x: x.timestamp, reverse=True)
        
        return metric_measurements[0].value
    
    def get_measurement_history(self, metric: ProgressMetric,
                               days_back: Optional[int] = None) -> List[Measurement]:
        """
        Get measurement history for a metric
        
        Args:
            metric: Metric to get history for
            days_back: Optional number of days to look back
            
        Returns:
            List of measurements
        """
        metric_measurements = [
            m for m in self.measurements 
            if m.metric == metric
        ]
        
        if days_back:
            cutoff_date = datetime.now() - timedelta(days=days_back)
            metric_measurements = [
                m for m in metric_measurements
                if datetime.fromisoformat(m.timestamp.replace('Z', '+00:00')) >= cutoff_date
            ]
        
        # Sort by timestamp (oldest first)
        metric_measurements.sort(key=lambda x: x.timestamp)
        
        return metric_measurements
    
    def calculate_progress_rate(self, metric: ProgressMetric,
                               days_back: int = 30) -> Dict:
        """
        Calculate progress rate for a metric
        
        Args:
            metric: Metric to analyze
            days_back: Number of days to analyze
            
        Returns:
            Progress rate analysis
        """
        measurements = self.get_measurement_history(metric, days_back)
        
        if len(measurements) < 2:
            return {
                'rate_per_day': 0,
                'rate_per_week': 0,
                'trend': 'insufficient_data',
                'confidence': 0,
                'projection_30days': None
            }
        
        # Convert to arrays for analysis
        timestamps = [datetime.fromisoformat(m.timestamp.replace('Z', '+00:00')) 
                     for m in measurements]
        values = [m.value for m in measurements]
        
        # Calculate time differences in days
        days_since_start = [(ts - timestamps[0]).days for ts in timestamps]
        
        # Linear regression
        if max(days_since_start) > 0:
            slope, intercept = np.polyfit(days_since_start, values, 1)
            
            # Calculate rates
            rate_per_day = slope
            rate_per_week = slope * 7
            
            # Determine trend
            config = self.metric_config[metric]
            direction = config['direction']
            
            if direction == 'increase':
                if slope > 0.01:
                    trend = 'improving'
                elif slope < -0.01:
                    trend = 'declining'
                else:
                    trend = 'stable'
            else:  # decrease
                if slope < -0.01:
                    trend = 'improving'
                elif slope > 0.01:
                    trend = 'declining'
                else:
                    trend = 'stable'
            
            # Calculate R-squared for confidence
            residuals = values - (slope * np.array(days_since_start) + intercept)
            ss_res = np.sum(residuals**2)
            ss_tot = np.sum((values - np.mean(values))**2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
            
            # Projection
            projection_30days = intercept + slope * (days_since_start[-1] + 30)
            
            return {
                'rate_per_day': round(rate_per_day, 3),
                'rate_per_week': round(rate_per_week, 2),
                'trend': trend,
                'confidence': round(r_squared, 2),
                'projection_30days': round(projection_30days, 2),
                'data_points': len(measurements),
                'time_span_days': days_since_start[-1]
            }
        
        return {
            'rate_per_day': 0,
            'rate_per_week': 0,
            'trend': 'insufficient_data',
            'confidence': 0,
            'projection_30days': None,
            'data_points': len(measurements),
            'time_span_days': 0
        }
    
    def create_snapshot(self, workout_data: Dict,
                       body_measurements: Dict,
                       mood: Optional[str] = None,
                       energy_level: Optional[int] = None,
                       sleep_hours: Optional[float] = None):
        """
        Create a progress snapshot
        
        Args:
            workout_data: Workout data for the day
            body_measurements: Body measurements
            mood: Mood assessment
            energy_level: Energy level (1-10)
            sleep_hours: Hours of sleep
        """
        # Get current values for all metrics
        measurements = {}
        for metric in ProgressMetric:
            try:
                measurements[metric] = self.get_current_value(metric)
            except:
                measurements[metric] = 0
        
        snapshot = ProgressSnapshot(
            timestamp=datetime.now().isoformat(),
            measurements=measurements,
            workout_data=workout_data,
            body_measurements=body_measurements,
            mood=mood,
            energy_level=energy_level,
            sleep_hours=sleep_hours
        )
        
        self.snapshots.append(snapshot)
        
        # Keep only last 365 snapshots
        if len(self.snapshots) > 365:
            self.snapshots = self.snapshots[-365:]
        
        self.save_data()
    
    def get_progress_summary(self, days_back: int = 30) -> Dict:
        """
        Get comprehensive progress summary
        
        Args:
            days_back: Number of days to include in summary
            
        Returns:
            Progress summary
        """
        summary = {
            'period_days': days_back,
            'start_date': (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d'),
            'end_date': datetime.now().strftime('%Y-%m-%d'),
            'metrics': {},
            'goals': [],
            'insights': [],
            'recommendations': []
        }
        
        # Analyze each metric
        for metric in ProgressMetric:
            measurements = self.get_measurement_history(metric, days_back)
            
            if len(measurements) >= 2:
                first_value = measurements[0].value
                last_value = measurements[-1].value
                change = last_value - first_value
                change_percentage = (change / first_value * 100) if first_value != 0 else 0
                
                # Get progress rate
                rate_analysis = self.calculate_progress_rate(metric, days_back)
                
                summary['metrics'][metric.value] = {
                    'first_value': round(first_value, 2),
                    'last_value': round(last_value, 2),
                    'change': round(change, 2),
                    'change_percentage': round(change_percentage, 1),
                    'trend': rate_analysis['trend'],
                    'rate_per_week': rate_analysis['rate_per_week'],
                    'data_points': len(measurements)
                }
        
        # Analyze goals
        for goal in self.goals:
            goal_summary = {
                'name': goal.name,
                'metric': goal.metric.value,
                'current_value': goal.current_value,
                'target_value': goal.target_value,
                'progress_percentage': goal.progress_percentage,
                'status': goal.status.value,
                'days_remaining': (datetime.strptime(goal.target_date, '%Y-%m-%d') - datetime.now()).days
            }
            summary['goals'].append(goal_summary)
        
        # Generate insights
        summary['insights'] = self.generate_insights(summary)
        
        # Generate recommendations
        summary['recommendations'] = self.generate_recommendations(summary)
        
        return summary
    
    def generate_insights(self, summary: Dict) -> List[str]:
        """
        Generate insights from progress summary
        
        Args:
            summary: Progress summary
            
        Returns:
            List of insights
        """
        insights = []
        
        # Check weight trend
        if 'weight' in summary['metrics']:
            weight_data = summary['metrics']['weight']
            if weight_data['change'] < -1:  # Lost weight
                insights.append(f"Great job! You've lost {abs(weight_data['change']):.1f}kg.")
            elif weight_data['change'] > 1:  # Gained weight
                insights.append(f"Note: You've gained {weight_data['change']:.1f}kg.")
        
        # Check strength progress
        if 'strength' in summary['metrics']:
            strength_data = summary['metrics']['strength']
            if strength_data['change'] > 0:
                insights.append(f"Strength is improving (+{strength_data['change']:.0f} points).")
        
        # Check consistency
        if 'consistency' in summary['metrics']:
            consistency_data = summary['metrics']['consistency']
            if consistency_data['last_value'] > 80:
                insights.append("Excellent workout consistency!")
            elif consistency_data['last_value'] < 50:
                insights.append("Consider improving workout consistency.")
        
        # Check goal progress
        for goal in summary['goals']:
            if goal['progress_percentage'] > 80:
                insights.append(f"Close to achieving goal: {goal['name']}")
            elif goal['progress_percentage'] < 20 and goal['days_remaining'] < 7:
                insights.append(f"Goal '{goal['name']}' needs attention.")
        
        return insights[:5]  # Limit to 5 insights
    
    def generate_recommendations(self, summary: Dict) -> List[str]:
        """
        Generate recommendations from progress summary
        
        Args:
            summary: Progress summary
            
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Check for plateaus
        for metric, data in summary['metrics'].items():
            if data['trend'] == 'stable' and abs(data['change']) > 0.1:
                if metric in ['weight', 'body_fat', 'muscle_mass']:
                    recommendations.append(
                        f"Consider adjusting your routine for {metric.replace('_', ' ')} progress."
                    )
        
        # Check goal alignment
        for goal in summary['goals']:
            if goal['status'] == 'behind_schedule':
                recommendations.append(
                    f"Adjust strategy for goal: {goal['name']}"
                )
        
        # Check data quantity
        for metric, data in summary['metrics'].items():
            if data['data_points'] < 3:
                recommendations.append(
                    f"Track {metric.replace('_', ' ')} more frequently for better insights."
                )
        
        # General recommendations
        if not recommendations:
            recommendations.append("Continue with current routine. Progress is on track.")
            recommendations.append("Consider adding variety to prevent adaptation.")
        
        return recommendations[:3]  # Limit to 3 recommendations
    
    def plot_progress(self, metric: ProgressMetric, 
                     days_back: Optional[int] = None,
                     use_plotly: bool = True) -> go.Figure:
        """
        Plot progress for a metric
        
        Args:
            metric: Metric to plot
            days_back: Optional number of days to include
            use_plotly: Whether to use Plotly (True) or matplotlib (False)
            
        Returns:
            Plot figure
        """
        measurements = self.get_measurement_history(metric, days_back)
        
        if not measurements:
            # Create empty plot
            if use_plotly:
                fig = go.Figure()
                fig.update_layout(
                    title=f"No data for {metric.value}",
                    xaxis_title="Date",
                    yaxis_title="Value"
                )
                return fig
            else:
                fig, ax = plt.subplots(figsize=(10, 6))
                ax.text(0.5, 0.5, f"No data for {metric.value}", 
                       ha='center', va='center', transform=ax.transAxes)
                return fig
        
        # Prepare data
        dates = [datetime.fromisoformat(m.timestamp.replace('Z', '+00:00')) 
                for m in measurements]
        values = [m.value for m in measurements]
        
        config = self.metric_config[metric]
        
        if use_plotly:
            # Create Plotly figure
            fig = go.Figure()
            
            # Add scatter plot
            fig.add_trace(go.Scatter(
                x=dates,
                y=values,
                mode='lines+markers',
                name=metric.value.replace('_', ' ').title(),
                line=dict(color='blue', width=2),
                marker=dict(size=8)
            ))
            
            # Add trend line if enough data
            if len(values) >= 3:
                # Calculate linear regression
                days_since_start = [(d - dates[0]).days for d in dates]
                slope, intercept = np.polyfit(days_since_start, values, 1)
                trend_line = [intercept + slope * d for d in days_since_start]
                
                fig.add_trace(go.Scatter(
                    x=dates,
                    y=trend_line,
                    mode='lines',
                    name='Trend',
                    line=dict(color='red', width=2, dash='dash')
                ))
            
            # Update layout
            fig.update_layout(
                title=f"{metric.value.replace('_', ' ').title()} Progress",
                xaxis_title="Date",
                yaxis_title=f"Value ({config['unit']})",
                hovermode='x unified',
                showlegend=True
            )
            
            return fig
        
        else:
            # Create matplotlib figure
            fig, ax = plt.subplots(figsize=(12, 6))
            
            # Plot data
            ax.plot(dates, values, 'b-o', linewidth=2, markersize=6, 
                   label=metric.value.replace('_', ' ').title())
            
            # Add trend line if enough data
            if len(values) >= 3:
                days_since_start = [(d - dates[0]).days for d in dates]
                slope, intercept = np.polyfit(days_since_start, values, 1)
                trend_line = [intercept + slope * d for d in days_since_start]
                
                ax.plot(dates, trend_line, 'r--', linewidth=2, label='Trend')
            
            # Format plot
            ax.set_title(f"{metric.value.replace('_', ' ').title()} Progress")
            ax.set_xlabel("Date")
            ax.set_ylabel(f"Value ({config['unit']})")
            ax.grid(True, alpha=0.3)
            ax.legend()
            fig.autofmt_xdate()
            
            return fig
    
    def plot_multiple_metrics(self, metrics: List[ProgressMetric],
                            days_back: Optional[int] = None) -> go.Figure:
        """
        Plot multiple metrics together
        
        Args:
            metrics: List of metrics to plot
            days_back: Optional number of days to include
            
        Returns:
            Plotly figure with subplots
        """
        if len(metrics) == 0:
            metrics = list(ProgressMetric)[:4]  # Default to first 4 metrics
        
        # Create subplots
        fig = make_subplots(
            rows=len(metrics), cols=1,
            subplot_titles=[m.value.replace('_', ' ').title() for m in metrics],
            vertical_spacing=0.1
        )
        
        colors = ['blue', 'green', 'red', 'purple', 'orange', 'brown']
        
        for i, metric in enumerate(metrics):
            row = i + 1
            measurements = self.get_measurement_history(metric, days_back)
            
            if measurements:
                dates = [datetime.fromisoformat(m.timestamp.replace('Z', '+00:00')) 
                        for m in measurements]
                values = [m.value for m in measurements]
                
                color = colors[i % len(colors)]
                
                fig.add_trace(
                    go.Scatter(
                        x=dates,
                        y=values,
                        mode='lines+markers',
                        name=metric.value.replace('_', ' ').title(),
                        line=dict(color=color, width=2),
                        marker=dict(size=6)
                    ),
                    row=row, col=1
                )
                
                # Add trend line if enough data
                if len(values) >= 3:
                    days_since_start = [(d - dates[0]).days for d in dates]
                    slope, intercept = np.polyfit(days_since_start, values, 1)
                    trend_line = [intercept + slope * d for d in days_since_start]
                    
                    fig.add_trace(
                        go.Scatter(
                            x=dates,
                            y=trend_line,
                            mode='lines',
                            name='Trend',
                            line=dict(color='red', width=1, dash='dash'),
                            showlegend=(i == 0)  # Only show in legend for first plot
                        ),
                        row=row, col=1
                    )
            
            # Update y-axis title
            config = self.metric_config[metric]
            fig.update_yaxes(title_text=f"Value ({config['unit']})", row=row, col=1)
        
        # Update layout
        fig.update_layout(
            title_text="Progress Dashboard",
            height=300 * len(metrics),
            showlegend=True,
            hovermode='x unified'
        )
        
        return fig
    
    def export_data(self, format: str = 'json') -> str:
        """
        Export all progress data
        
        Args:
            format: Export format ('json' or 'csv')
            
        Returns:
            Exported data as string
        """
        if format == 'json':
            return json.dumps({
                'measurements': [
                    {
                        'timestamp': m.timestamp,
                        'metric': m.metric.value,
                        'value': m.value,
                        'unit': m.unit,
                        'notes': m.notes
                    }
                    for m in self.measurements
                ],
                'goals': [
                    {
                        'name': g.name,
                        'metric': g.metric.value,
                        'target_value': g.target_value,
                        'current_value': g.current_value,
                        'start_date': g.start_date,
                        'target_date': g.target_date,
                        'progress_percentage': g.progress_percentage,
                        'status': g.status.value
                    }
                    for g in self.goals
                ]
            }, indent=2)
        
        elif format == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write measurements
            writer.writerow(['Measurement Data'])
            writer.writerow(['Timestamp', 'Metric', 'Value', 'Unit', 'Notes'])
            for m in self.measurements:
                writer.writerow([
                    m.timestamp,
                    m.metric.value,
                    m.value,
                    m.unit,
                    m.notes or ''
                ])
            
            writer.writerow([])
            writer.writerow(['Goal Data'])
            writer.writerow(['Name', 'Metric', 'Target', 'Current', 'Progress%', 'Status'])
            for g in self.goals:
                writer.writerow([
                    g.name,
                    g.metric.value,
                    g.target_value,
                    g.current_value,
                    g.progress_percentage,
                    g.status.value
                ])
            
            return output.getvalue()
        
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def calculate_consistency_score(self, days_back: int = 30) -> float:
        """
        Calculate workout consistency score
        
        Args:
            days_back: Number of days to analyze
            
        Returns:
            Consistency score (0-100)
        """
        # Get workout data from snapshots
        recent_snapshots = [
            s for s in self.snapshots
            if datetime.fromisoformat(s.timestamp.replace('Z', '+00:00')) >= 
               datetime.now() - timedelta(days=days_back)
        ]
        
        if not recent_snapshots:
            return 0.0
        
        # Count days with workouts
        workout_dates = set()
        for snapshot in recent_snapshots:
            if snapshot.workout_data and len(snapshot.workout_data) > 0:
                date = snapshot.timestamp.split('T')[0]
                workout_dates.add(date)
        
        # Calculate consistency
        total_days = min(days_back, (datetime.now() - 
                                    datetime.fromisoformat(recent_snapshots[0].timestamp.replace('Z', '+00:00'))).days + 1)
        
        if total_days == 0:
            return 0.0
        
        consistency = (len(workout_dates) / total_days) * 100
        
        # Add measurement for consistency metric
        self.add_measurement(
            metric=ProgressMetric.CONSISTENCY,
            value=round(consistency, 1),
            notes=f"Calculated over {total_days} days"
        )
        
        return round(consistency, 1)
    
    def predict_achievement_date(self, goal_id: str) -> Optional[str]:
        """
        Predict when a goal will be achieved based on current progress rate
        
        Args:
            goal_id: Goal ID
            
        Returns:
            Predicted achievement date or None if can't predict
        """
        goal = self.get_goal_by_id(goal_id)
        if not goal:
            return None
        
        # Get progress rate for this metric
        rate_analysis = self.calculate_progress_rate(goal.metric, 30)
        
        if rate_analysis['rate_per_week'] == 0:
            return None
        
        # Calculate remaining progress needed
        remaining = goal.target_value - goal.current_value
        
        # Determine if we're increasing or decreasing
        config = self.metric_config[goal.metric]
        if config['direction'] == 'decrease':
            remaining = goal.current_value - goal.target_value
        
        if remaining <= 0:
            return datetime.now().strftime('%Y-%m-%d')  # Already achieved
        
        # Calculate weeks needed
        weeks_needed = abs(remaining / rate_analysis['rate_per_week'])
        
        # Calculate predicted date
        predicted_date = datetime.now() + timedelta(weeks=weeks_needed)
        
        return predicted_date.strftime('%Y-%m-%d')