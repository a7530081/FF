import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "tools/store"))
from exdio import EXD, Exh, load_page, read_col


def records(sheet, indices, keys=None):
    h = Exh(sheet)
    result = {}
    for start, _ in h.pages:
        for key, _, _, count, body in load_page(sheet,start)[3]:
            if keys is not None and key not in keys:
                continue
            if h.variant != 1 or count != 1:
                raise ValueError(sheet)
            result[key] = [read_col(h,body,i) for i in indices]
    return result


def build():
    header = Exh("TripleTriadCardResident")
    if header.cols[1:5] != [(3,18),(3,19),(3,20),(3,21)]:
        raise ValueError("Card side layout changed")
    sides = records("TripleTriadCardResident",[1,2,3,4])
    names = records("TripleTriadCard",[0])
    cards = {k: {"name": names[k][0], "sides": v} for k,v in sides.items()
             if k and names[k][0] and all(1<=n<=10 for n in v)}
    addon_ids = {9112,12420} | set(range(9980,9997))
    texts = records("GoldSaucerTextData",[0],{131,132,133})
    rules = records("TripleTriadRule",[0,1])
    games = records("Addon",[0],addon_ids)
    data = {"cards": cards,"rules":rules,"games":games,"lotteryText":texts}
    data["basicGuide"] = records("custom/002/CmnGscTripleTriadGuide_00238",[1],set(range(41,49)))
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out/"catalog.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
    print(json.dumps({"headerRows":header.rows,"usableCards":len(cards),"sidesOrder":["top","bottom","left","right"],
                      "basicGuideRows": sorted(data["basicGuide"]), "firstCards": list(cards.items())[:2],"ruleRows":len(rules),"gameLabels":games,
                      "headers":{s:hashlib.sha256((EXD/(s+".exh")).read_bytes()).hexdigest()
                                 for s in ("TripleTriadCardResident","GoldSaucerTextData","TripleTriadRule")}},
                     ensure_ascii=False,indent=2))


if __name__=="__main__":
    build()
