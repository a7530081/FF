"""Exercise field and encounter focus selection against a temporary local game."""
from pathlib import Path
from check_story_play import run_client_check

if __name__ == "__main__":
    run_client_check("focus-target", Path(__file__).with_suffix(".gd").resolve(), __doc__)
