"""Offline trace of tutorial objectives; the host attests actual movement, combat and verdicts."""
# (instruction, host event, companion species if specified, selection, destination)
STEPS = (
    (2584, "hotbar-select", None, "one", None),
    (2585, "camera-moved", None, None, None),
    (2586, "summoned", None, "one", "own-gate-a"),
    (2587, "consecutive-summons-queue-viewed", None, None, None),
    (2588, "selected-moved", 3, "one", "yellow-circle"),
    (2589, "selected-moved", 3, "all", "yellow-circle"),
    (2590, "enemy-defeated", 3, "some", "enemy"),
    (2591, "enemy-defeated-defending", 3, "some", "own-core-b"),
    (2592, "enemy-defeated", 3, "some", ("enemy-companion", 5)),
    (2593, "special-defeated-enemy", 3, "one", ("enemy-companion", 5)),
    (2594, "returned-to-gate", 3, "all", "own-gate-b"),
    (2595, "set-move-target", 3, "all", "other-own-gate"),
    (2596, "moved-to-attack", 3, "all", "enemy-core-b"),
    (2597, "attacked", None, None, "enemy-core-b"),
    (2598, "attacked-and-hp-decreased", 2, "some", "enemy-core-b"),
    (2599, "destroyed", 1, "some", "enemy-shield"),
    (2600, "destroyed", None, None, "enemy-core-b"),
)

class Tutorial:
    def __init__(self, facilities, *, cfc, own_side, gate_a, gate_b, enabled=False):
        if not enabled or cfc!=552 or type(own_side) is not int or own_side not in (-1,1):
            raise ValueError("unavailable tutorial")
        own=[f for f in facilities if f["position"][2]*own_side>0]
        enemy=[f for f in facilities if f["position"][2]*own_side<0]
        def pick(group,name,central=False):
            rows=[f["instance"] for f in group if f["name"]==name and
                  (not central or abs(f["position"][0])<0.01)]
            if len(rows)!=1:
                raise ValueError("expected unique fixture")
            return rows[0]
        gates={f["instance"] for f in own if f["name"]=="萌寵之門"}
        if len(gates)!=3 or gate_a not in gates or gate_b not in gates or gate_a==gate_b:
            raise ValueError("host must identify distinct gates")
        self.locations={"own-gate-a":{gate_a},"own-gate-b":{gate_b},"other-own-gate":gates-{gate_b},
                        "own-core-b":{pick(own,"奧秘核石",True)},"enemy-core-b":{pick(enemy,"奧秘核石",True)},
                        "enemy-shield":{pick(enemy,"防禦盾")}}
        self.index=0
        self.verdict=None

    def record(self, row, event, *, roster=None, selected=(), target=None):
        if self.index==len(STEPS):
            raise ValueError("tutorial trace complete")
        expected, action, species, quantity, destination=STEPS[self.index]
        if row!=expected or event!=action:
            raise ValueError("wrong instruction or event")
        targets=self.locations.get(destination,{destination})
        if target not in targets:
            raise ValueError("wrong objective target")
        # At 2584 the host supplies the available hotbar. Later it supplies this side's current units.
        units={} if roster is None else roster
        selected=tuple(selected)
        eligible={key for key,kind in units.items() if species is None or kind==species}
        chosen=set(selected)
        if len(chosen)!=len(selected) or chosen-eligible or (quantity is None and chosen):
            raise ValueError("invalid unit selection")
        if quantity=="one" and len(chosen)!=1 or quantity=="some" and not chosen:
            raise ValueError("incorrect selection count")
        if quantity=="all" and (not eligible or chosen!=eligible):
            raise ValueError("all matching units required")
        self.index+=1

    def finish(self, *, host_confirmed_clear=False):
        if self.index!=len(STEPS) or host_confirmed_clear is not True:
            raise ValueError("host-confirmed tutorial completion required")
        self.verdict="tutorial-cleared"
        return {"cfc":552,"stage":1,"verdict":self.verdict,"reward":None,"returnTerritory":None}
