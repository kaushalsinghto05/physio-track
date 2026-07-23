"""
Pose Engine - MediaPipe Pose wrapper for body landmark detection.

This module provides a clean interface to MediaPipe's Pose solution,
handling initialization, frame processing, and landmark extraction.
"""

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from typing import Optional, Tuple, List, Dict
import urllib.request
import os


class PoseEngine:
    """
    Wrapper for MediaPipe Pose solution using the new Tasks API.
    
    Detects 33 body landmarks and returns both normalized (0-1) and
    pixel-space coordinates for each landmark.
    """
    
    def __init__(self, 
                 model_complexity: int = 1,
                 min_detection_confidence: float = 0.6,
                 min_tracking_confidence: float = 0.6):
        """
        Initialize MediaPipe Pose Landmarker.
        
        Args:
            model_complexity: 0 for lite, 1 for full model (not used in new API)
            min_detection_confidence: Minimum confidence for pose detection
            min_tracking_confidence: Minimum confidence for landmark tracking
        """
        # Download model if not present
        model_path = 'pose_landmarker_lite.task'
        if not os.path.exists(model_path):
            print("Downloading Pose Landmarker model...")
            try:
                url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
                urllib.request.urlretrieve(url, model_path)
                print("Model downloaded successfully")
            except Exception as e:
                print(f"Failed to download model: {e}")
                raise
        
        # Create PoseLandmarker options
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            min_pose_detection_confidence=min_detection_confidence,
            min_pose_presence_confidence=min_tracking_confidence,
            min_tracking_confidence=min_tracking_confidence,
            output_segmentation_masks=False,
            num_poses=1
        )
        
        self.pose = vision.PoseLandmarker.create_from_options(options)
        
        # Store frame dimensions for pixel coordinate conversion
        self.frame_width = None
        self.frame_height = None
        self.frame_timestamp_ms = 0
    
    def process_frame(self, frame: np.ndarray) -> Optional[Dict]:
        """
        Process a video frame and extract pose landmarks.
        
        Args:
            frame: Input BGR image from OpenCV
            
        Returns:
            Dictionary containing:
            - 'landmarks_normalized': List of (x, y, z, visibility) tuples in 0-1 range
            - 'landmarks_pixel': List of (x, y) tuples in pixel coordinates
            - 'frame': The processed frame with optional annotations
            None if no person is detected
        """
        if self.frame_width is None or self.frame_height is None:
            self.frame_height, self.frame_width = frame.shape[:2]
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Convert to MediaPipe Image format
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # Process the frame with timestamp for video mode
        self.frame_timestamp_ms += 33  # Approx 30 FPS
        results = self.pose.detect_for_video(mp_image, self.frame_timestamp_ms)
        
        if not results.pose_landmarks:
            return None
        
        # Get the first pose landmarks
        pose_landmarks = results.pose_landmarks[0]
        
        # Extract landmarks in both coordinate systems
        landmarks_normalized = []
        landmarks_pixel = []
        
        for landmark in pose_landmarks:
            # Normalized coordinates (0-1)
            landmarks_normalized.append((
                landmark.x,
                landmark.y,
                landmark.z,
                landmark.visibility
            ))
            
            # Pixel coordinates
            pixel_x = int(landmark.x * self.frame_width)
            pixel_y = int(landmark.y * self.frame_height)
            landmarks_pixel.append((pixel_x, pixel_y))
        
        return {
            'landmarks_normalized': landmarks_normalized,
            'landmarks_pixel': landmarks_pixel,
            'frame': frame
        }
    
    def draw_landmarks(self, frame: np.ndarray, landmarks: List) -> np.ndarray:
        """
        Draw pose landmarks on frame for visualization.
        
        Args:
            frame: Input frame
            landmarks: Normalized landmarks from process_frame
            
        Returns:
            Frame with landmarks drawn
        """
        # Simple landmark drawing
        for i, (x, y, z, visibility) in enumerate(landmarks):
            pixel_x = int(x * self.frame_width)
            pixel_y = int(y * self.frame_height)
            
            # Draw landmark point
            cv2.circle(frame, (pixel_x, pixel_y), 5, (0, 255, 0), -1)
        
        return frame
    
    def get_joint_coordinates(self, landmarks: List, joint_index: int) -> Tuple[float, float]:
        """
        Get pixel coordinates for a specific joint.
        
        Args:
            landmarks: Landmark list from process_frame
            joint_index: MediaPipe joint index (0-32)
            
        Returns:
            (x, y) pixel coordinates
        """
        return landmarks[joint_index]
    
    def close(self):
        """Clean up resources."""
        if hasattr(self.pose, 'close'):
            self.pose.close()
