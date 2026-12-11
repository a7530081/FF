"""Capture the target and target-of-target HUD during a two-owner field horde."""
from pathlib import Path
from check_story_play import run_client_check

if __name__=="__main__":
    run_client_check("target-hud",Path(__file__).with_name("check_target_hud.gd").resolve(),__doc__)
