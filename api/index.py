"""
Vercel serverless entry point for PhysioTrack Flask app.
"""
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app

# Vercel requires WSGI app
app = app.wsgi_app

if __name__ == '__main__':
    app.run()
