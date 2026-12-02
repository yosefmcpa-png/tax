#!/usr/bin/env python3
"""תאימות לאחור: בונה חבילת לקוח. כל הלוגיקה ב-build_release.py (גרסה סופית מלאה + רישיון + סימון)."""
import subprocess
import sys
from pathlib import Path

subprocess.run([sys.executable, str(Path(__file__).with_name("build_release.py")), "--customer", *sys.argv[1:]], check=True)
