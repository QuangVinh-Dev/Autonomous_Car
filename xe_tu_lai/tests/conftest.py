"""Cấu hình sys.path cho pytest để import trực tiếp các module trong xe_tu_lai."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
