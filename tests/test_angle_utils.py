"""
Unit tests for angle_utils.py

Tests vector math functions including angle calculation, symmetry detection,
and displacement calculations.
"""

import pytest
import numpy as np
import sys
import os

# Add parent directory to path to import angle_utils
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from angle_utils import (
    calculate_angle,
    symmetry_delta,
    flag_asymmetry,
    calculate_vertical_angle,
    calculate_horizontal_displacement,
    calculate_vertical_displacement
)


class TestCalculateAngle:
    """Tests for calculate_angle function."""
    
    def test_right_angle(self):
        """Test calculation of a 90-degree angle."""
        # Right angle at origin
        a = (0, 1)  # Point up
        b = (0, 0)  # Vertex at origin
        c = (1, 0)  # Point right
        
        angle = calculate_angle(a, b, c)
        assert abs(angle - 90.0) < 0.1, f"Expected 90°, got {angle}°"
    
    def test_straight_line(self):
        """Test calculation of a 180-degree angle (straight line)."""
        a = (0, 0)
        b = (1, 0)
        c = (2, 0)
        
        angle = calculate_angle(a, b, c)
        assert abs(angle - 180.0) < 0.1, f"Expected 180°, got {angle}°"
    
    def test_zero_angle(self):
        """Test calculation when points overlap (zero angle)."""
        a = (1, 1)
        b = (1, 1)
        c = (2, 2)
        
        angle = calculate_angle(a, b, c)
        # When vertex equals another point, should return 0
        assert angle == 0.0, f"Expected 0°, got {angle}°"
    
    def test_acute_angle(self):
        """Test calculation of an acute angle (< 90°)."""
        a = (0, 1)
        b = (0, 0)
        c = (0.5, 0)
        
        angle = calculate_angle(a, b, c)
        assert 0 < angle < 90, f"Expected acute angle, got {angle}°"
    
    def test_obtuse_angle(self):
        """Test calculation of an obtuse angle (> 90°)."""
        a = (-1, 1)
        b = (0, 0)
        c = (1, 0)
        
        angle = calculate_angle(a, b, c)
        assert 90 < angle < 180, f"Expected obtuse angle, got {angle}°"
    
    def test_symmetric_angles(self):
        """Test that symmetric configurations produce same angle."""
        # Left side
        a1 = (-1, 1)
        b1 = (0, 0)
        c1 = (-1, -1)
        
        # Right side (mirrored)
        a2 = (1, 1)
        b2 = (0, 0)
        c2 = (1, -1)
        
        angle1 = calculate_angle(a1, b1, c1)
        angle2 = calculate_angle(a2, b2, c2)
        
        assert abs(angle1 - angle2) < 0.1, f"Symmetric angles should be equal: {angle1}° vs {angle2}°"


class TestSymmetryDelta:
    """Tests for symmetry_delta function."""
    
    def test_perfect_symmetry(self):
        """Test delta when angles are identical."""
        delta = symmetry_delta(90.0, 90.0)
        assert delta == 0.0, f"Expected 0° for perfect symmetry, got {delta}°"
    
    def test_asymmetry(self):
        """Test delta when angles differ."""
        delta = symmetry_delta(85.0, 95.0)
        assert delta == 10.0, f"Expected 10°, got {delta}°"
    
    def test_large_asymmetry(self):
        """Test delta with large angle difference."""
        delta = symmetry_delta(70.0, 110.0)
        assert delta == 40.0, f"Expected 40°, got {delta}°"
    
    def test_negative_difference(self):
        """Test that delta is always positive."""
        delta = symmetry_delta(95.0, 85.0)
        assert delta == 10.0, f"Expected 10°, got {delta}°"


class TestFlagAsymmetry:
    """Tests for flag_asymmetry function."""
    
    def test_no_asymmetry(self):
        """Test when delta is below threshold."""
        is_flagged, severity = flag_asymmetry(5.0, threshold_deg=10)
        assert not is_flagged, "Should not flag asymmetry below threshold"
        assert severity == 'none', f"Expected 'none', got '{severity}'"
    
    def test_minor_asymmetry(self):
        """Test minor asymmetry (10-15°)."""
        is_flagged, severity = flag_asymmetry(12.0, threshold_deg=10)
        assert is_flagged, "Should flag asymmetry above threshold"
        assert severity == 'minor', f"Expected 'minor', got '{severity}'"
    
    def test_moderate_asymmetry(self):
        """Test moderate asymmetry (15-20°)."""
        is_flagged, severity = flag_asymmetry(17.0, threshold_deg=10)
        assert is_flagged, "Should flag asymmetry above threshold"
        assert severity == 'moderate', f"Expected 'moderate', got '{severity}'"
    
    def test_severe_asymmetry(self):
        """Test severe asymmetry (> 20°)."""
        is_flagged, severity = flag_asymmetry(25.0, threshold_deg=10)
        assert is_flagged, "Should flag asymmetry above threshold"
        assert severity == 'severe', f"Expected 'severe', got '{severity}'"
    
    def test_custom_threshold(self):
        """Test with custom threshold."""
        is_flagged, severity = flag_asymmetry(8.0, threshold_deg=5)
        assert is_flagged, "Should flag with custom threshold"
        assert severity == 'minor', f"Expected 'minor', got '{severity}'"


class TestCalculateVerticalAngle:
    """Tests for calculate_vertical_angle function."""
    
    def test_perfectly_vertical(self):
        """Test angle when line is perfectly vertical."""
        angle = calculate_vertical_angle((0, 10), (0, 0))
        assert abs(angle - 0.0) < 0.1, f"Expected 0° for vertical, got {angle}°"
    
    def test_horizontal_line(self):
        """Test angle when line is horizontal."""
        angle = calculate_vertical_angle((10, 0), (0, 0))
        assert abs(angle - 90.0) < 0.1, f"Expected 90° for horizontal, got {angle}°"
    
    def test_diagonal_line(self):
        """Test angle for diagonal line."""
        angle = calculate_vertical_angle((10, 10), (0, 0))
        assert 0 < angle < 90, f"Expected angle between 0-90°, got {angle}°"


class TestCalculateHorizontalDisplacement:
    """Tests for calculate_horizontal_displacement function."""
    
    def test_zero_displacement(self):
        """Test when points have same x coordinate."""
        displacement = calculate_horizontal_displacement((5, 0), (5, 10))
        assert displacement == 0, f"Expected 0, got {displacement}"
    
    def test_positive_displacement(self):
        """Test horizontal displacement."""
        displacement = calculate_horizontal_displacement((0, 0), (10, 5))
        assert displacement == 10, f"Expected 10, got {displacement}"
    
    def test_negative_displacement(self):
        """Test that displacement is always positive."""
        displacement = calculate_horizontal_displacement((10, 0), (0, 5))
        assert displacement == 10, f"Expected 10, got {displacement}"


class TestCalculateVerticalDisplacement:
    """Tests for calculate_vertical_displacement function."""
    
    def test_zero_displacement(self):
        """Test when points have same y coordinate."""
        displacement = calculate_vertical_displacement((0, 5), (10, 5))
        assert displacement == 0, f"Expected 0, got {displacement}"
    
    def test_positive_displacement(self):
        """Test vertical displacement."""
        displacement = calculate_vertical_displacement((0, 0), (5, 10))
        assert displacement == 10, f"Expected 10, got {displacement}"
    
    def test_negative_displacement(self):
        """Test that displacement is always positive."""
        displacement = calculate_vertical_displacement((0, 10), (5, 0))
        assert displacement == 10, f"Expected 10, got {displacement}"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
