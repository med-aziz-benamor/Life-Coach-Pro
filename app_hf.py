"""
Hugging Face Spaces Entry Point
This file is required for deployment on Hugging Face Spaces
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Import the Flask app
from api.app import app

if __name__ == "__main__":
    # Hugging Face Spaces runs on port 7860
    app.run(host="0.0.0.0", port=7860, debug=False)
