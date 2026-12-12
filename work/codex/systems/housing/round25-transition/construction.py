"""Opt-in personal construction for the isolated combined estate. Host-only observations."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

from combined_estate import EstateWorld
from personal_purchase import _catalogue, _valid_plot


@dataclass(frozen=True)
class Site:
    actor: str
    plot: tuple
    placard: int
    territory: int
    confirmed: bool = False


@dataclass(frozen=True)
class Design:
    item: int
    preset: int
    district: int
    size: str
    interior: int


@lru_cache(maxsize=1)
def _permits():
    return {r[0]:Design(*r) for r in json.loads(Path(__file__).with_name("permit_map.json").read_bytes())}


def compatible(plot,item,*,enabled=False):
    """A static match alone grants neither access nor ownership."""
    if enabled is not True or not _valid_plot(plot) or type(item) is not int:
        return None
    land=_catalogue().get(plot[1:])
    design=_permits().get(item)
    if land and design and (land[0],land[2])==(design.district,design.size):
        return design
    return None


class ConstructionWorld(EstateWorld):
    def __init__(self,*args,construction_enabled=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.construction_enabled=construction_enabled
        self.buildings={}

    def _allow(self,actor,plot,action):
        self._require(self.enabled is True and self.construction_enabled is True
                      and type(actor) is str and actor.strip() and _valid_plot(plot))
        entry=_catalogue().get(plot[1:])
        self._require(entry and self.store.kinds.get(plot)==entry[2]
                      and self.lottery.owners.get(plot)==("personal",actor))
        estate=super()._allow(actor,plot,action)
        self._require(estate.plot==plot)
        if action not in ("travel","build"):
            self._existing(plot,estate)
        return estate

    def _existing(self,plot,estate):
        lockup=self.buildings.get(plot)
        self._require(lockup and lockup[0] is estate and lockup[1]==estate.owner)
        return lockup[2]

    def _observe(self,actor,plot,site,expected):
        self._require(type(site) is Site and site.confirmed is True and type(site.actor) is str
                      and site.actor==actor and _valid_plot(site.plot) and site.plot==plot
                      and type(site.placard) is int and site.placard==_catalogue()[plot[1:]][1]
                      and type(site.territory) is int and site.territory==expected)

    def build(self,actor,plot,item,preset,*,site=None,approved=False):
        with self.lottery.lock:
            estate=self._allow(actor,plot,"build")
            self._require(approved is True and plot not in self.buildings
                          and self.positions.get(actor)==(plot,"yard"))
            design=compatible(plot,item,enabled=self.construction_enabled)
            self._require(design and type(preset) is int and design.preset==preset)
            self._observe(actor,plot,site,design.district)
            bag=self.inventories.get(actor)
            self._require(type(bag) is dict and type(bag.get(item)) is int and bag[item]>0)
            # Keep one certificate attached to this title. No demolition or resale operation.
            bag[item]-=1
            self.buildings[plot]=(estate,estate.owner,design)
            return design

    def travel(self,actor,plot,destination,*,site=None):
        """Apply only an already confirmed host arrival at the destination."""
        with self.lottery.lock:
            estate=self._allow(actor,plot,"travel")
            self._require(destination in ("inside","yard","outside"))
            zone=_catalogue()[plot[1:]][0]
            if destination=="inside":
                zone=self._existing(plot,estate).interior
            self._observe(actor,plot,site,zone)
            return super().travel(actor,plot,destination)
