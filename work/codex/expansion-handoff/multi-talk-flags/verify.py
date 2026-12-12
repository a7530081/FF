"""Regenerate the candidate and exercise both callback branches."""
import json
from pathlib import Path
import shutil
import audit
import driver

BASE="aa8154422d3153aa1efc7771f4969ff55baefb31"
HERE=Path(__file__).resolve().parent


def main():
    data=audit.check()
    assert data==json.loads((HERE/"evidence.json").read_bytes())
    rows=[]
    for p in data["rows"]:
        assert p["condition"]
        v=str(p["acceptChecksBit"]).lower()
        e=json.dumps(p["effect"])
        rows.append(f'        [({p["quest"]},{p["seq"]},{p["npc"]})] = new("{p["counter"]}",{p["bit"]},{v},{e}),')
    file=driver.patch(HERE,"flags.patch","TalkPredicate.cs.in",rows)
    result=driver.replay(HERE,BASE,[file],lambda tree:shutil.copyfile(HERE/"evidence.json",tree/"evidence.json"))
    (HERE/"verified.json").write_text(json.dumps(dict(base=BASE,live=False,registered=False,replay=result),indent=2)+"\n",
                                      encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
