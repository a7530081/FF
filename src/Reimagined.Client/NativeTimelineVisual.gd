extends "NativeSkillVisual.gd"

var first_frame:=INF
var flight_goal: Node3D
var flight_goal_point: Vector3
var flight_goal_offset := Vector3.ZERO
var held := false                  # a cast effect that stays until its cast ends
var skipped: Array = []            # source particles this renderer cannot draw, with the reason
var anchor_fallbacks: Array = []   # ByName bind points that did not resolve on this actor
const PARTICLE_TYPES = ["Parameter","Powder","Windmill","Line","Laser","Model","Polyline","Reserve0","Quad","Polygon","Decal","DecalRing","Disc","LightModel","ModelSkin","Dissolve"]
const MAX_REPEATS = 6
const DRAW_MAPLESS_MODELS = false
const Shapes = preload("NativeParticleShapes.gd")
var shape_counts: Dictionary = {}  # particle type name -> layers built through NativeParticleShapes

# Shape layers that never produced geometry while this cue lived (for example a trail whose bind point never moved).
func idle_shapes() -> Array:
    var out=[]
    for layer in layers:
        if layer.has("shape") and not layer.get("drawn",false) and layer.get("seen",false):
            out.append({"path":layer.path,"type":PARTICLE_TYPES[int(layer.shape)]})
    return out
static var windmill_textures: Dictionary={}
static var shaders: Dictionary={}

static func _material(source: Dictionary,layer: Dictionary,data: Dictionary,billboard: bool) -> ShaderMaterial:
    var blend=int(source.blend)
    if not shaders.has(blend):
        var shader=preload("NativeTimelineLayer.gdshader")
        if blend in [2,3,4]:
            shader=shader.duplicate()
            shader.code=shader.code.replace("blend_mix","blend_sub" if blend==3 else "blend_add")
        shaders[blend]=shader
    var mat=ShaderMaterial.new()
    mat.shader=shaders[blend]
    mat.set_shader_parameter("billboard",billboard)
    # The second map of a shared-library effect is decoded on demand, like the first.
    var second: Texture2D=texture_of(data,str(source.channels[1].map)) if source.channels.size()>1 else null
    mat.set_shader_parameter("dual",second!=null)
    for i in source.channels.size():
        var ch: Dictionary=source.channels[i]
        if i==1 and second==null: break
        mat.set_shader_parameter("first" if i==0 else "second",layer.mat.albedo_texture if i==0 else second)
        mat.set_shader_parameter("primary_mask" if i==0 else "secondary_mask",ch.colorToAlpha)
        mat.set_shader_parameter("border_a" if i==0 else "border_b",Vector2i(ch.border[0],ch.border[1]))
        if i==1:mat.set_shader_parameter("color_alpha_op",Vector2i(ch.colorOp,ch.alphaOp))
    return mat

static func _uv(stage: Dictionary,frame: float) -> Vector4:
    var size=_uv_pair(stage.get("Scl",{}),frame,1)
    var pan=_uv_pair(stage.get("Scr",{}),frame,0)
    return Vector4(size.x,size.y,pan.x,pan.y)

static func _uv_pair(curve: Dictionary,frame: float,fallback: float) -> Vector2:
    var axes: Dictionary=curve.get("components",{})
    var result=Vector2(_channel(axes.get("X",{}).get("keys",[]),frame,2,fallback),
        _channel(axes.get("Y",{}).get("keys",[]),frame,2,fallback))
    match int(curve.get("axisConnect",0)):
        1:result.y=result.x
        2:result.x=result.y
    return result

# A windmill repeats the source tile around its pivot. With the default UV
# layout each vane turns a quarter revolution. Mirror reflects adjacent vanes.
static func _windmill(source: Texture2D,mirrored: bool) -> Texture2D:
    var key="%d/%d"%[source.get_instance_id(),int(mirrored)]
    if windmill_textures.has(key): return windmill_textures[key]
    var tile=source.get_image()
    tile.clear_mipmaps()
    var size=tile.get_size()
    var combined=Image.create_empty(size.x*2,size.y*2,false,tile.get_format())
    for corner in range(4):
        var vane=tile.duplicate()
        if mirrored:
            if corner in [1,2]: vane.flip_x()
            if corner in [2,3]: vane.flip_y()
        else:
            for i in corner: vane.rotate_90(CLOCKWISE)
        var origin=Vector2i(size.x if corner in [1,2] else 0,size.y if corner in [2,3] else 0)
        combined.blit_rect(vane,Rect2i(Vector2i.ZERO,vane.get_size()),origin)
    combined.generate_mipmaps()
    windmill_textures[key]=ImageTexture.create_from_image(combined)
    return windmill_textures[key]

# options (shared action library only): generic, in_hit, drop_duplicates.
func prepare_calls(data: Dictionary,calls: Array,target: bool,quad: QuadMesh,light_meshes: bool=false,options: Dictionary={}) -> bool:
    var generic: bool=options.get("generic",false)
    for event in calls:
        if event.tag!="C012": continue
        if generic and options.get("drop_duplicates",false) and event.get("duplicateOfRelease",false): continue
        var onset=int(event.time)+int(event.get("actorTime",0))+int(event.get("trackTime",0))
        var effect: Dictionary=data.get("effects",{}).get(event.get("path",""),{})
        if generic:
            ActionLibrary.meshes(effect)
            if int(target)==0:
                for dropped in effect.get("skippedBirths",[]):
                    skipped.append({"path":event.path,"reason":"bind-point-unsupported","detail":dropped})
        for birth in effect.get("births",[]):
            var side=int(birth.anchor)
            # A birth without an AVFX binder follows the TMB call: target track or hit timeline -> recipient.
            if side<0: side=1 if options.get("in_hit",false) or int(event.get("actorIndex",0))==1 else 0
            if side!=int(target): continue
            var index=int(birth.particle)
            var particle: Dictionary=effect.particles[index]
            # Powder, windmill, quad and embedded model use textured surfaces.
            # Strip/trail and swept-light emitters require a separate evaluator.
            var light_surface=light_meshes and int(particle.type)==13 and particle.model!=null and int(particle.model)<effect.meshes.size() and effect.meshes[int(particle.model)]!=null
            var shape=generic and int(particle.type) in Shapes.SHAPES
            # An embedded model without a texture map is drawn with its own vertex colours.
            # Only a particle with no map at all (an enabled primary slot with an empty texture list counts as
            # none); one that has only a distortion or secondary map is not a plain coloured surface.
            var other_maps: Array=particle.get("textureSlots",[]).filter(func(slot): return slot!="TC1")
            var slotless=particle.texture==null and particle.has("textureSlots") and other_maps.is_empty()
            # Off: drawn from colour curves alone these came out as opaque solids (Thunder III's dome, blend 1),
            # so embedded models without a map stay skipped until their blend is understood.
            var plain=DRAW_MAPLESS_MODELS and generic and slotless and int(particle.type) in [5,13] and particle.model!=null and int(particle.model)<effect.meshes.size() and effect.meshes[int(particle.model)]!=null
            var bare=particle.texture==null and not plain and not (shape and slotless and int(particle.type) in Shapes.UNTEXTURED)
            if bare or (int(particle.type) not in [1,2,5,8] and not light_surface and not shape) or particle.life<=0:
                if generic:
                    var kind=int(particle.type)
                    var reason="no-primary-texture" if particle.texture==null else "zero-life" if particle.life<=0 else "particle-type-unsupported"
                    if particle.texture==null and not other_maps.is_empty(): reason="distortion-or-secondary-map-only"
                    elif particle.texture==null and kind in [5,13]: reason="model-without-map"
                    skipped.append({"path":event.path,"particle":index,"type":PARTICLE_TYPES[kind] if kind>=0 and kind<PARTICLE_TYPES.size() else str(kind),"reason":reason})
                continue
            var before=layers.size()
            if shape or plain: _shape_layer(data,event.path,index,effect.meshes[int(particle.model)] if plain else null)
            else: _layer(data,event.path,index,phase,quad)
            if layers.size()==before:
                if generic: skipped.append({"path":event.path,"particle":index,"reason":"texture-unavailable","texture":particle.texture})
                continue
            var layer=layers.back()
            layer.path=event.path
            layer.particle_index=index
            layer.bind_type=int(birth.bindType)
            layer.bind_id=int(birth.bindId)
            layer.source_slot=int(event.get("sourceBindType",0))
            if effect.has("linearGoalKeys"): layer.flight_keys=effect.linearGoalKeys
            if generic:
                var links: Array=effect.get("binders",[])
                var link: Dictionary=links[int(birth.binder)] if int(birth.get("binder",-1))>=0 and int(birth.binder)<links.size() else {}
                # Linear and spline binders carry the particle from the start point to the goal point.
                if int(link.get("type",0)) in [1,2] and link.has("carryOver") and int(link.goal.get("BPT",-1))!=int(link.start.get("BPT",-1)):
                    layer.flight_keys=link.carryOver
                    layer.flight_bias=int(birth.frame)
                    layer.goal_type=int(link.goal.get("BPTP",0))
                    if int(link.type)==2:
                        layer.spline_as_line=true
                        # A spline binder's middle points may be placed at random inside a source range.
                        var bends=[Vector3.ZERO,Vector3.ZERO]
                        for n in 2:
                            var mid: Dictionary=link.get("point%d"%(n+1),{})
                            if int(mid.get("bRng",0))==0: continue
                            var reach=Vector3(_raw_float(mid.get("RnPX",0)),_raw_float(mid.get("RnPY",0)),_raw_float(mid.get("RnPZ",0)))
                            bends[n]=Vector3(randf_range(-reach.x,reach.x),randf_range(-reach.y,reach.y),randf_range(-reach.z,reach.z))
                        if bends[0]!=Vector3.ZERO or bends[1]!=Vector3.ZERO:
                            layer.bends=bends
                            layer.erase("spline_as_line")
                # ICbS / ICbP: the particle lives in its emitter's scaled and offset frame.
                var frames: Array=effect.get("emitters",[])
                var source=int(birth.get("emitter",-1))
                if source>=0 and source<frames.size() and (birth.get("inheritScale",false) or birth.get("inheritPosition",false)):
                    layer.emitter=frames[source]
                    layer.emitter_lead=float(birth.frame)-float(birth.get("emitterStart",birth.frame))
                    layer.emitter_life=float(birth.get("emitterLife",0))
                    layer.inherit_scale=bool(birth.get("inheritScale",false))
                    layer.inherit_position=bool(birth.get("inheritPosition",false))
                var loop: Array=particle.get("loop",[0,0])
                if int(loop[1])>int(loop[0]): layer.loop=loop
                var every=birth.get("interval")
                if every!=null and float(every)>=1.0:
                    var span=float(birth.get("emitterLife",0))
                    # An emitter without an end lives as long as its effect instance; a one-shot call shows one pass.
                    if span<0: span=0.0
                    layer.repeat_every=float(every)
                    layer.repeat_count=clampi(int(ceil(span/float(every)))-1,0,MAX_REPEATS)
            if data.has("weaponEnds") and layer.bind_type==1: layer.ground_anchor=true
            if int(particle.type)==2:
                layer.mat.albedo_texture=_windmill(layer.mat.albedo_texture,int(particle.windmillUv)==1)
            if int(particle.blend)==3: layer.mat.blend_mode=BaseMaterial3D.BLEND_MODE_SUB
            if particle.has("channels") and not particle.channels.is_empty() and layer.mat.albedo_texture!=null:
                layer.shader_mat=_material(particle,layer,data,layer.node.mesh==quad)
                layer.node.material_override=layer.shader_mat
            layer.start=onset+int(birth.frame)
            first_frame=minf(first_frame,layer.start)
            var layer_end=layer.start+float(particle.life)+float(layer.get("repeat_every",0))*int(layer.get("repeat_count",0))
            # The AVFX timeline item ends its emitter; nothing is born after that frame.
            if generic and birth.get("layerEnd")!=null: layer_end=minf(layer_end,onset+float(birth.layerEnd)+float(particle.life))
            lifetime=maxf(lifetime,layer_end/30.0)
    if layers.is_empty(): return false
    for layer in layers: layer.start-=first_frame
    lifetime-=first_frame/30.0
    return true

func draw_frame() -> void:
    if is_instance_valid(tracked_actor): position=tracked_actor.position
    for layer in layers:
        var p: Dictionary=layer.particle
        var frame=age*30.0-layer.start
        var node: MeshInstance3D=layer.node
        var since_birth=frame
        var emitter_age=frame+float(layer.get("emitter_lead",0))
        if layer.has("emitter") and layer.emitter_life>0: emitter_age=minf(emitter_age,layer.emitter_life)
        if layer.has("repeat_every") and frame>=float(p.life) and layer.repeat_count>0:
            # The emitter creates this particle again every interval while it lives.
            var pass_index=mini(int(frame/layer.repeat_every),layer.repeat_count)
            frame-=pass_index*layer.repeat_every
            since_birth=frame
        if held and layer.has("loop") and frame>=float(layer.loop[1]):
            frame=float(layer.loop[0])+fmod(frame-float(layer.loop[0]),float(layer.loop[1])-float(layer.loop[0]))
        node.visible=not layer.has("unavailable_slot") and frame>=0 and frame<float(p.life)
        if not node.visible: continue
        layer.seen=true
        var x=_channel(p.scaleTracks.get("X",[]),frame,2,1)
        var size=Vector3(x,_channel(p.scaleTracks.get("Y",[]),frame,2,x),_channel(p.scaleTracks.get("Z",[]),frame,2,x))
        match int(p.get("scaleAxes",0)):
            1:size.y=x;size.z=x
            2:size.y=x
            3:size.z=x
            4:size.x=size.y;size.z=size.y
            5:size.x=size.y
            6:size.z=size.y
            7:size.x=size.z;size.y=size.z
            8:size.x=size.z
            9:size.y=size.z
        if layer.has("emitter") and layer.inherit_scale:
            var tracks: Dictionary=layer.emitter.scale
            if not tracks.is_empty():
                var ex=_channel(tracks.get("X",[]),emitter_age,2,1)
                var parent=Vector3(ex,_channel(tracks.get("Y",[]),emitter_age,2,ex),_channel(tracks.get("Z",[]),emitter_age,2,ex))
                match int(layer.emitter.get("scaleAxes",0)):
                    1:parent.y=ex;parent.z=ex
                    2:parent.y=ex
                    3:parent.z=ex
                size*=parent
        node.scale=size
        var point=_point(layer,p,frame,since_birth,emitter_age)
        node.position=point
        node.rotation=Vector3(_channel(p.rotationKeys.get("X",[]),frame,2,0),_channel(p.rotationKeys.get("Y",[]),frame,2,0),_channel(p.rotationKeys.get("Z",[]),frame,2,0))
        var brightness=_channel(p.brightnessKeys,frame,2,1)
        layer.mat.albedo_color=Color(_channel(p.rgbKeys,frame,0,1)*brightness,
            _channel(p.rgbKeys,frame,1,1)*brightness,_channel(p.rgbKeys,frame,2,1)*brightness,_channel(p.alphaKeys,frame,2,1))
        if layer.has("shader_mat"):
            var shader: ShaderMaterial=layer.shader_mat
            var tint=Color(_channel(p.rgbKeys,frame,0,1),_channel(p.rgbKeys,frame,1,1),_channel(p.rgbKeys,frame,2,1),
                _channel(p.alphaKeys,frame,2,1)*_channel(p.alphaMultiplier,frame,2,1))
            shader.set_shader_parameter("tint",tint)
            shader.set_shader_parameter("intensity",brightness)
            for i in p.channels.size():shader.set_shader_parameter("uv_a" if i==0 else "uv_b",_uv(p.channels[i].uv,frame))
        if layer.has("shape"):
            if _draw_shape(layer,p,frame,since_birth,emitter_age,size): layer.drawn=true
            else: node.visible=false

static func _raw_float(bits) -> float:
    var raw=PackedByteArray([0,0,0,0])
    raw.encode_u32(0,int(bits)&0xffffffff)
    return raw.decode_float(0)

# Where the particle is, relative to this cue, at the given particle frame.
func _point(layer: Dictionary,p: Dictionary,frame: float,since_birth: float,emitter_age: float) -> Vector3:
    var point=anchor
    if layer.bind_type==0 or layer.has("ground_anchor"): point=Vector3.ZERO
    elif layer.has("weapon_node") and is_instance_valid(layer.weapon_node):
        point=layer.weapon_node.to_global(layer.offset)-global_position
    elif layer.has("rig") and is_instance_valid(layer.rig):
        var bind: Transform3D=layer.rig.get_bone_global_pose(layer.bone)
        point=layer.rig.to_global(bind*layer.offset)-global_position
    if layer.has("flight_keys"):
        if is_instance_valid(flight_goal): flight_goal_point=flight_goal.global_position
        var goal=flight_goal_point
        # Goal DamageCircle / ByName end at the recipient's contact point; Origin and FitGround at its base.
        if int(layer.get("goal_type",1)) in [2,3]: goal+=flight_goal_offset
        var along=clampf(_channel(layer.flight_keys,since_birth+float(layer.get("flight_bias",0)),2,0),0,1)
        point=point.lerp(goal-global_position,along)
        # Random middle points bend the path as a cubic curve through start, the two points and goal.
        if layer.has("bends"): point+=layer.bends[0]*(3.0*along*(1.0-along)*(1.0-along))+layer.bends[1]*(3.0*along*along*(1.0-along))
    if layer.has("emitter") and layer.inherit_position and not layer.emitter.position.is_empty():
        var place: Dictionary=layer.emitter.position
        point+=Vector3(_channel(place.get("X",[]),emitter_age,2,0),_channel(place.get("Y",[]),emitter_age,2,0),_channel(place.get("Z",[]),emitter_age,2,0))
    return point+Vector3.UP*_channel(p.verticalKeys,frame,2,0)

func _shape_layer(data: Dictionary,path: String,index: int,model: Mesh=null) -> void:
    var p: Dictionary=data.effects[path].particles[index]
    var surface: Texture2D=null
    if p.texture!=null:
        surface=texture_of(data,p.texture)
        if surface==null: return
    var node=MeshInstance3D.new()
    node.mesh=model if model!=null else ImmediateMesh.new()
    var mat=StandardMaterial3D.new()
    mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.cull_mode=BaseMaterial3D.CULL_DISABLED
    mat.blend_mode=BaseMaterial3D.BLEND_MODE_ADD if int(p.blend) in [2,4] else BaseMaterial3D.BLEND_MODE_MIX
    mat.vertex_color_use_as_albedo=true
    mat.albedo_texture=surface
    node.material_override=mat
    node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(node)
    var kind=int(p.type)
    var label=PARTICLE_TYPES[kind]+(" (untextured)" if surface==null else "")
    shape_counts[label]=int(shape_counts.get(label,0))+1
    var layer={"node":node,"mat":mat,"particle":p,"motion":phase,"copy":0}
    if model==null:
        if kind==10: Shapes.panel(node.mesh)
        layer.shape=kind
        layer.shape_key=""
    layers.append(layer)

# Rebuilds the layer's geometry for this frame. False: nothing to draw.
func _draw_shape(layer: Dictionary,p: Dictionary,frame: float,since_birth: float,emitter_age: float,size: Vector3) -> bool:
    var node: MeshInstance3D=layer.node
    var mesh: ImmediateMesh=node.mesh
    var curves: Dictionary=p.get("dataCurves",{})
    var block: Dictionary=p.get("data",{})
    match int(layer.shape):
        6:
            var count=clampi(int(block.get("PnC",p.get("linePoints",8))),2,64)
            var span=maxf(Shapes.scalar(curves,"Len",frame,1.0),0.0)
            var points=PackedVector3Array()
            if layer.has("flight_keys"):
                # A carried particle's path is known for every past frame.
                for i in count:
                    var back=minf(span*float(i)/float(count-1),since_birth)
                    points.append(_point(layer,p,frame-back,since_birth-back,emitter_age-back))
            else:
                # A bound particle trails wherever its bind point has actually been.
                var clock=age*30.0
                if not layer.has("trail"): layer.trail=[]
                layer.trail.push_front([clock,to_global(_point(layer,p,frame,since_birth,emitter_age))])
                while layer.trail.size()>2 and (clock-float(layer.trail.back()[0])>span or layer.trail.size()>96): layer.trail.pop_back()
                for past in layer.trail: points.append(to_local(past[1]))
            node.position=Vector3.ZERO
            node.rotation=Vector3.ZERO
            node.scale=Vector3.ONE
            var camera=get_viewport().get_camera_3d() if is_inside_tree() else null
            var eye=camera.global_position-global_position if camera!=null else Vector3(0,40,0)
            return Shapes.ribbon(mesh,points,eye,Shapes.scalar(curves,"Wd",frame,1.0)*size.x,
                Vector3(Shapes.scalar(curves,"WdB",frame,1.0),Shapes.scalar(curves,"WdC",frame,1.0),Shapes.scalar(curves,"WdE",frame,1.0)),
                [Shapes.colour(curves,"ColB",frame),Shapes.colour(curves,"ColC",frame),Shapes.colour(curves,"ColE",frame)])
        3:
            return Shapes.line(mesh,Shapes.scalar(curves,"Len",frame,1.0),Shapes.colour(curves,"ColB",frame),Shapes.colour(curves,"ColE",frame))
        4:
            return Shapes.laser(mesh,Shapes.scalar(curves,"Len",frame,1.0),Shapes.scalar(curves,"Wdt",frame,1.0))
        12:
            # Rotation base 5 / 6 (screen / camera billboard): the particle's own rotation is applied in the
            # camera's frame. 84 of the 94 library discs use it with X = 90 degrees, which turns the ring
            # from its ground plane to face the viewer; 9 on a world base lie on the ground.
            if int(p.get("rotationBase",2)) in [5,6] and is_inside_tree():
                var view=get_viewport().get_camera_3d()
                if view!=null: node.global_basis=view.global_basis.orthonormalized()*Basis.from_euler(node.rotation)*Basis.from_scale(size)
            var inner=Shapes.colour(curves,"CEI",frame)
            var outer=Shapes.colour(curves,"CEO",frame)
            var shape=[Shapes.scalar(curves,"Ang",frame,TAU),Shapes.scalar(curves,"RB",frame,1.0),Shapes.scalar(curves,"RE",frame,1.0),
                Shapes.scalar(curves,"WB",frame,1.0),Shapes.scalar(curves,"WE",frame,1.0),inner,outer]
            var key=str(shape)
            if key==layer.shape_key: return mesh.get_surface_count()>0
            layer.shape_key=key
            return Shapes.ring(mesh,int(block.get("PCnV",16)),shape[0],Vector2(shape[1],shape[2]),Vector2(shape[3],shape[4]),inner,outer)
        10:
            # Decal scale X/Y spans the ground plane; the panel lies at the actor's base under its bind point.
            node.scale=Vector3(size.x,1.0,size.y)
            node.position.y=0.03
            return true
        11:
            node.scale=Vector3(size.x,1.0,size.y)
            node.position.y=0.03
            var band=clampf(Shapes.scalar(curves,"WID",frame,1.0),0.0,1.0)
            var key="%f"%band
            if key==layer.shape_key: return mesh.get_surface_count()>0
            layer.shape_key=key
            return Shapes.ring(mesh,48,TAU,Vector2(0.5,0.5),Vector2(0.5*band,0.5*band),Color.WHITE,Color.WHITE)
    return false

func bind_actor(actor: Node3D,data: Dictionary) -> void:
    tracked_actor=actor
    if not is_instance_valid(actor):return
    position=actor.position
    if not actor.has_meta("skeleton_path"):actor=actor.get_node_or_null("Visual")
    if not is_instance_valid(actor) or not actor.has_meta("skeleton_path"):return
    var rig: Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
    var race=actor.get_meta("effect_rig",actor.get_meta("native_asset_manifest",{}).get("race_model","c0101"))
    var points: Dictionary=data.get("bindPoints",{}).get(race,{})
    var weapons={}
    var held_models=[]
    if data.has("weaponEnds"):
        var original: Array=actor.get_meta("native_asset_manifest",{}).get("attachments",[])
        for socket in rig.get_children():
            if not socket is BoneAttachment3D or not socket.is_visible_in_tree() or socket.get_child_count()==0: continue
            var piece=socket.get_child(0)
            var native=str(piece.get_meta("native_path",""))
            if native.is_empty():
                for attachment in original:
                    if attachment.bone==socket.bone_name: native=attachment.get("native_path","")
            held_models.append("%s:%s"%[socket.bone_name,native])
            if data.weaponEnds.has(native):
                var hand=2 if socket.bone_name=="n_buki_l" else 1
                weapons[hand]={"node":piece,"points":data.weaponEnds[native].points}
    for layer in layers:
        if layer.bind_type!=3: continue
        if data.has("weaponEnds"):
            var hand=2 if layer.source_slot==2 else 1
            var weapon=weapons.get(hand,{})
            var mark: Dictionary=weapon.get("points",{}).get(str(layer.bind_id),{})
            if not mark.is_empty():
                layer.weapon_node=weapon.node
                layer.offset=Vector3(mark.offset[0],mark.offset[1],mark.offset[2])
                continue
            if layer.source_slot==2:
                # The TMB call addresses the off-hand weapon and this actor holds none: nothing is drawn.
                layer.unavailable_slot=true
                continue
        var row: Dictionary=points.get(str(layer.bind_id),{})
        var index=rig.find_bone(row.get("bone",""))
        if index<0:
            anchor_fallbacks.append({"path":layer.path,"bindId":layer.bind_id,"rig":race,"bone":row.get("bone",""),
                "slot":layer.source_slot,"held":held_models,"weaponPoints":weapons.get(2 if layer.source_slot==2 else 1,{}).get("points",{}).keys()})
            continue
        layer.rig=rig
        layer.bone=index
        layer.offset=Vector3(row.offset[0],row.offset[1],row.offset[2])
