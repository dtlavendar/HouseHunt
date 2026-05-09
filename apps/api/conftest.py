import sys
from pathlib import Path

# Ensure the API root (containing `main.py` and `app/`) is on sys.path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
