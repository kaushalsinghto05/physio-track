"""
Plank Exercise - Isometric core exercise implementation.

Tracks body alignment to hold plank position and detect form issues
including hip sagging, piking, and asymmetry.
"""

from typing import List, Tuple
from .base_exercise import BaseExercise
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from angle_utils import calculate_angle, flag_asymmetry


class Plank(BaseExercise):
    """
    Plank exercise implementation.
    
    Biomechanical reasoning:
    - Shoulder-hip-knee angle measures body alignment
    - 180° = straight line (good form), deviations indicate poor form
    - Hips sagging or piking are common form issues
    - Asymmetry indicates uneven weight distribution
    """
    
    def __init__(self, config: dict):
        """Initialize plank with configuration."""
        super().__init__(config)
        # Plank uses time-based tracking instead of rep counting
        # We'll use the state machine to track form quality over time
    
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate shoulder-hip-knee angles for both sides.
        
        Biomechanical reasoning:
        - Left side: left shoulder (11) - left hip (23) - left knee (25)
        - Right side: right shoulder (12) - right hip (24) - right knee (26)
        - Should be near 180° for proper plank form
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_body_angle, right_body_angle) in degrees
        """
        # Left side
        left_shoulder = landmarks[11]
        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_angle = calculate_angle(left_shoulder, left_hip, left_knee)
        
        # Right side
        right_shoulder = landmarks[12]
        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_angle = calculate_angle(right_shoulder, right_hip, right_knee)
        
        return left_angle, right_angle
    
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check plank form and return warnings.
        
        Biomechanical checks:
        1. Body alignment: Shoulder-hip-knee angle should be ~180°
        2. Hip position: Hips sagging or piking
        3. Asymmetry: Uneven weight distribution
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            List of warning strings describing form issues
        """
        warnings = []
        
        # Check body alignment
        avg_angle = (self.current_left_angle + self.current_right_angle) / 2
        
        if avg_angle < 165:
            warnings.append("Hips sagging - engage core and lift hips")
        elif avg_angle > 178:
            warnings.append("Hips too high - lower to maintain straight line")
        
        # Check asymmetry
        is_asymmetric, severity = flag_asymmetry(
            self.current_symmetry_delta,
            self.asymmetry_threshold
        )
        
        if is_asymmetric:
            warnings.append(
                f"Body asymmetry detected ({self.current_symmetry_delta:.1f}°) "
                f"— distribute weight evenly ({severity})"
            )
        
        return warnings
