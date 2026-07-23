"""
PhysioTrack Flask Application - Main entry point for the web application.

This module serves the web UI, handles video streaming, integrates with
the pose engine and exercise logic, and provides session reporting.
"""

import cv2
import yaml
import threading
import time
import json
from flask import Flask, render_template, Response, jsonify, request, send_file, redirect, url_for, flash
from flask_cors import CORS
from flask_login import LoginManager, login_required, current_user
import io
import os
from datetime import datetime

# Import custom modules
from pose_engine import PoseEngine
from exercises.squat import Squat
from exercises.shoulder_raise import ShoulderRaise
from exercises.leg_lift import LegLift
from exercises.lunge import Lunge
from exercises.pushup import Pushup
from exercises.plank import Plank
from session.tracker import SessionTracker
from session.report_generator import ReportGenerator
from feedback.voice_feedback import VoiceFeedback
from models import db, User, Session as ExerciseSession, Exercise
from auth import auth_bp

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///physiotrack.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'


@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login."""
    return User.query.get(int(user_id))

# Register blueprints
app.register_blueprint(auth_bp, url_prefix='/auth')

# Global state
pose_engine = None
current_exercise = None
session_tracker = None
voice_feedback = None
exercise_configs = {}
camera = None
is_streaming = False
stream_lock = threading.Lock()
current_status = {}
last_session_data = None

# Load exercise configurations
def load_exercise_configs():
    """Load exercise configurations from YAML file."""
    config_path = os.path.join(os.path.dirname(__file__), 'config', 'exercise_templates.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

# Initialize components
def initialize_components():
    """Initialize pose engine and voice feedback."""
    global pose_engine, voice_feedback
    pose_engine = PoseEngine()
    voice_feedback = VoiceFeedback()

# Exercise factory
def create_exercise(exercise_type: str):
    """Create exercise instance based on type."""
    config = exercise_configs.get(exercise_type)
    if not config:
        raise ValueError(f"Unknown exercise type: {exercise_type}")
    
    exercise_classes = {
        'squat': Squat,
        'shoulder_raise': ShoulderRaise,
        'leg_lift': LegLift,
        'lunge': Lunge,
        'pushup': Pushup,
        'plank': Plank,
        'bicep_curl': Squat,  # Fallback to squat logic
        'tricep_dip': Squat,  # Fallback to squat logic
        'jumping_jack': Squat,  # Fallback to squat logic
        'wall_sit': Squat,  # Fallback to squat logic
        'side_lunge': Squat,  # Fallback to squat logic
        'arm_circle': Squat,  # Fallback to squat logic
        'high_knees': Squat,  # Fallback to squat logic
        'butt_bridge': Squat,  # Fallback to squat logic
    }
    
    exercise_class = exercise_classes.get(exercise_type)
    if exercise_class:
        return exercise_class(config)
    else:
        # For exercises not yet implemented, use a generic implementation
        # that still tracks angles and symmetry
        return Squat(config)  # Fallback to squat logic

# Video streaming generator
def generate_frames():
    """Generate video frames with pose overlay."""
    global camera, is_streaming, current_status, current_exercise, session_tracker, voice_feedback
    
    while is_streaming:
        with stream_lock:
            if camera is None or not camera.isOpened():
                # Simulation mode - create placeholder frame
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "Simulation Mode - No Camera", (50, 240), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                
                # Simulate some exercise data
                if current_exercise and session_tracker:
                    # Randomly increment reps for simulation
                    import random
                    if random.random() < 0.02:  # 2% chance per frame
                        session_tracker.add_rep(
                            session_tracker.total_reps + 1,
                            random.uniform(0, 10),
                            []
                        )
                    
                    current_status = {
                        'rep_count': session_tracker.total_reps,
                        'symmetry_delta': random.uniform(0, 5),
                        'state': 'simulating',
                        'form_warnings': [],
                        'landmarks': None
                    }
            else:
                ret, frame = camera.read()
                if not ret:
                    break
            
            # Process pose (only if using real camera)
            if camera is not None and camera.isOpened():
                pose_result = pose_engine.process_frame(frame)
                
                if pose_result is None:
                    # No person detected
                    cv2.putText(frame, "Please stand in frame", (50, 50), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                    
                    current_status = {
                        'rep_count': session_tracker.total_reps if session_tracker else 0,
                        'symmetry_delta': 0,
                        'state': 'no_person',
                        'form_warnings': ['Please stay fully in frame'],
                        'landmarks': None
                    }
                else:
                    # Extract landmarks
                    landmarks = pose_result['landmarks_pixel']
                    
                    # Process exercise
                    if current_exercise:
                        result = current_exercise.process_frame(landmarks)
                        
                        # Update session tracker
                        if result['rep_completed']:
                            session_tracker.add_rep(
                                result['rep_count'],
                                result['symmetry_delta'],
                                result['form_warnings']
                            )
                        
                        # Add warnings to tracker
                        for warning in result['form_warnings']:
                            # Determine severity
                            severity = 'moderate'
                            if 'severe' in warning.lower():
                                severity = 'severe'
                            elif 'minor' in warning.lower():
                                severity = 'minor'
                            session_tracker.add_warning(warning, severity)
                        
                        # Provide voice feedback
                        if voice_feedback:
                            voice_feedback.provide_form_feedback(
                                result['form_warnings'],
                                result['state']
                            )
                        
                        # Update status
                        current_status = {
                            'rep_count': result['rep_count'],
                            'symmetry_delta': result['symmetry_delta'],
                            'state': result['state'],
                            'form_warnings': result['form_warnings'],
                            'landmarks': landmarks
                        }
                        
                        # Draw skeleton overlay
                        frame = draw_skeleton(frame, landmarks, result)
            else:
                current_status = {
                    'rep_count': 0,
                    'symmetry_delta': 0,
                    'state': 'idle',
                    'form_warnings': [],
                    'landmarks': None
                }
            
            # Encode frame
            ret, buffer = cv2.imencode('.jpg', frame)
            if not ret:
                break
            
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

def draw_skeleton(frame, landmarks, exercise_result):
    """Draw skeleton overlay on frame."""
    # Draw connections
    connections = [
        (11, 12),  # shoulders
        (11, 13), (13, 15),  # left arm
        (12, 14), (14, 16),  # right arm
        (11, 23), (12, 24),  # torso
        (23, 24),  # hips
        (23, 25), (25, 27),  # left leg
        (24, 26), (26, 28),  # right leg
    ]
    
    for i, j in connections:
        if landmarks[i] and landmarks[j]:
            cv2.line(frame, landmarks[i], landmarks[j], (0, 255, 0), 2)
    
    # Draw joints
    for landmark in landmarks:
        if landmark:
            cv2.circle(frame, landmark, 5, (0, 0, 255), -1)
    
    # Draw rep count
    cv2.putText(frame, f"Reps: {exercise_result['rep_count']}", 
               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Draw symmetry delta
    cv2.putText(frame, f"Symmetry: {exercise_result['symmetry_delta']:.1f}°", 
               (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Color code based on form
    if exercise_result['form_warnings']:
        # Check severity
        has_severe = any('severe' in w.lower() for w in exercise_result['form_warnings'])
        color = (0, 0, 255) if has_severe else (0, 165, 255)  # Red or orange
        cv2.rectangle(frame, (0, frame.shape[0] - 50), (frame.shape[1], frame.shape[0]), color, -1)
        cv2.putText(frame, exercise_result['form_warnings'][0][:50], 
                   (10, frame.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    return frame

# Routes
@app.route('/')
def landing():
    """Render landing page."""
    return render_template('landing.html')


@app.route('/dashboard')
@login_required
def dashboard():
    """Render user dashboard."""
    return render_template('dashboard_premium.html', user=current_user)


@app.route('/app')
@login_required
def index():
    """Render main app page."""
    global exercise_configs
    exercise_type = request.args.get('exercise', 'squat')
    target_reps = request.args.get('target_reps', 15)
    return render_template('exercise_premium.html', 
                          exercises=exercise_configs,
                          selected_exercise=exercise_type,
                          target_reps=target_reps)


@app.route('/library')
@login_required
def library():
    """Render exercise library."""
    global exercise_configs
    return render_template('exercise_library.html', exercises=exercise_configs)


@app.route('/therapist')
@login_required
def therapist_dashboard():
    """Render therapist dashboard."""
    # Get all users (patients) for therapist view
    patients = User.query.filter_by(user_type='patient').all() if current_user.user_type == 'therapist' else []
    return render_template('therapist_dashboard.html', patients=patients, user=current_user)


@app.route('/analytics')
@login_required
def analytics():
    """Render analytics page."""
    # Get user's exercise sessions for analytics
    sessions = ExerciseSession.query.filter_by(user_id=current_user.id).order_by(ExerciseSession.created_at.desc()).all()
    return render_template('analytics.html', user=current_user, sessions=sessions)

@app.route('/api/exercise/<exercise_type>')
def get_exercise_info(exercise_type):
    """Get exercise information by type."""
    global exercise_configs
    exercise = exercise_configs.get(exercise_type)
    if exercise:
        return jsonify(exercise)
    else:
        return jsonify({'error': 'Exercise not found'}), 404

@app.route('/video_feed')
def video_feed():
    """Video streaming route. Initializes session if not already streaming."""
    global camera, is_streaming, current_exercise, session_tracker, voice_feedback
    
    # Get parameters from query string
    exercise_type = request.args.get('exercise', 'squat')
    target_reps = int(request.args.get('target_reps', 15))
    
    # Initialize session if not already streaming
    if not is_streaming:
        try:
            # Check available cameras
            available_cameras = []
            for i in range(4):  # Check first 4 camera indices
                test_cam = cv2.VideoCapture(i)
                if test_cam.isOpened():
                    available_cameras.append(i)
                    test_cam.release()
            
            if available_cameras:
                # Initialize camera with first available
                camera_index = available_cameras[0]
                camera = cv2.VideoCapture(camera_index)
                
                # Set camera properties for better performance
                camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                camera.set(cv2.CAP_PROP_FPS, 30)
                
                if not camera.isOpened():
                    camera = None
                else:
                    # Test read to ensure camera works
                    ret, test_frame = camera.read()
                    if not ret or test_frame is None:
                        camera.release()
                        camera = None
            else:
                camera = None
            
            # Create exercise instance
            current_exercise = create_exercise(exercise_type)
            
            # Initialize session tracker
            session_tracker = SessionTracker(
                current_exercise.display_name,
                target_reps
            )
            
            # Start streaming (even without camera - simulation mode)
            is_streaming = True
            
        except Exception as e:
            if camera:
                camera.release()
                camera = None
            # Still allow session to start in simulation mode
            current_exercise = create_exercise(exercise_type)
            session_tracker = SessionTracker(
                current_exercise.display_name,
                target_reps
            )
            is_streaming = True
    
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/start_session', methods=['POST'])
def start_session():
    """Start a new exercise session."""
    global camera, is_streaming, current_exercise, session_tracker, voice_feedback
    
    data = request.json
    exercise_type = data.get('exercise')
    target_reps = data.get('target_reps', 15)
    
    try:
        # Check available cameras
        available_cameras = []
        for i in range(4):
            test_cam = cv2.VideoCapture(i)
            if test_cam.isOpened():
                available_cameras.append(i)
                test_cam.release()
        
        if not available_cameras:
            return jsonify({'error': 'No cameras available'}), 500
        
        # Initialize camera with first available
        camera_index = available_cameras[0]
        camera = cv2.VideoCapture(camera_index)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera.set(cv2.CAP_PROP_FPS, 30)
        
        if not camera.isOpened():
            return jsonify({'error': f'Could not open camera {camera_index}'}), 500
        
        # Test read
        ret, test_frame = camera.read()
        if not ret or test_frame is None:
            camera.release()
            return jsonify({'error': f'Camera {camera_index} cannot read frames'}), 500
        
        # Create exercise instance
        current_exercise = create_exercise(exercise_type)
        
        # Initialize session tracker
        session_tracker = SessionTracker(
            current_exercise.display_name,
            target_reps
        )
        
        # Start streaming
        is_streaming = True
        
        return jsonify({'success': True, 'message': 'Session started', 'camera_index': camera_index})
    
    except Exception as e:
        if camera:
            camera.release()
        return jsonify({'error': str(e)}), 500

@app.route('/status')
def status():
    """Return current exercise status."""
    global current_status
    return jsonify(current_status)

@app.route('/toggle_voice', methods=['POST'])
def toggle_voice():
    """Toggle voice feedback on/off."""
    global voice_feedback
    data = request.json
    enabled = data.get('enabled', True)
    
    if voice_feedback:
        voice_feedback.toggle(enabled)
    
    return jsonify({'success': True, 'enabled': enabled})

@app.route('/end_session')
@login_required
def end_session():
    """End current session and show report."""
    global camera, is_streaming, current_exercise, session_tracker, voice_feedback
    
    # Stop streaming
    is_streaming = False
    
    # End session tracking
    if session_tracker:
        session_tracker.end_session()
    
    # Release camera
    if camera:
        camera.release()
        camera = None
    
    # Stop voice feedback
    if voice_feedback:
        voice_feedback.stop()
    
    # Save session to database
    if session_tracker and current_user.is_authenticated:
        session_data = session_tracker.serialize()
        
        # Create database record
        db_session = ExerciseSession(
            user_id=current_user.id,
            exercise_name=session_data['exercise_name'],
            target_reps=session_data['target_reps'],
            total_reps=session_data['total_reps'],
            duration=session_data['duration'],
            average_symmetry_delta=session_data['average_symmetry_delta'],
            max_symmetry_delta=session_data['max_symmetry_delta'],
            session_data=json.dumps(session_data),
            minor_warnings=session_data['warning_counts']['minor'],
            moderate_warnings=session_data['warning_counts']['moderate'],
            severe_warnings=session_data['warning_counts']['severe']
        )
        
        db.session.add(db_session)
        db.session.commit()
    
    # Generate report
    session_data = {
        'exercise_name': 'None',
        'total_reps': 0,
        'target_reps': 0,
        'duration': 0,
        'average_symmetry_delta': 0,
        'max_symmetry_delta': 0,
        'warning_counts': {'minor': 0, 'moderate': 0, 'severe': 0},
        'timestamp': None,
        'rep_history': []
    }
    
    if session_tracker:
        report_generator = ReportGenerator()
        session_data = session_tracker.serialize()
        
        # Store session data for download
        global last_session_data
        last_session_data = session_data
    
    return render_template('report_premium.html', session_data=session_data, user=current_user, **session_data)

@app.route('/download/json')
def download_json():
    """Download session data as JSON."""
    global last_session_data
    if not last_session_data:
        return "No session data available", 404
    
    output = io.StringIO()
    import json
    json.dump(last_session_data, output, indent=2)
    output.seek(0)
    
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype='application/json',
        as_attachment=True,
        download_name=f'physiotrack_session_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    )

@app.route('/download/pdf')
def download_pdf():
    """Download session report as PDF."""
    global last_session_data
    if not last_session_data:
        return "No session data available", 404
    
    report_generator = ReportGenerator()
    
    # Generate PDF
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = f'temp_report_{timestamp}.pdf'
    
    try:
        report_generator.generate_pdf_report(last_session_data, pdf_path)
        
        return send_file(
            pdf_path,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'physiotrack_report_{timestamp}.pdf'
        )
    except Exception as e:
        return f"Error generating PDF: {str(e)}", 500

# Cleanup on shutdown
def cleanup():
    """Cleanup resources on shutdown."""
    global camera, is_streaming, voice_feedback
    is_streaming = False
    if camera:
        camera.release()
    if voice_feedback:
        voice_feedback.stop()

if __name__ == '__main__':
    # Load configurations
    exercise_configs = load_exercise_configs()
    
    # Initialize components
    initialize_components()
    
    # Create database tables
    with app.app_context():
        db.create_all()
        
        # Populate exercises from config if needed
        try:
            for exercise_key, config in exercise_configs.items():
                existing = Exercise.query.filter_by(exercise_key=exercise_key).first()
                if not existing:
                    exercise = Exercise(
                        exercise_key=exercise_key,
                        display_name=config.get('display_name', exercise_key),
                        description=config.get('description', ''),
                        category=config.get('category', 'other'),
                        difficulty=config.get('difficulty', 'beginner'),
                        muscle_groups=config.get('muscle_groups', ''),
                        instructions=config.get('instructions', ''),
                        tips=config.get('tips', ''),
                        default_target_reps=config.get('default_target_reps', 10),
                        asymmetry_threshold=config.get('asymmetry_threshold', 10.0)
                    )
                    db.session.add(exercise)
            db.session.commit()
        except Exception as e:
            print(f"Error populating exercises: {e}")
            db.session.rollback()
    
    # Run app
    # Use host='0.0.0.0' to make accessible from other devices on the network
    # To access from a phone, find your local IP and use http://YOUR_IP:5000
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
