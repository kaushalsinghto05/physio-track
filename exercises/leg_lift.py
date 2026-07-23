"""
Leg Lift Exercise - Core and hip flexor exercise implementation.

Tracks hip flexion angles to count leg lifts and detect asymmetry,
insufficient lift height, and knee bending compensation.
"""

from typing import List, Tuple
from .base_exercise import BaseExercise
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from angle_utils import calculate_angle, flag_asymmetry, calculate_vertical_displacement


class LegLift(BaseExercise):
    """
    Leg lift exercise implementation.
    
    Biomechanical reasoning:
    - Shoulder-hip-knee angle measures hip flexion (leg lift height)
    - 180° = leg down, smaller angles = leg lifted
    - Knee should remain nearly straight (180°) during proper leg lifts
    - Asymmetry indicates core weakness or hip flexor imbalance
    - Bending the knee is a common compensation for weak hip flexors
    """
    
    def __init__(self, config: dict):
        """Initialize leg lift with configuration."""
        super().__init__(config)
        self.min_lift_height = config.get('min_lift_height', 80)
        self.max_knee_flexion = config.get('max_knee_flexion', 160)
    
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate shoulder-hip-knee angles for both legs.
        
        Biomechanical reasoning:
        - The shoulder-hip-knee angle measures hip flexion (leg lift)
        - Left side: left shoulder (11) - left hip (23) - left knee (25)
        - Right side: right shoulder (12) - right hip (24) - right knee (26)
        - Angle decreases as leg lifts from ground to elevated position
        - This is a proxy for hip flexion angle when lying on back
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_hip_angle, right_hip_angle) in degrees
        """
        # Left leg: shoulder(11) - hip(23) - knee(25)
        left_shoulder = landmarks[11]
        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_angle = calculate_angle(left_shoulder, left_hip, left_knee)
        
        # Right leg: shoulder(12) - hip(24) - knee(26)
        right_shoulder = landmarks[12]
        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_angle = calculate_angle(right_shoulder, right_hip, right_knee)
        
        return left_angle, right_angle
    
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check leg lift form and return warnings.
        
        Biomechanical checks:
        1. Asymmetry: Left vs right hip flexion angle difference
        2. Insufficient lift height: Leg not raised high enough
        3. Knee bending: Knee flexing instead of hip flexing (compensation)
        4. Uneven lift: One leg lifting higher than the other
        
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
                    f"Left leg lifting {self.current_symmetry_delta:.1f}° more than right "
                    f"— even out your leg height ({severity})"
                )
            else:
                warnings.append(
                    f"Right leg lifting {self.current_symmetry_delta:.1f}° more than left "
                    f"— even out your leg height ({severity})"
                )
        
        # Check knee bending (should stay nearly straight)
        # Left knee: hip(23) - knee(25) - ankle(27)
        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_ankle = landmarks[27]
        left_knee_angle = calculate_angle(left_hip, left_knee, left_ankle)
        
        # Right knee: hip(24) - knee(26) - ankle(28)
        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_ankle = landmarks[28]
        right_knee_angle = calculate_angle(right_hip, right_knee, right_ankle)
        
        if left_knee_angle < self.max_knee_flexion:
            warnings.append(f"Left knee bending to {left_knee_angle:.1f}° - keep leg straight")
        
        if right_knee_angle < self.max_knee_flexion:
            warnings.append(f"Right knee bending to {right_knee_angle:.1f}° - keep leg straight")
        
        # Check lift height (when in DOWN state of exercise, i.e., leg raised)
        if self.state.value == "down":
            # Check ankle elevation relative to hip
            left_hip = landmarks[23]
            left_ankle = landmarks[27]
            left_lift = calculate_vertical_displacement(left_hip, left_ankle)
            
            right_hip = landmarks[24]
            right_ankle = landmarks[28]
            right_lift = calculate_vertical_displacement(right_hip, right_ankle)
            
            avg_lift = (left_lift + right_lift) / 2
            if avg_lift < self.min_lift_height:
                warnings.append("Lift legs higher - engage core and hip flexors")
        
        return warnings
