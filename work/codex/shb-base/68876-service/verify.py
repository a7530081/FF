from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"68876-service"))
import objectives


def route():
    return objectives.route(68876)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    objectives.run(HERE,route(),"be7db02")
