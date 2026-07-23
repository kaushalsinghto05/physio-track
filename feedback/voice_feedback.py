"""
Voice Feedback - Real-time audio feedback using text-to-speech.

This module provides spoken cues for form issues and encouragement during exercise.
"""

import pyttsx3
import time
from typing import Dict, Optional
from threading import Thread


class VoiceFeedback:
    """
    Provides real-time voice feedback for exercise form and encouragement.
    
    Features:
    - Spoken cues for specific form issues
    - Cooldown logic to prevent repetition spam
    - Toggle on/off from web UI
    - Threaded speech to avoid blocking main loop
    """
    
    def __init__(self):
        """Initialize voice feedback engine."""
        self.enabled = True
        self.engine = None
        self.cooldown_period = 4.0  # Seconds between same cue
        self.last_spoken: Dict[str, float] = {}  # Track last time each cue was spoken
        
        # Initialize TTS engine
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 150)  # Speech rate
            self.engine.setProperty('volume', 0.9)  # Volume level
        except Exception as e:
            print(f"Failed to initialize TTS engine: {e}")
            self.enabled = False
    
    def speak(self, text: str):
        """
        Speak text using TTS engine.
        
        Args:
            text: Text to speak
        """
        if not self.enabled or self.engine is None:
            return
        
        def _speak_thread():
            try:
                self.engine.say(text)
                self.engine.runAndWait()
            except Exception as e:
                print(f"Error speaking: {e}")
        
        # Run in separate thread to avoid blocking
        thread = Thread(target=_speak_thread)
        thread.daemon = True
        thread.start()
    
    def can_speak(self, cue_key: str) -> bool:
        """
        Check if a cue can be spoken based on cooldown.
        
        Args:
            cue_key: Unique identifier for the cue type
            
        Returns:
            True if cue can be spoken, False if in cooldown
        """
        if not self.enabled:
            return False
        
        current_time = time.time()
        last_time = self.last_spoken.get(cue_key, 0)
        
        if current_time - last_time >= self.cooldown_period:
            return True
        return False
    
    def speak_cue(self, cue_key: str, text: str):
        """
        Speak a cue if cooldown has elapsed.
        
        Args:
            cue_key: Unique identifier for the cue type
            text: Text to speak
        """
        if self.can_speak(cue_key):
            self.speak(text)
            self.last_spoken[cue_key] = time.time()
    
    def provide_form_feedback(self, warnings: list, state: str):
        """
        Provide voice feedback based on form warnings.
        
        Args:
            warnings: List of form warning strings
            state: Current exercise state (up/down/transition)
        """
        if not warnings:
            # No warnings, maybe provide encouragement
            if state == "up":
                self.speak_cue("good_rep", "Great rep")
            return
        
        # Analyze warnings and provide appropriate feedback
        for warning in warnings:
            warning_lower = warning.lower()
            
            # Asymmetry warnings
            if "asymmetry" in warning_lower or "compensation" in warning_lower:
                if "left" in warning_lower:
                    self.speak_cue("left_asymmetry", "Even out your left side")
                elif "right" in warning_lower:
                    self.speak_cue("right_asymmetry", "Even out your right side")
                else:
                    self.speak_cue("asymmetry", "Even out your movement")
            
            # Depth warnings
            elif "depth" in warning_lower or "lower" in warning_lower:
                self.speak_cue("depth", "Go lower")
            
            # Back/torso warnings
            elif "back" in warning_lower or "lean" in warning_lower or "chest" in warning_lower:
                self.speak_cue("posture", "Straighten your back")
            
            # Knee warnings
            elif "knee" in warning_lower:
                if "caving" in warning_lower or "inward" in warning_lower:
                    self.speak_cue("knees", "Push your knees outward")
                else:
                    self.speak_cue("knees", "Watch your knee alignment")
            
            # Arm warnings
            elif "arm" in warning_lower or "shoulder" in warning_lower:
                self.speak_cue("arms", "Even out your arms")
            
            # Height warnings
            elif "higher" in warning_lower or "lift" in warning_lower:
                self.speak_cue("height", "Lift higher")
            
            # Straight leg warnings
            elif "straight" in warning_lower or "bending" in warning_lower:
                self.speak_cue("straight", "Keep your leg straight")
    
    def toggle(self, enabled: bool):
        """
        Toggle voice feedback on/off.
        
        Args:
            enabled: Whether to enable voice feedback
        """
        self.enabled = enabled
    
    def reset_cooldowns(self):
        """Reset all cooldown timers."""
        self.last_spoken.clear()
    
    def stop(self):
        """Stop any ongoing speech and cleanup."""
        if self.engine:
            try:
                self.engine.stop()
            except:
                pass
