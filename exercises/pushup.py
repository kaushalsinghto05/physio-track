"""
Push-up Exercise - Upper body exercise implementation.

Tracks shoulder-elbow-wrist angles to count push-up repetitions and detect form issues
including asymmetry, insufficient depth, and improper body alignment.
"""

from typing import List, Tuple
from .base_exercise import BaseExercise
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from angle_utils import calculate_angle, flag_asymmetry


class Pushup(BaseExercise):
    """
    Push-up exercise implementation.
    
    Biomechanical reasoning:
    - Shoulder-elbow-wrist angle measures arm flexion/extension
    - 180° = arms extended (up), smaller angles = lower position
    - Should reach ~90° at bottom of push-up
    - Asymmetry indicates uneven weight distribution
    """
    
    def __init__(self, config: dict):
        """Initialize push-up with configuration."""
        super().__init__(config)
    
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate shoulder-elbow-wrist angles for both arms.
        
        Biomechanical reasoning:
        - Left arm: left shoulder (11) - left elbow (13) - left wrist (15)
        - Right arm: right shoulder (12) - right elbow (14) - right wrist (16)
        - Angle decreases as you lower your body
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_arm_angle, right_arm_angle) in degrees
        """
        # Left arm
        left_shoulder = landmarks[11]
        left_elbow = landmarks[13]
        left_wrist = landmarks[15]
        left_angle = calculate_angle(left_shoulder, left_elbow, left_wrist)
        
        # Right arm
        right_shoulder = landmarks[12]
        right_elbow = landmarks[14]
        right_wrist = landmarks[16]
        right_angle = calculate_angle(right_shoulder, right_elbow, right_wrist)
        
        return left_angle, right_angle
    
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check push-up form and return warnings.
        
        Biomechanical checks:
        1. Asymmetry: Left vs right arm angle difference
        2. Insufficient depth: Not reaching 90° elbow flexion
        3. Body alignment: Hips sagging or piking
        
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
                    f"Left arm bending more than right "
                    f"— even out your push-up ({severity})"
                )
            else:
                warnings.append(
                    f"Right arm bending more than left "
                    f"— even out your push-up ({severity})"
                )
        
        # Check push-up depth
        avg_angle = (self.current_left_angle + self.current_right_angle) / 2
        if avg_angle > 110 and self.state.value == "down":
            warnings.append("Push-up depth insufficient - go lower")
        
        # Check body alignment (hip position relative to shoulders)
        left_shoulder = landmarks[11]
        left_hip = landmarks[23]
        right_shoulder = landmarks[12]
        right_hip = landmarks[24]
        
        # Check if hips are significantly lower or higher than shoulders
        shoulder_y = (left_shoulder[1] + right_shoulder[1]) / 2
        hip_y = (left_hip[1] + right_hip[1]) / 2
        
        hip_drop = hip_y - shoulder_y
        if hip_drop > 50:  # Hips sagging
            warnings.append("Hips sagging - engage core and keep body straight")
        elif hip_drop < -30:  # Hips too high (piking)
            warnings.append("Hips too high - lower hips to maintain straight line")
        
        return warnings
