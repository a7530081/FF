"""Click the TC creator's face/hair tiles and confirm the selected appearance in town."""
from pathlib import Path
import sys

from check_story_play import run_client_check

if __name__ == "__main__":
    if "--render" not in sys.argv:
        sys.argv.append("--render")
    run_client_check("creator-panel", Path(__file__).with_suffix(".gd").resolve(), __doc__)
