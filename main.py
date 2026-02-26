"""
Local Desktop Assistant
Run this to start the application.

Usage:
    python main.py
"""

import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(__file__))

from frontend.app import main

if __name__ == "__main__":
    main()
