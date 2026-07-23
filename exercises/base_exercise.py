"""
Base Exercise - Abstract class for exercise state machine.

This module defines the abstract interface that all exercise implementations
must follow, including the state machine for rep counting and form checking.
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Tuple, Dict, Optional
import time


class ExerciseState(Enum):
    """States for the exercise finite state machine."""
    UP = "up"           # Starting position (e.g., standing)
    DOWN = "down"       # Bottom of movement (e.g., squat depth)
    TRANSITION = "transition"  # Moving between states


class BaseExercise(ABC):
    """
    Abstract base class for all exercise implementations.
    
    Each exercise must define:
    - Joint triplets to track (left and right sides)
    - Angle thresholds for state transitions
    - Form checking logic
    - State machine for rep counting
    
    Biomechanical reasoning:
    - The state machine uses hysteresis to prevent double-counting from jitter
    - Must cross threshold by a few degrees before switching state
    - This ensures clean rep counting even with noisy pose data
    """
    
    def __init__(self, config: Dict):
        """
        Initialize exercise with configuration.
        
        Args:
            config: Configuration dictionary from exercise_templates.yaml
        """
        self.config = config
        self.display_name = config.get('display_name', 'Unknown')
        self.description = config.get('description', '')
        
        # Joint indices for left and right sides
        self.left_joints = config.get('left_joints', [])
        self.right_joints = config.get('right_joints', [])
        
        # Angle thresholds for state machine
        self.up_threshold = config.get('up_angle_threshold', 160)
        self.down_threshold = config.get('down_angle_threshold', 100)
        self.hysteresis = config.get('hysteresis', 5)
        
        # Asymmetry threshold
        self.asymmetry_threshold = config.get('asymmetry_threshold', 10)
        
        # State machine
        self.state = ExerciseState.UP
        self.rep_count = 0
        
        # Form tracking
        self.current_left_angle = 0.0
        self.current_right_angle = 0.0
        self.current_symmetry_delta = 0.0
        self.form_warnings: List[str] = []
        
        # Timing
        self.last_rep_time = 0.0
        self.rep_timestamps: List[float] = []
    
    @abstractmethod
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate the primary angles for this exercise.
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_angle, right_angle) in degrees
        """
        pass
    
    @abstractmethod
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check exercise form and return list of warnings.
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            List of warning strings describing form issues
        """
        pass
    
    def update_state(self, left_angle: float, right_angle: float) -> Optional[int]:
        """
        Update state machine based on current angles.
        
        Uses hysteresis to prevent jitter-induced state transitions.
        
        Biomechanical reasoning:
        - State transitions require crossing threshold + hysteresis
        - This prevents rapid state switching from pose estimation noise
        - Only counts a rep when completing full UP -> DOWN -> UP cycle
        
        Args:
            left_angle: Current left side angle in degrees
            right_angle: Current right side angle in degrees
            
        Returns:
            1 if a rep was completed, None otherwise
        """
        # Use average angle for state transitions
        avg_angle = (left_angle + right_angle) / 2
        
        rep_completed = None
        
        if self.state == ExerciseState.UP:
            # Check if moving down (angle decreasing)
            if avg_angle < (self.down_threshold - self.hysteresis):
                self.state = ExerciseState.DOWN
                
        elif self.state == ExerciseState.DOWN:
            # Check if moving up (angle increasing)
            if avg_angle > (self.up_threshold + self.hysteresis):
                self.state = ExerciseState.UP
                rep_completed = 1
                self.rep_count += 1
                self.last_rep_time = time.time()
                self.rep_timestamps.append(self.last_rep_time)
        
        return rep_completed
    
    def process_frame(self, landmarks: List[Tuple[float, float]]) -> Dict:
        """
        Process a frame of landmarks and update exercise state.
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Dictionary containing:
            - rep_count: Current rep count
            - left_angle: Current left side angle
            - right_angle: Current right side angle
            - symmetry_delta: Current symmetry difference
            - state: Current exercise state
            - form_warnings: List of form warnings
            - rep_completed: Whether a rep was just completed (1 or None)
        """
        # Calculate angles
        self.current_left_angle, self.current_right_angle = self.calculate_angles(landmarks)
        
        # Calculate symmetry
        from angle_utils import symmetry_delta
        self.current_symmetry_delta = symmetry_delta(
            self.current_left_angle, 
            self.current_right_angle
        )
        
        # Update state machine
        rep_completed = self.update_state(
            self.current_left_angle, 
            self.current_right_angle
        )
        
        # Check form
        self.form_warnings = self.check_form(landmarks)
        
        return {
            'rep_count': self.rep_count,
            'left_angle': self.current_left_angle,
            'right_angle': self.current_right_angle,
            'symmetry_delta': self.current_symmetry_delta,
            'state': self.state.value,
            'form_warnings': self.form_warnings,
            'rep_completed': rep_completed
        }
    
    def reset(self):
        """Reset exercise state for new session."""
        self.state = ExerciseState.UP
        self.rep_count = 0
        self.current_left_angle = 0.0
        self.current_right_angle = 0.0
        self.current_symmetry_delta = 0.0
        self.form_warnings = []
        self.last_rep_time = 0.0
        self.rep_timestamps = []
    
    def get_session_data(self) -> Dict:
        """
        Get session data for report generation.
        
        Returns:
            Dictionary with session statistics
        """
        return {
            'exercise_name': self.display_name,
            'total_reps': self.rep_count,
            'rep_timestamps': self.rep_timestamps,
            'final_symmetry_delta': self.current_symmetry_delta
        }
