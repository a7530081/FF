"""Exercise single-member and mixed-party lists from the regular Godot client and Release authority."""
from pathlib import Path
from check_story_play import run_client_check

if __name__=="__main__":
    run_client_check("party-list",Path(__file__).with_suffix(".gd").resolve(),__doc__)
