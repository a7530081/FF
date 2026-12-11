"""Verify the healing-threat ledger and target HUD during a four-owner field encounter."""
from pathlib import Path
from check_story_play import run_client_check


if __name__ == "__main__":
    run_client_check("cure-enmity", Path(__file__).with_name("check_healing_enmity.gd").resolve(), __doc__)
