import subprocess
from pathlib import Path


def test_synthetic_keyboard_events():
    subprocess.run(["node", "--test", str(Path(__file__).with_suffix(".mjs"))], check=True)
