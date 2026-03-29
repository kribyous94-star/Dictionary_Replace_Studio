"""
Dictionary Replace Studio — entry point.

Run with:
    python main.py
"""
import sys
from pathlib import Path

# Ensure the package root is on the Python path so sibling imports work
# regardless of how the script is invoked.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import run

if __name__ == "__main__":
    sys.exit(run())
