"""Exercise the Central Shroud spear practice and the native personal Bind icon."""
from pathlib import Path
from check_story_play import run_client_check


if __name__ == "__main__":
    run_client_check("player-bind", Path(__file__).with_suffix(".gd").resolve(), __doc__)
