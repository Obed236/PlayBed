'''Run both reviewed browser suites from the repository root.'''
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
for script in ('col_azur_browser.py', 'ligne_de_brume_browser.py'):
    subprocess.run([sys.executable, str(ROOT / 'tests' / script)], check=True, cwd=ROOT)
