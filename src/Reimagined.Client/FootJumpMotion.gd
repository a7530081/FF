extends RefCounted

const NativeJump = preload("NativeJump.gd")

static func sync(node: Node3D, jump: Variant) -> void:
    if not jump is Dictionary:
        if node.has_meta("jump_arc"): node.remove_meta("jump_arc")
        NativeJump.set_phase(node,"")
        return
    var previous: Dictionary=node.get_meta("jump_arc",{})
    if previous.is_empty() or int(previous.startTick)!=int(jump.startTick):
        var arc: Dictionary=jump.duplicate()
        arc.clock=Time.get_ticks_msec()-float(jump.elapsedTicks)*1000.0/60.0
        node.set_meta("jump_arc",arc)

static func ground_position(node: Node3D) -> Vector3:
    return node.position-Vector3.UP*float(node.get_meta("drawn_jump_height",0.0))

static func airborne(node: Node3D) -> bool:
    var arc: Dictionary=node.get_meta("jump_arc",{})
    return not arc.is_empty() and (Time.get_ticks_msec()-float(arc.clock))*0.06<float(arc.airTicks)

static func place(node: Node3D, ground: Vector3, moving: bool) -> String:
    var arc: Dictionary=node.get_meta("jump_arc",{})
    var height:=0.0
    var phase:=""
    var phase_seconds:=0.0
    if not arc.is_empty():
        var elapsed:=maxf(0.0,(Time.get_ticks_msec()-float(arc.clock))*0.06)
        var progress:=minf(1,elapsed/float(arc.airTicks))
        height=4.0*float(arc.peak)*progress*(1.0-progress)
        if elapsed<float(arc.startTicks):
            phase="jump_start"
            phase_seconds=elapsed/60.0
        elif elapsed<float(arc.airTicks):
            phase="jump_loop"
            phase_seconds=(elapsed-float(arc.startTicks))/60.0
        elif elapsed<float(arc.airTicks)+float(arc.landingTicks):
            phase="jump_land"
            phase_seconds=(elapsed-float(arc.airTicks))/60.0
    node.set_meta("drawn_jump_height",height)
    node.position=ground+Vector3.UP*height
    NativeJump.set_phase(node,phase,moving,phase_seconds)
    return phase
