"""
Database Models for PhysioTrack

This module defines the database models for users, sessions, and exercise history.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """User model for authentication and profile management."""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    user_type = db.Column(db.String(20), default='patient')  # 'patient' or 'therapist'
    
    # Health metrics (for patients)
    age = db.Column(db.Integer)
    height = db.Column(db.Float)  # in cm
    weight = db.Column(db.Float)  # in kg
    injury_type = db.Column(db.String(100))
    
    # Therapist relationship (for patients)
    therapist_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relationships
    sessions = db.relationship('Session', backref='user', lazy=True, cascade='all, delete-orphan')
    patients = db.relationship('User', backref=db.backref('therapist', remote_side=[id]), lazy='dynamic')
    
    def set_password(self, password):
        """Hash and set password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches hash."""
        return check_password_hash(self.password_hash, password)
    
    def get_total_sessions(self):
        """Get total number of sessions for user."""
        return len(self.sessions)
    
    def get_total_reps(self):
        """Get total reps across all sessions."""
        return sum(session.total_reps for session in self.sessions)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Session(db.Model):
    """Exercise session model for tracking workout history."""
    
    __tablename__ = 'sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exercise_name = db.Column(db.String(100), nullable=False)
    target_reps = db.Column(db.Integer, nullable=False)
    total_reps = db.Column(db.Integer, nullable=False)
    duration = db.Column(db.Float)  # Duration in seconds
    average_symmetry_delta = db.Column(db.Float)
    max_symmetry_delta = db.Column(db.Float)
    
    # JSON data for detailed session info
    session_data = db.Column(db.Text)  # Serialized JSON
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Warning counts
    minor_warnings = db.Column(db.Integer, default=0)
    moderate_warnings = db.Column(db.Integer, default=0)
    severe_warnings = db.Column(db.Integer, default=0)
    
    def get_completion_percentage(self):
        """Calculate completion percentage."""
        if self.target_reps == 0:
            return 0
        return (self.total_reps / self.target_reps) * 100
    
    def get_duration_minutes(self):
        """Convert duration to minutes."""
        if self.duration is None:
            return 0
        return self.duration / 60
    
    def __repr__(self):
        return f'<Session {self.exercise_name} - {self.total_reps} reps>'


class Exercise(db.Model):
    """Exercise model for exercise library."""
    
    __tablename__ = 'exercises'
    
    id = db.Column(db.Integer, primary_key=True)
    exercise_key = db.Column(db.String(50), unique=True, nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50))  # lower_body, upper_body, core, cardio
    difficulty = db.Column(db.String(20))  # beginner, intermediate, advanced
    muscle_groups = db.Column(db.String(200))  # Comma-separated list
    instructions = db.Column(db.Text)
    tips = db.Column(db.Text)
    
    # Default parameters
    default_target_reps = db.Column(db.Integer, default=10)
    asymmetry_threshold = db.Column(db.Float, default=10.0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Exercise {self.display_name}>'
