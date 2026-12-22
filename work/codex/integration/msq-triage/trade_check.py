"""Independently validate the source trade receipt against TC objectives and trade hooks."""
from paired import ROOT, msq_batch
import json


def verify_trades(receipt):
    source = (ROOT / "src/Reimagined.Runs/ChapterTrade.cs").read_text(encoding="utf-8-sig")
    results = receipt["results"]
    if len(results) != 5 or {r["id"] for r in results} != {70443, 69307, 70476, 68041, 68045}:
        raise ValueError("incomplete trade receipt")
    for result in results:
        q = result["id"]
        ctx = msq_batch.context(ROOT, q)
        item, = ctx["story"]["itemsUsed"]
        delivery, = [s for s in ctx["definition"]["steps"] if s["type"] == "deliver-item"]
        recipient, = delivery["targetEnpc"]
        zone = recipient["territoryId"]
        pickup, = [s for s in ctx["definition"]["steps"] if s["seq"] == delivery["seq"] - 1]
        quantity = pickup["todos"][0]["qty"]
        hooks = ctx["raw"]["hooks"]["getNpcTradeItemInfo"]["steps"]
        trade, = [h for h in hooks if h["method"] == "return" and h["args"]]
        if not (item["eventItemId"] == result["item"] and quantity == result["qty"]
                and f"1={item['instruction']}, 2={quantity}," in trade["args"][0]["expr"]
                and f"p2 == SEQ_{delivery['seq']} and" in trade["condition"]
                and result["remaining"] == 0 and result["paid"] and result["replayDenied"]
                and result["denied"] >= 5 * (quantity + 1)):
            raise ValueError(f"trade mismatch {q}")
        layout = ROOT / f"data/original-client/npcs/{zone}.json"
        objects = json.loads(layout.read_bytes())["eobjs"]
        targets = {v["eobjId"] for v in pickup["targetEobj"]}
        if len(targets) != quantity:
            raise ValueError(f"wrong number of distinct items {q}")
        for actor in targets:
            point, = [v for v in objects if v["eobjBaseId"] == actor]
            xyz = ",".join(str(x)+"f" for x in point["position"])
            key = f"({q},{actor}) => new({point['instanceId']},new({xyz}))"
            if source.count(key) != 1:
                raise ValueError(f"stale placement {q}/{actor}")
