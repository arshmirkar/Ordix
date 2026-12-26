import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.server import start_ui

if __name__ == "__main__":
    start_ui()