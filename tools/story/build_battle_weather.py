"""Resolve each story area’s default local weather, fog and sun at noon."""
import argparse
from functools import lru_cache
from pathlib import Path
import json
import re
import sys

from build_battles import PROJECT,checked_asset,digest,entries,extract,write
sys.path.insert(0,str(PROJECT/"tools/engine_route"))
sys.path.insert(0,str(PROJECT/"tools/job_audit"))
from build_job_trials import fields,read_sheet
from town_daylight import inspect,noon_record


def build(install, job_maps=False):
    list_path="evidence/jobs/promotion-trials.json" if job_maps else "config/story/battles.json"
    trials=json.loads((PROJECT/list_path).read_text("utf-8"))["trials"]
    sheets=install/"素材提取/named_tables/exd"
    territories=read_sheet(sheets,"TerritoryType",row_ids={t["territoryId"] for t in trials})
    weights=read_sheet(sheets,"WeatherRate")
    weather_col=next(c for c in territories.columns if c["sourceColumn"]==12)
    assert (weather_col["offset"],weather_col["type"])==(50,3)

    @lru_cache(maxsize=None)
    def index(file):
        return dict(entries(file))

    def asset(native,bank,pack):
        for file in (install/"game/sqpack"/bank).glob(pack+"*.index2"):
            ptr=checked_asset(index(file),native)
            if ptr is None:
                continue
            dat=file.with_name(file.name.split(".")[0]+f".win32.dat{(ptr&14)>>1}")
            with dat.open("rb") as f:
                return extract(f,(ptr & ~15)*8)[0]
        raise FileNotFoundError(native)

    result={}
    for trial in trials:
        key=str(trial["questId"])
        weather_rate=fields(territories,trial["territoryId"])[12]
        options=fields(weights,weather_rate)
        weather=[options[j] for j in range(0,16,2) if options[j+1]==100]
        if job_maps:
            totals={}
            for j in range(0,16,2):
                if options[j+1]:
                    totals[options[j]]=totals.get(options[j],0)+options[j+1]
            weather=[min(totals,key=lambda wid:(-totals[wid],wid))]
        if len(weather)!=1:
            raise ValueError(f"Expected one native weather with 100 percent probability for Quest/{key}")
        level=trial["territoryBg"]+".lvb"
        binary=asset(level,level.split("/")[1],"02")
        paths=re.findall(rb'bgcommon/env/global/[a-z0-9_/]+\.envb\x00',binary)
        if len(paths)!=1: raise ValueError(f"Expected one global environment for {level}")
        env=paths[0][:-1].decode("ascii")
        native=asset(env,"ffxiv","01")
        cache="job-trials" if job_maps else "story-battles"
        file=PROJECT/"state/conversion-cache"/cache/key/"environment/native.envb"
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(native)
        section=next(s for s in inspect(file)["sections"] if s["owner_id"]==weather[0])
        timelines={t["kind"]:t["frames"] for t in section["timelines"]}
        result[key]={"level":level,"levelSha256":digest(binary),"environment":env,"environmentSha256":digest(native),
            "territory":trial["territoryId"],"weatherRate":weather_rate,"owner":weather[0],"time_seconds":43200,
            "fog":noon_record(timelines,13),"sun":noon_record(timelines,0)}
        if job_maps:
            result[key]["weatherWeights"]=totals
    target="config/jobs/trial-weather.json" if job_maps else "config/story/battle-weather.json"
    write(PROJECT/target,result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install",type=Path,default=Path("D:/Download/FINAL FANTASY XIV TC"))
    parser.add_argument("--job-maps",action="store_true")
    args=parser.parse_args()
    build(args.install,args.job_maps)
