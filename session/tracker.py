"""
Session Tracker - Tracks exercise session data including reps, warnings, and timing.

This module accumulates session data during exercise and serializes it for report generation.
"""

import time
import json
from typing import List, Dict, Optional
from datetime import datetime


class SessionTracker:
    """
    Tracks exercise session data for reporting.
    
    Accumulates:
    - Total reps per exercise
    - Timestamped list of form warnings
    - Average symmetry delta per rep
    - Session duration
    - Rep timing data
    """
    
    def __init__(self, exercise_name: str, target_reps: int):
        """
        Initialize session tracker.
        
        Args:
            exercise_name: Name of the exercise being performed
            target_reps: Target number of reps for this session
        """
        self.exercise_name = exercise_name
        self.target_reps = target_reps
        
        # Session timing
        self.start_time = time.time()
        self.end_time: Optional[float] = None
        self.duration: Optional[float] = None
        
        # Rep tracking
        self.total_reps = 0
        self.rep_timestamps: List[float] = []
        self.symmetry_deltas: List[float] = []  # Symmetry delta at each rep
        
        # Form warning tracking
        self.form_warnings: List[Dict] = []  # Each entry: {timestamp, warning, severity}
        
        # Per-rep data
        self.rep_data: List[Dict] = []  # Each entry: {rep_num, timestamp, symmetry_delta, warnings}
    
    def add_rep(self, rep_num: int, symmetry_delta: float, warnings: List[str]):
        """
        Record a completed rep with its associated data.
        
        Args:
            rep_num: Rep number (1-indexed)
            symmetry_delta: Symmetry delta at time of rep completion
            warnings: List of form warnings at time of rep completion
        """
        timestamp = time.time()
        
        self.total_reps = rep_num
        self.rep_timestamps.append(timestamp)
        self.symmetry_deltas.append(symmetry_delta)
        
        # Store detailed rep data
        self.rep_data.append({
            'rep_num': rep_num,
            'timestamp': timestamp,
            'symmetry_delta': symmetry_delta,
            'warnings': warnings.copy()
        })
    
    def add_warning(self, warning: str, severity: str = 'moderate'):
        """
        Record a form warning with timestamp.
        
        Args:
            warning: Warning message
            severity: Severity level (minor, moderate, severe)
        """
        timestamp = time.time()
        self.form_warnings.append({
            'timestamp': timestamp,
            'warning': warning,
            'severity': severity
        })
    
    def end_session(self):
        """Mark session as ended and calculate duration."""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time
    
    def get_average_symmetry_delta(self) -> float:
        """Calculate average symmetry delta across all reps."""
        if not self.symmetry_deltas:
            return 0.0
        return sum(self.symmetry_deltas) / len(self.symmetry_deltas)
    
    def get_max_symmetry_delta(self) -> float:
        """Get maximum symmetry delta across all reps."""
        if not self.symmetry_deltas:
            return 0.0
        return max(self.symmetry_deltas)
    
    def get_warning_count_by_severity(self) -> Dict[str, int]:
        """Count warnings by severity level."""
        counts = {'minor': 0, 'moderate': 0, 'severe': 0}
        for warning in self.form_warnings:
            severity = warning.get('severity', 'moderate')
            if severity in counts:
                counts[severity] += 1
        return counts
    
    def serialize(self) -> Dict:
        """
        Serialize session data to dictionary for JSON export.
        
        Returns:
            Dictionary containing all session data
        """
        return {
            'exercise_name': self.exercise_name,
            'target_reps': self.target_reps,
            'total_reps': self.total_reps,
            'completion_percentage': (self.total_reps / self.target_reps * 100) if self.target_reps > 0 else 0,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'duration': self.duration,
            'rep_timestamps': self.rep_timestamps,
            'symmetry_deltas': self.symmetry_deltas,
            'average_symmetry_delta': self.get_average_symmetry_delta(),
            'max_symmetry_delta': self.get_max_symmetry_delta(),
            'form_warnings': self.form_warnings,
            'warning_counts': self.get_warning_count_by_severity(),
            'rep_data': self.rep_data,
            'session_date': datetime.fromtimestamp(self.start_time).isoformat()
        }
    
    def to_json(self) -> str:
        """
        Convert session data to JSON string.
        
        Returns:
            JSON string of session data
        """
        return json.dumps(self.serialize(), indent=2)
    
    def get_summary_text(self) -> str:
        """
        Generate a plain-language summary of the session.
        
        Returns:
            Human-readable summary string
        """
        avg_delta = self.get_average_symmetry_delta()
        max_delta = self.get_max_symmetry_delta()
        warning_counts = self.get_warning_count_by_severity()
        
        summary = f"{self.exercise_name}: {self.total_reps}/{self.target_reps} reps completed. "
        
        if self.total_reps > 0:
            summary += f"Average symmetry delta: {avg_delta:.1f}°. "
            
            if max_delta > 10:
                summary += f"Maximum asymmetry: {max_delta:.1f}°. "
        
        total_warnings = sum(warning_counts.values())
        if total_warnings > 0:
            summary += f"Total form issues flagged: {total_warnings} "
            if warning_counts['severe'] > 0:
                summary += f"({warning_counts['severe']} severe). "
        
        # Add specific insights based on data
        if self.total_reps > 0 and avg_delta > 15:
            summary += "Significant asymmetry detected - consider consulting a physiotherapist. "
        
        if warning_counts['severe'] > 3:
            summary += "Multiple severe form issues detected - focus on technique. "
        
        return summary
