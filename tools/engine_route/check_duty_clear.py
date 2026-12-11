"""Play a full ordinary Toto-Rak study from the town counter through the leave dialog."""
from pathlib import Path
from check_story_play import run_client_check

if __name__=="__main__":
    run_client_check("duty-clear",Path(__file__).with_suffix(".gd").resolve(),__doc__)
