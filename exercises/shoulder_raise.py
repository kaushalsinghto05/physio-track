"""
Shoulder Raise Exercise - Upper body exercise implementation.

Tracks shoulder-elbow-wrist angles to count arm raises and detect asymmetry
and form issues including uneven arm height and improper form.
"""

from typing import List, Tuple
from .base_exercise import BaseExercise
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from angle_utils import calculate_angle, flag_asymmetry, calculate_vertical_displacement


class ShoulderRaise(BaseExercise):
    """
    Shoulder raise exercise implementation.
    
    Biomechanical reasoning:
    - Shoulder-elbow-wrist angle measures arm elevation
    - 180° = arm down at side, smaller angles = arm raised
    - Symmetry is critical - both arms should move together
    - Asymmetry can indicate shoulder impingement, weakness, or compensation
    """
    
    def __init__(self, config: dict):
        """Initialize shoulder raise with configuration."""
        super().__init__(config)
        self.elevation_threshold = config.get('elevation_threshold', 50)
    
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate shoulder-elbow-wrist angles for both arms.
        
        Biomechanical reasoning:
        - The shoulder-elbow-wrist angle measures arm position relative to body
        - Left side: left shoulder (11) - left elbow (13) - left wrist (15)
        - Right side: right shoulder (12) - right elbow (14) - right wrist (16)
        - Angle decreases as arm raises from side to horizontal/overhead
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_arm_angle, right_arm_angle) in degrees
        """
        # Left arm: shoulder(11) - elbow(13) - wrist(15)
        left_shoulder = landmarks[11]
        left_elbow = landmarks[13]
        left_wrist = landmarks[15]
        left_angle = calculate_angle(left_shoulder, left_elbow, left_wrist)
        
        # Right arm: shoulder(12) - elbow(14) - wrist(16)
        right_shoulder = landmarks[12]
        right_elbow = landmarks[14]
        right_wrist = landmarks[16]
        right_angle = calculate_angle(right_shoulder, right_elbow, right_wrist)
        
        return left_angle, right_angle
    
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check shoulder raise form and return warnings.
        
        Biomechanical checks:
        1. Asymmetry: Left vs right arm angle difference
        2. Uneven elevation: One arm raising higher than the other
        3. Arm position: Checking if arms are actually raising (not just elbow movement)
        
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
                    f"Left arm raised {self.current_symmetry_delta:.1f}° more than right "
                    f"— even out your arms ({severity})"
                )
            else:
                warnings.append(
                    f"Right arm raised {self.current_symmetry_delta:.1f}° more than left "
                    f"— even out your arms ({severity})"
                )
        
        # Check wrist elevation relative to shoulder
        left_shoulder = landmarks[11]
        left_wrist = landmarks[15]
        left_elevation = calculate_vertical_displacement(left_shoulder, left_wrist)
        
        right_shoulder = landmarks[12]
        right_wrist = landmarks[16]
        right_elevation = calculate_vertical_displacement(right_shoulder, right_wrist)
        
        # Check if one arm is significantly higher than the other
        elevation_diff = abs(left_elevation - right_elevation)
        if elevation_diff > 30:
            if left_elevation > right_elevation:
                warnings.append("Left arm rising higher than right - match your arm height")
            else:
                warnings.append("Right arm rising higher than left - match your arm height")
        
        # Check if arms are actually raising (when in DOWN state of exercise)
        if self.state.value == "down":
            avg_angle = (self.current_left_angle + self.current_right_angle) / 2
            if avg_angle > 150:
                warnings.append("Raise arms higher - aim for at least horizontal")
        
        return warnings
