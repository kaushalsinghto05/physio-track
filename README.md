# PhysioTrack - At-Home Physiotherapy Assistant

PhysioTrack is a computer-vision powered physiotherapy assistant that uses MediaPipe Pose to count exercise repetitions and detect form issues in real-time. It provides live feedback on asymmetry, bad form, and exercise technique through a web interface accessible from your computer or phone.

## ⚠️ Disclaimer

**This tool is a home-exercise aid and does not replace professional medical assessment.** Patients should follow their physiotherapist's guidance and report the session summary to them. Always consult with a qualified healthcare professional before starting any exercise program.

## Features

- **Real-time Rep Counting**: Automatically counts repetitions using pose estimation
- **Form Analysis**: Detects asymmetry, poor form, and technique issues
- **Live Feedback**: Color-coded status banner (green/yellow/red) and voice cues
- **Session Reports**: Detailed HTML/PDF reports with rep-by-rep breakdown
- **Multi-Exercise Support**: Squats, shoulder raises, and leg lifts (easily extensible)
- **Phone Accessible**: Use your phone as a second screen on the same Wi-Fi network

## Tech Stack

- **Python 3.10+**
- **OpenCV** - Video capture and rendering
- **MediaPipe** - 33-point body landmark detection
- **NumPy** - Vector/angle math
- **Flask** - Web server and API
- **pyttsx3** - Offline text-to-speech for voice feedback
- **Jinja2** - HTML template rendering
- **WeasyPrint** (optional) - PDF generation

## Project Structure

```
physio-track/
├── app.py                     # Flask entrypoint
├── pose_engine.py              # MediaPipe Pose wrapper
├── angle_utils.py              # Vector math utilities
├── exercises/
│   ├── __init__.py
│   ├── base_exercise.py        # Abstract exercise class
│   ├── squat.py                # Squat implementation
│   ├── shoulder_raise.py       # Shoulder raise implementation
│   └── leg_lift.py             # Leg lift implementation
├── config/
│   └── exercise_templates.yaml # Exercise configuration
├── session/
│   ├── tracker.py              # Session data tracking
│   └── report_generator.py     # Report generation
├── feedback/
│   └── voice_feedback.py       # TTS voice feedback
├── static/
│   ├── style.css               # Web UI styles
│   └── main.js                 # Frontend JavaScript
├── templates/
│   ├── index.html              # Live session page
│   └── report.html             # Session report page
├── tests/
│   └── test_angle_utils.py     # Unit tests
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Installation

### Prerequisites

- Python 3.10 or higher
- A webcam (built-in or USB)
- (Optional) For PDF export: GTK+ libraries on Linux

### Setup Steps

1. **Clone or download the project**
   ```bash
   cd physio-track
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Verify installation**
   ```bash
   pytest tests/test_angle_utils.py -v
   ```

## Running the Application

### Start the Server

```bash
python app.py
```

The server will start on `http://0.0.0.0:5000`

### Access from Your Computer

Open your web browser and navigate to:
```
http://localhost:5000
```

### Access from Your Phone (Same Wi-Fi Network)

1. **Find your local IP address**:
   - **Windows**: Open Command Prompt and run `ipconfig`
   - **macOS**: Open Terminal and run `ifconfig` or check System Settings > Network
   - **Linux**: Open Terminal and run `ip addr` or `ifconfig`

2. **On your phone**, connect to the same Wi-Fi network as your computer

3. **Open your phone's browser** and navigate to:
   ```
   http://YOUR_IP_ADDRESS:5000
   ```
   Replace `YOUR_IP_ADDRESS` with your computer's local IP (e.g., `http://192.168.1.100:5000`)

## Usage

1. **Select an exercise** from the dropdown (Squat, Shoulder Raise, or Leg Lift)
2. **Set your target rep count**
3. **Click "Start Session"**
4. **Stand in front of the camera** with your full body visible
5. **Perform the exercise** - the app will count reps and provide feedback
6. **Click "End Session"** when done to view your report
7. **Download the report** as JSON or PDF to share with your physiotherapist

## Adding a New Exercise

To add a new exercise, you only need to edit `config/exercise_templates.yaml`:

```yaml
your_exercise:
  display_name: "Your Exercise"
  description: "Brief description"
  left_joints: [11, 13, 15]  # MediaPipe landmark indices
  right_joints: [12, 14, 16]
  up_angle_threshold: 170
  down_angle_threshold: 90
  hysteresis: 5
  asymmetry_threshold: 10
  default_target_reps: 12
```

Then create a new Python file in `exercises/` that inherits from `BaseExercise` and implements:
- `calculate_angles(landmarks)` - Returns (left_angle, right_angle)
- `check_form(landmarks)` - Returns list of warning strings

See `squat.py`, `shoulder_raise.py`, or `leg_lift.py` for examples.

## Biomechanical Notes

### Squat
- **Hip-knee-ankle angle** measures knee flexion (squat depth)
- **180° = standing**, smaller angles = deeper squat
- **Torso lean** indicates core strength and form
- **Asymmetry** suggests leg strength imbalance or compensation

### Shoulder Raise
- **Shoulder-elbow-wrist angle** measures arm elevation
- **Asymmetry** can indicate shoulder impingement or weakness
- Both arms should move symmetrically

### Leg Lift
- **Shoulder-hip-knee angle** measures hip flexion
- **Knee should stay straight** (near 180°) during the lift
- **Asymmetry** indicates core weakness or hip flexor imbalance

## Troubleshooting

### Camera not working
- Ensure no other application is using the webcam
- Check camera permissions in your OS settings
- Try a different USB port if using an external camera

### "Please stand in frame" message
- Step back so your full body is visible
- Ensure good lighting (avoid backlighting)
- Position camera at waist height or higher

### Voice feedback not working
- Check system audio settings
- On Windows, pyttsx3 uses the default SAPI voice
- Voice feedback can be toggled off in the UI

### PDF generation fails
- Install GTK+ libraries (Linux): `sudo apt-get install libgirepository1.0-dev`
- Or download the JSON report instead

## Running Tests

Run the unit tests for angle utilities:

```bash
pytest tests/test_angle_utils.py -v
```

With coverage:

```bash
pytest tests/test_angle_utils.py --cov=angle_utils --cov-report=html
```

## License

This project is provided as-is for educational and personal use. Please consult with healthcare professionals for medical advice.

## Contributing

To contribute:
1. Follow the existing code style
2. Add tests for new features
3. Update this README with any new functionality
4. Ensure all tests pass before submitting

## Support

For issues or questions, please consult your physiotherapist or healthcare provider regarding exercise technique and form.
