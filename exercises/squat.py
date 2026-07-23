"""
Squat Exercise - Lower body exercise implementation.

Tracks hip-knee-ankle angles to count squat repetitions and detect form issues
including asymmetry, insufficient depth, and excessive forward lean.
"""

from typing import List, Tuple
from .base_exercise import BaseExercise
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from angle_utils import calculate_angle, calculate_vertical_angle, flag_asymmetry


class Squat(BaseExercise):
    """
    Squat exercise implementation.
    
    Biomechanical reasoning:
    - Hip-knee-ankle angle measures knee flexion/extension
    - 180° = fully extended (standing), smaller angles = deeper squat
    - Good squat depth typically involves reaching ~90-100° at the knee
    - Asymmetry indicates favoring one leg, potentially due to injury or weakness
    - Forward torso lean can indicate weak glutes or poor form
    """
    
    def __init__(self, config: dict):
        """Initialize squat with configuration."""
        super().__init__(config)
        
        # Torso joints for lean detection
        self.torso_left_joints = config.get('torso_left_joints', [11, 23])
        self.torso_right_joints = config.get('torso_right_joints', [12, 24])
        self.max_torso_lean = config.get('max_torso_lean', 30)
    
    def calculate_angles(self, landmarks: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Calculate hip-knee-ankle angles for both legs.
        
        Biomechanical reasoning:
        - The hip-knee-ankle angle is the primary indicator of squat depth
        - Left side: left hip (23) - left knee (25) - left ankle (27)
        - Right side: right hip (24) - right knee (26) - right ankle (28)
        - This angle decreases as you squat down and increases as you stand up
        
        Args:
            landmarks: List of (x, y) pixel coordinates for all 33 landmarks
            
        Returns:
            Tuple of (left_knee_angle, right_knee_angle) in degrees
        """
        # Left leg: hip(23) - knee(25) - ankle(27)
        left_hip = landmarks[23]
        left_knee = landmarks[25]
        left_ankle = landmarks[27]
        left_angle = calculate_angle(left_hip, left_knee, left_ankle)
        
        # Right leg: hip(24) - knee(26) - ankle(28)
        right_hip = landmarks[24]
        right_knee = landmarks[26]
        right_ankle = landmarks[28]
        right_angle = calculate_angle(right_hip, right_knee, right_ankle)
        
        return left_angle, right_angle
    
    def check_form(self, landmarks: List[Tuple[float, float]]) -> List[str]:
        """
        Check squat form and return warnings.
        
        Biomechanical checks:
        1. Asymmetry: Left vs right knee angle difference
        2. Insufficient depth: Not reaching minimum squat depth
        3. Torso lean: Excessive forward lean indicating poor form
        4. Knee valgus/varus: Knees caving in or bowing out (simplified check)
        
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
        
        # Check squat depth (only when in DOWN state)
        avg_angle = (self.current_left_angle + self.current_right_angle) / 2
        if avg_angle > 120 and self.state.value == "down":
            warnings.append("Squat depth insufficient - try going lower")
        
        # Check torso lean
        # Left side: shoulder(11) to hip(23) relative to vertical
        left_shoulder = landmarks[11]
        left_hip = landmarks[23]
        left_lean = calculate_vertical_angle(left_shoulder, left_hip)
        
        # Right side: shoulder(12) to hip(24) relative to vertical
        right_shoulder = landmarks[12]
        right_hip = landmarks[24]
        right_lean = calculate_vertical_angle(right_shoulder, right_hip)
        
        avg_lean = (left_lean + right_lean) / 2
        if avg_lean > self.max_torso_lean:
            warnings.append(f"Back leaning forward {avg_lean:.1f}° - keep chest up")
        
        # Check for knee alignment (simplified - check horizontal distance between knees)
        left_knee = landmarks[25]
        right_knee = landmarks[26]
        knee_width = abs(left_knee[0] - right_knee[0])
        
        # Compare to hip width as reference
        left_hip = landmarks[23]
        right_hip = landmarks[24]
        hip_width = abs(left_hip[0] - right_hip[0])
        
        # If knees are significantly narrower than hips, may indicate valgus
        if knee_width < hip_width * 0.8 and self.state.value == "down":
            warnings.append("Knees may be caving inward - push knees outward")
        
        return warnings
