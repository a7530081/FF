"""Personal yard appointments only. All inputs come from a trusted host under one estate lock."""
from dataclasses import dataclass,replace
from math import isfinite
from construction import ConstructionWorld
from retainers import Retainer

PERMIT=8837
LIMITS={"small":1,"medium":2,"large":3}
POSES={0:783,1:784,2:855,3:1013,4:1072,5:808}


@dataclass(frozen=True)
class Post:
    plot: tuple
    token: str
    retainer: int
    pose: int
    position: tuple


def slot(token):
    return ("yard-permit",token)


class YardWorld(ConstructionWorld):
    def __init__(self,*args,roster,authorize_yard,staff_enabled=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.roster=roster
        self.authorize_yard=authorize_yard
        self.staff_enabled=staff_enabled
        self.posts={}

    def place(self,actor,plot,token,item,position):
        # Route used certificates through the combined operation, never into furniture storage.
        self._require(item!=PERMIT)
        return super().place(actor,plot,token,item,position)

    def _permit(self,actor,plot,token,retainer,action,confirmed):
        self._require(self.staff_enabled is True and confirmed is True
                      and type(token) is str and token.strip() and type(retainer) is int and retainer>0
                      and self.positions.get(actor)==(plot,"yard") and callable(self.authorize_yard)
                      and self.authorize_yard(actor,plot,token,retainer,action) is True)

    def _member(self,actor,rid):
        self._require(type(rid) is int and rid>0)
        member=self.roster.get(rid)
        self._require(type(member) is Retainer and member.enabled is True and member.owner==actor
                      and sum(r is member for r in self.roster.values())==1)
        member.authorize(actor)

    def _station(self,actor,estate,token,rid,pose):
        self._member(actor,rid)
        self._require(type(pose) is int and pose in POSES)
        key=slot(token)
        # The older service records estate.owner, not the character id.
        self.service.station_retainer(estate.owner,estate.plot,key,{key},rid,{rid:estate.owner},pose,POSES)

    def assign(self,actor,plot,token,rid,pose,position,*,confirmed=False):
        with self.lottery.lock,self._at(actor,plot,"yard-staff") as estate:
            self._permit(actor,plot,token,rid,"assign",confirmed)
            count=sum(1 for (parcel,_),entry in self.service.attendants.items()
                      if parcel==plot and type(entry) is tuple and entry[:1]==("retainer",))
            self._require(count<LIMITS[self.store.kinds[plot]] and (plot,token) not in self.posts
                          and (plot,token) not in self.used_tokens and token not in estate.furnishings)
            bag=self.inventories.get(actor)
            self._require(type(bag) is dict and type(bag.get(PERMIT)) is int and bag[PERMIT]>0
                          and type(position) is tuple and len(position)==4
                          and all(type(v) in (float,int) and isfinite(v) for v in position))
            self._station(actor,estate,token,rid,pose)
            try:
                super().place(actor,plot,token,PERMIT,position)
            except Exception:
                del self.service.attendants[plot,slot(token)]
                raise
            # Convert the placed permit into a staffed location, not a withdrawable item.
            del estate.furnishings[token]
            post=Post(plot,token,rid,pose,position)
            self.posts[plot,token]=(estate,post)
            return post

    def _current(self,actor,estate,post,action,confirmed):
        self._require(type(post) is Post and post.plot==estate.plot)
        current=self.posts.get((estate.plot,post.token))
        self._require(current and current[0] is estate and current[1] is post
                      and self.service.attendants.get((estate.plot,slot(post.token)))==
                          ("retainer",post.retainer,post.pose))
        self._permit(actor,estate.plot,post.token,post.retainer,action,confirmed)

    def change(self,actor,plot,post,rid,pose,*,confirmed=False):
        with self.lottery.lock,self._at(actor,plot,"yard-staff") as estate:
            self._require(type(post) is Post and type(rid) is int and rid>0
                          and type(pose) is int and pose in POSES)
            action="replace" if rid!=post.retainer else "pose"
            self._current(actor,estate,post,action,confirmed)
            self._member(actor,post.retainer)
            if action=="replace":
                self._permit(actor,plot,post.token,rid,"replacement",confirmed)
            else:
                self._require(pose!=post.pose)
            key=(plot,slot(post.token))
            old=self.service.attendants.pop(key)
            try:
                self._station(actor,estate,post.token,rid,pose)
            except Exception:
                self.service.attendants[key]=old
                raise
            updated=replace(post,retainer=rid,pose=pose)
            self.posts[plot,post.token]=(estate,updated)
            return updated

    def remove(self,actor,plot,post,*,confirmed=False):
        with self.lottery.lock,self._at(actor,plot,"yard-staff") as estate:
            self._current(actor,estate,post,"remove",confirmed)
            # A former employee remains until the host explicitly authorizes removal.
            self.service.dismiss_retainer(estate.owner,plot,slot(post.token),post.retainer)
            del self.posts[plot,post.token]
