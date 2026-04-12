import sys
import os

# Add src to sys.path so we can import jarvis
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from jarvis.main import start

if __name__ == "__main__":
    start()
