"""Exercise the player HUD against a disposable authority with two independent owners."""
from pathlib import Path
from check_story_play import run_client_check

if __name__ == "__main__":
    run_client_check("auto-hud", Path(__file__).with_name("check_combat_controls.gd").resolve(), __doc__)
