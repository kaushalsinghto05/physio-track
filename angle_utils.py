"""
Angle Utilities - Vector math for biomechanical angle calculations.

This module provides functions for calculating angles between joints,
measuring symmetry, and flagging asymmetries based on biomechanical thresholds.
"""

import numpy as np
from typing import Tuple, Dict


def calculate_angle(a: Tuple[float, float], 
                    b: Tuple[float, float], 
                    c: Tuple[float, float]) -> float:
    """
    Calculate the angle at point b formed by points a-b-c.
    
    Uses vector dot product and arccosine to compute the angle.
    This is the standard method for computing joint angles in biomechanics.
    
    Biomechanical reasoning:
    - For a joint like the knee, point a would be the hip, b the knee, c the ankle
    - The angle represents how much the joint is flexed/extended
    - 180° = fully extended (straight), smaller angles = more flexed (bent)
    
    Args:
        a: (x, y) coordinates of first point (e.g., hip)
        b: (x, y) coordinates of vertex point (e.g., knee)
        c: (x, y) coordinates of third point (e.g., ankle)
        
    Returns:
        Angle in degrees (0-180)
    """
    # Create vectors from b to a and b to c
    vector_ba = np.array(a) - np.array(b)
    vector_bc = np.array(c) - np.array(b)
    
    # Calculate dot product
    dot_product = np.dot(vector_ba, vector_bc)
    
    # Calculate magnitudes
    magnitude_ba = np.linalg.norm(vector_ba)
    magnitude_bc = np.linalg.norm(vector_bc)
    
    # Avoid division by zero
    if magnitude_ba == 0 or magnitude_bc == 0:
        return 0.0
    
    # Calculate cosine of angle
    cosine_angle = dot_product / (magnitude_ba * magnitude_bc)
    
    # Clamp to valid range for arccos (handle floating point errors)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    
    # Calculate angle in radians, then convert to degrees
    angle_rad = np.arccos(cosine_angle)
    angle_deg = np.degrees(angle_rad)
    
    return angle_deg


def symmetry_delta(left_angle: float, right_angle: float) -> float:
    """
    Calculate the absolute difference between left and right side angles.
    
    Biomechanical reasoning:
    - In symmetrical exercises (squats, shoulder raises), both sides should move similarly
    - A large delta indicates compensation, imbalance, or asymmetry
    - This can reveal issues like favoring one leg, muscle imbalances, or injury compensation
    
    Args:
        left_angle: Angle measurement from left side (degrees)
        right_angle: Angle measurement from right side (degrees)
        
    Returns:
        Absolute difference in degrees
    """
    return abs(left_angle - right_angle)


def flag_asymmetry(delta: float, 
                   threshold_deg: float = 10) -> Tuple[bool, str]:
    """
    Determine if asymmetry is significant and classify severity.
    
    Biomechanical reasoning:
    - Minor asymmetry (0-10°): Normal variation, usually acceptable
    - Moderate asymmetry (10-20°): May indicate compensation, worth monitoring
    - Severe asymmetry (>20°): Likely significant compensation or imbalance, should be addressed
    
    Args:
        delta: Symmetry delta in degrees
        threshold_deg: Threshold for flagging asymmetry (default 10°)
        
    Returns:
        Tuple of (is_asymmetric, severity_label)
        severity_label: 'none', 'minor', 'moderate', or 'severe'
    """
    if delta < threshold_deg:
        return (False, 'none')
    elif delta < 15:
        return (True, 'minor')
    elif delta < 20:
        return (True, 'moderate')
    else:
        return (True, 'severe')


def calculate_vertical_angle(point: Tuple[float, float], 
                            reference_point: Tuple[float, float]) -> float:
    """
    Calculate angle of a line segment relative to vertical.
    
    Biomechanical reasoning:
    - Used to measure torso lean, arm elevation, etc.
    - 0° = perfectly vertical, larger angles = more deviation from vertical
    
    Args:
        point: (x, y) coordinates of the point
        reference_point: (x, y) coordinates of the reference (e.g., hip for torso lean)
        
    Returns:
        Angle from vertical in degrees
    """
    # Vector from reference to point
    vector = np.array(point) - np.array(reference_point)
    
    # Vertical reference vector (pointing up)
    vertical = np.array([0, -1])  # Negative y is up in image coordinates
    
    # Calculate angle using dot product
    dot_product = np.dot(vector, vertical)
    magnitude = np.linalg.norm(vector)
    
    if magnitude == 0:
        return 0.0
    
    cosine_angle = dot_product / magnitude
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    
    angle_rad = np.arccos(cosine_angle)
    angle_deg = np.degrees(angle_rad)
    
    return angle_deg


def calculate_horizontal_displacement(point1: Tuple[float, float],
                                     point2: Tuple[float, float]) -> float:
    """
    Calculate horizontal displacement between two points.
    
    Biomechanical reasoning:
    - Used to measure side-to-side movement, arm width, etc.
    - Important for detecting lateral shifts during exercises
    
    Args:
        point1: (x, y) coordinates of first point
        point2: (x, y) coordinates of second point
        
    Returns:
        Horizontal distance in pixels
    """
    return abs(point1[0] - point2[0])


def calculate_vertical_displacement(point1: Tuple[float, float],
                                   point2: Tuple[float, float]) -> float:
    """
    Calculate vertical displacement between two points.
    
    Biomechanical reasoning:
    - Used to measure lift height, squat depth, etc.
    - Critical for determining if exercise range of motion is adequate
    
    Args:
        point1: (x, y) coordinates of first point
        point2: (x, y) coordinates of second point
        
    Returns:
        Vertical distance in pixels
    """
    return abs(point1[1] - point2[1])
