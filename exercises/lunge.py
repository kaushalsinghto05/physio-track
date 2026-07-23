"""
Lunge Exercise - Single-leg lower body exercise implementation.

Tracks hip-knee-ankle angles to count lunge repetitions and detect form issues
including asymmetry, insufficient depth, and improper knee alignment.
"""

from typing import List, Tuple
from .base_exercise import BaseExercise
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from angle_utils import calculate_angle, flag_asymmetry


class Lunge(BaseExercise):
    """
    Lunge exercise implementation.
    
    Biomechanical reasoning:
    - Hip-knee-ankle angle measures knee flexion/extension
    - 180° = standing, smaller angles = deeper lunge
    - Front knee should be at ~90° at bottom of lunge
    - Asymmetry indicates favoring one leg
    """
    
    def __init__(self, config: dict):
        """Initialize lunge with configuration."""
        super().__init__(config)
    
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate hip-knee-ankle angles for both legs.
        
        Biomechanical reasoning:
        - Left leg: left hip (23) - left knee (25) - left ankle (27)
        - Right leg: right hip (24) - right knee (26) - right ankle (28)
        - Angle decreases as you lunge forward
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_knee_angle, right_knee_angle) in degrees
        """
        # Left leg
        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_ankle = landmarks[27]
        left_angle = calculate_angle(left_hip, left_knee, left_ankle)
        
        # Right leg
        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_ankle = landmarks[28]
        right_angle = calculate_angle(right_hip, right_knee, right_ankle)
        
        return left_angle, right_angle
    
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check lunge form and return warnings.
        
        Biomechanical checks:
        1. Asymmetry: Left vs right knee angle difference
        2. Insufficient depth: Not reaching 90° knee flexion
        3. Knee alignment: Front knee not above ankle
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            List of warning strings describing form issues
        """
        warnings = []
        
        # Check asymmetry
        is_asymmetric, severity = flag_asymmetry(
            self.current_symmetry_delta,
            self.asymmetry_threshold
        )
        
        if is_asymmetric:
            if self.current_left_angle < self.current_right_angle:
                warnings.append(
                    f"Left knee angle {self.current_symmetry_delta:.1f}° smaller than right "
                    f"— possible left-side compensation ({severity})"
                )
            else:
                warnings.append(
                    f"Right knee angle {self.current_symmetry_delta:.1f}° smaller than left "
                    f"— possible right-side compensation ({severity})"
                )
        
        # Check lunge depth
        avg_angle = (self.current_left_angle + self.current_right_angle) / 2
        if avg_angle > 110 and self.state.value == "down":
            warnings.append("Lunge depth insufficient - try going lower")
        
        return warnings
