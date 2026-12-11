extends "NativeTimelineVisual.gd"

const ACTIONS={97:"heavy_shot",98:"straight_shot",100:"venomous_bite",101:"raging_strikes",110:"bloodletter"}

func prepare(data: Dictionary,id: int,target: bool,quad: QuadMesh) -> bool:
    var action: Dictionary=data.get("actions",{}).get(str(id),{})
    if action.is_empty(): return false
    phase="impact" if target else "release"
    element=ACTIONS[id]
    return prepare_calls(data,data.timelines[action.release],target,quad,id==110)
