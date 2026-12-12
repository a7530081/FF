"""Read the temporary C# replay's actual accepted quest entry and trace the installed front predicates."""
from pathlib import Path
import sys
from verify import core,availability
if __name__=="__main__":
    pair=core.read(Path(sys.argv[1]))
    q=next(q for q in pair["quests"] if q["questId"]==67747)
    observed=core.read(Path("observed.json"))
    status=availability(q,observed)
    core.write(Path("front.json"),status)
    core.write(Path("conditional.json"),status["confirmedConditionalRequest"])
