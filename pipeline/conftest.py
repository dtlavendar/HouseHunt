import sys
from pathlib import Path

# Ensure the repo root is on sys.path so `pipeline.*` imports resolve.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
