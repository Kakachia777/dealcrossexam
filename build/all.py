"""Write the files of all five companies: python3 build/all.py"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
running = [subprocess.Popen([sys.executable, str(HERE / f"{name}.py")]) for name in sys.argv[1:] or ("valves", "software", "food", "contractor", "haulage")]
sys.exit(max(p.wait() for p in running))
