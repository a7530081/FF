"""Single host-side display entry. The optional choice and specialized fixed conditions are independent."""
from contextlib import contextmanager
from dataclasses import dataclass
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE=Path(__file__).resolve().parent
HAND=HERE.parent


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    old=sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode=True
        spec.loader.exec_module(m)
    finally:
        sys.dont_write_bytecode=old
    return m


@dataclass(frozen=True)
class Context:
    character: str
    quest: int
    sex: int | None = None
    flags: int | None = None
    job: int | None = None
    tribe: int | None = None
    rank: int | None = None


class Book:
    def __init__(self,data,simple,conditions,job,rank):
        self.rows={int(k):r for k,r in data["quests"].items()}
        self.names={int(k):v for k,v in data["additionalNames"].items()}
        self.simple=simple
        self.conditions=conditions
        self.conditional=conditions.load_catalog(HAND/"conditional-item-preview/catalog.json")
        self.job,self.rank=job,rank

    def item(self,slot,i,count,hq=False,stain=0):
        return dict(slot=slot,itemId=i,name=self.names[i],count=count,hq=hq,stain=stain)

    def preview(self,character,quest,context,*,enabled=False,selected_slot=None):
        if (enabled is not True or not isinstance(character,str) or not character.strip() or type(quest) is not int
                or not isinstance(context,Context) or context.character!=character or type(context.quest) is not int
                or context.quest!=quest or quest not in self.rows):
            return None
        r=self.rows[quest]
        # Known valid slots can still be shown when another raw slot has contradictory metadata.
        valid={quest:dict(fixed=r["fixed"],optional=r["optional"],open=[])}
        output=self.simple.preview(valid,quest,enabled=True,selected_slot=selected_slot)
        output.update(type=r["type"],status="fixed-display",required=[],contextSlot=None,
                      open=[{**problem,"raw":list(problem["raw"])} for problem in r["open"]])
        typ=r["type"]
        if typ in (3,5):
            ctx=self.conditions.Context(character,quest,context.sex,context.flags)
            part=self.conditions.preview(self.conditional,character,quest,ctx,enabled=True)
            output["fixed"]=[dict(slot=v["slot"],itemId=v["item_id"],name=v["name"],count=v["count"],
                                  hq=v["hq"],stain=v["stain"]) for v in part["display"]]
            output.update(status=part["status"],contextSlot=part["contextSlot"])
        elif typ==6:
            part=self.job.preview(quest,context.job,enabled=True)
            if part is None:output["status"]="OPEN-job"
            else:
                output.update(status="job-display",fixed=[self.item(*v) for v in part["items"]],
                              required=[self.item(*v) for v in part["required"]])
        elif typ==7:
            current=self.rank.CurrentRank(character,context.tribe,context.rank)
            part=self.rank.preview(character,quest,current,enabled=True)
            if part is None:output["status"]="OPEN-rank"
            else:
                output.update(status="rank-display",fixed=[self.item(0,part.item_id,part.count,part.high_quality,part.stain)])
        return output


@contextmanager
def open_catalog(path=HERE/"catalog.json"):
    data=json.loads(Path(path).read_bytes())
    with TemporaryDirectory(dir=HERE) as tmp:
        tree=Path(tmp)
        for rel in ("class-reward-preview/preview.patch","beast-rank-rewards/preview.patch"):
            subprocess.run(["git","apply","--no-index",str(HAND/rel)],cwd=tree,check=True,
                           env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        simple=module("full_named_simple",HAND/"quest-reward-items/quote.py")
        cond=module("full_named_conditional",HAND/"conditional-item-preview/preview.py")
        job=module("full_named_job",tree/"tools/quest-class-reward-preview/rule.py")
        rank=module("full_named_rank",tree/"beast_rank_rewards.py")
        yield Book(data,simple,cond,job,rank)

