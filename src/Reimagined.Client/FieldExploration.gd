extends Node3D

var terrain = preload("TrialField.gd").new()
var host
var zone: Dictionary
var vehicles: Dictionary = {}
var wildlife: Dictionary = {}
var riders: Dictionary = {}
var signature := ""
var focus := Vector3.ZERO
var ridden_mount := 0
var mount_camera_height := 1.0
var mount_camera_distance := 6.0
var horde_build_id := ""
var in_combat := false
var pack_visual := Node3D.new()
var mount_effects=preload("FieldMountEffects.gd").new()
var target_preview=preload("FieldTargets.gd").new()
var field_contact = null
var nearby_practice=-1
var engaging := false
var travel_open := false
var automatic_takeoff := false
var control_preferences := ConfigFile.new()
var preferences_path := ""
var mount_menu_available := false
var near_exit := false
const FieldRider=preload("FieldRider.gd")
const MountCallMotion=preload("MountCallMotion.gd")
const FootJumpMotion=preload("FootJumpMotion.gd")

func build(client,definition: Dictionary) -> void:
    host = client
    zone = definition
    preferences_path="user://movement-%s.cfg"%str(host.character_id).sha256_text()
    if control_preferences.load(preferences_path)==OK:
        automatic_takeoff=control_preferences.get_value("mount","automatic_takeoff",false)==true
    add_child(terrain)
    terrain.build(host.project_root,str(int(zone.id)),"field-hunts")
    # Hunts and the horde of this region load their enemy models in the background while travelling.
    var routes=[zone.get("routeId",""),zone.get("hordeRouteId","")]
    for species in zone.get("encounters",[]) if zone.get("encounters") is Array else []: routes.append(species.get("routeId",""))
    if zone.get("practice") is Dictionary: routes.append(zone.practice.get("enemy",{}).get("routeId",""))
    host.encounter_view.preload_routes(routes.filter(func(r): return r is String and not r.is_empty()))
    add_child(pack_visual)
    add_child(mount_effects)
    mount_effects.configure(host.project_root)
    add_child(target_preview)
    target_preview.build(host.project_root)
    target_preview.preview_changed.connect(host.target_hud.update_preview)
    _landmark(self,"回城",Vector2(0,6))
    var path=host.project_root+"/config/travel/field-daylight.json"
    var daylight=JSON.parse_string(FileAccess.get_file_as_string(path))
    var source: Dictionary=daylight[str(int(zone.id))]
    var sunlight: Array=source.sun.sunlight.rgba
    var sun=DirectionalLight3D.new()
    sun.rotation=host.preview_light.rotation
    sun.light_color=Color8(sunlight[0],sunlight[1],sunlight[2])
    sun.light_energy=source.sun.sunlight.intensity
    sun.shadow_enabled=true
    add_child(sun)
    host.preview_light.light_energy=0.0
    var field_environment: Environment=host.preview_environment.duplicate(true)
    var fog: Array=source.fog.fog_color.rgba
    var horizon=Color8(fog[0],fog[1],fog[2])
    var sky_material=ProceduralSkyMaterial.new()
    sky_material.sky_top_color=horizon.darkened(0.22)
    sky_material.sky_horizon_color=horizon
    sky_material.ground_horizon_color=horizon
    sky_material.ground_bottom_color=horizon.darkened(0.35)
    var sky=Sky.new()
    sky.sky_material=sky_material
    field_environment.sky=sky
    field_environment.background_mode=Environment.BG_SKY
    field_environment.ambient_light_color=horizon.lightened(0.65)
    field_environment.ambient_light_energy=0.43*float(source.sun.ambient_light_scale)
    preload("NativeEnvironment.gd").configure_town_fog(field_environment,str(int(zone.id)),path)
    host.view_environment.environment=field_environment

func clear_riders() -> void:
    for id in riders:
        if host.actors.has(id): FieldRider.detach(host.actors[id])
    riders.clear()
    for node in host.actors.values():
        var call=MountCallMotion.get_motion(node,false)
        if call!=null: call.reset()

func set_combat_mode(active: bool) -> void:
    if in_combat==active: return
    in_combat=active
    signature=""
    travel_open=false
    pack_visual.visible=not active
    target_preview.visible=not active
    if active: target_preview.configure_view(focus,false,false,0)
    get_node("回城").visible=not active
    clear_riders()
    for vehicle in vehicles.values(): vehicle.visible=not active
    for resident in wildlife.values(): resident.visible=not active

func _landmark(parent: Node3D,title: String,point: Vector2) -> void:
    var label=Label3D.new()
    label.name=title
    label.text=title
    label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
    label.font_size=30
    label.outline_size=6
    label.pixel_size=.006
    label.position=Vector3(point.x,terrain.height_at(point.x,point.y)+1.1,point.y)
    parent.add_child(label)

func _show_pack(pack: Dictionary,group: Dictionary) -> void:
    if pack_visual.get_child_count()>0: return
    for model in group.members:
        var key=str(model.nativeModelPath)+("@v%04d"%int(model.nativeMaterialVariant) if int(model.nativeMaterialVariant)>1 else "")
        var actor=host.encounter_view._model(key)
        if actor==null: continue
        pack_visual.add_child(actor)
        var spot=Vector2(model.x,model.z)
        actor.position=Vector3(spot.x,terrain.height_at(spot.x,spot.y),spot.y)
        actor.scale=Vector3.ONE*float(model.modelScale)
        actor.rotation.y=atan2(pack.x-spot.x,pack.z-spot.y)
        actor.set_meta("resident_name",str(model.name))
        target_preview.add_resident(str(model.id),actor,true,model)
        host._play(actor,host.encounter_view.lookup[key].animations.idle)
    _landmark(pack_visual,"怪潮",Vector2(pack.x,pack.z))

func _engage(manual: bool) -> void:
    var contact=nearby_practice if field_contact==null and manual and nearby_practice>=0 else field_contact
    if engaging or in_combat or contact==null or horde_build_id.is_empty(): return
    engaging=true
    var kind="field-engage"
    var args={"buildId":horde_build_id}
    if manual:
        kind="field-horde" if int(contact)==-1 else "field-hunt"
        if int(contact)!=-1: args.index=int(contact)
    await host._command(kind,args)
    engaging=false

func shortcut(key: int) -> bool:
    if key==KEY_E and (field_contact!=null or nearby_practice>=0): _engage(true);return true
    if key==KEY_F and near_exit: host._command("field-leave");return true
    if (key==KEY_M and mount_menu_available) or (key==KEY_ESCAPE and travel_open):
        travel_open=not travel_open
        signature=""
        refresh(host.state.field,host.state.character.career)
        return true
    if key==KEY_ESCAPE: return target_preview.cancel()
    return false

func _input(event: InputEvent) -> void:
    if host==null or host.page!="field" or in_combat or travel_open: return
    if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_TAB:
        if target_preview.cycle(host.camera,-1 if event.shift_pressed else 1):
            get_viewport().set_input_as_handled()

func _unhandled_input(event: InputEvent) -> void:
    if host==null or host.page!="field" or in_combat or travel_open: return
    if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
        if target_preview.pick(host.camera,event.position): get_viewport().set_input_as_handled()
        else: target_preview.cancel()

func refresh(field: Dictionary,career: Dictionary) -> void:
    mount_effects.sync(field.people,terrain)
    var me: Dictionary = {}
    var present := []
    var drivers := []
    for person in field.people:
        present.append(person.id)
        if person.id==host.character_id: me=person
        if person.driver!=null or int(person.mountId)==0: continue
        drivers.append(person.id)
        var mount=vehicles.get(person.id)
        if mount!=null and int(mount.get_meta("mount_id"))!=int(person.mountId):
            for id in riders.keys():
                var old_rider=host.actors.get(id)
                if old_rider!=null and old_rider.get_meta("riding_mount").get_ref()==mount:
                    FieldRider.detach(old_rider)
                    riders.erase(id)
            mount.queue_free()
            vehicles.erase(person.id)
            mount=null
        if mount==null:
            var path=host.project_root.path_join("state/conversion-cache/mounts/%d/mount.scn" % int(person.mountId))
            if not FileAccess.file_exists(path): continue
            mount=load(path).instantiate()
            mount.set_meta("mount_id",int(person.mountId))
            vehicles[person.id]=mount
            add_child(mount)
            var bounds=AABB()
            for visual in mount.find_children("*","MeshInstance3D",true,false):
                var box=(mount.global_transform.affine_inverse()*visual.global_transform)*visual.get_aabb()
                bounds=bounds.merge(box)
            mount.set_meta("camera_height",maxf(1.05,bounds.get_center().y))
            mount.set_meta("camera_distance",maxf(6.0,bounds.size.length()*1.20))
        var appearance=person.get("appearance")
        FieldRider.size_mount(mount,int(person.mountId),str(appearance.get("modelRaceCode","c0101")) if appearance is Dictionary else "c0101")
        FootJumpMotion.sync(mount,person.get("jump"))
        if not mount.has_meta("placed"):
            # First sight only; move_and_follow draws the predicted/interpolated position every frame.
            mount.set_meta("placed",true)
            FootJumpMotion.place(mount,_feet(person),false)
            mount.rotation.y=float(person.heading)
        var flying=float(person.altitude)>.03
        if mount.has_meta("airborne") and mount.get_meta("airborne")!=flying:
            var transition="cbnm_fmt_takeoff" if flying else "cbnm_fmt_landing"
            var seconds=host._play(mount,transition)
            mount.set_meta("transition_until",Time.get_ticks_msec()+roundi(seconds*1000))
        mount.set_meta("airborne",flying)
    for person in field.people:
        var node=host._actor(str(person.id),str(person.weapon),float(person.get("height",.5)),person)
        var vehicle_id=person.id if person.driver==null else person.driver
        var mounted=int(person.mountId)>0 and vehicles.has(vehicle_id)
        var call=MountCallMotion.get_motion(node,person.get("mountCall") is Dictionary)
        var finish_on_foot=call!=null and call.update_state(person,int(field.get("snapshotTick",0)))
        if mounted and person.driver==null:
            vehicles[vehicle_id].visible=not finish_on_foot or field.people.any(func(p):return p.driver==vehicle_id)
        var seat_key=str(vehicle_id)+"/"+str(int(person.mountId))+"/"+str(int(person.seat))
        if riders.has(person.id) and (not mounted or riders[person.id]!=seat_key):
            FieldRider.detach(node)
            riders.erase(person.id)
        if mounted and not finish_on_foot:
            FootJumpMotion.sync(node,null)
            if not riders.has(person.id):
                if FieldRider.attach(vehicles[vehicle_id],node,int(person.mountId),int(person.seat)):
                    riders[person.id]=seat_key
                    if call!=null and call.pending_board:
                        call.pending_board=false
                        FieldRider.start_boarding(node,call.library,int(person.mountId),int(person.seat))
        else:
            FootJumpMotion.sync(node,person.get("jump"))
            if not node.has_meta("field_placed"):
                # First sight only; move_and_follow draws the predicted/interpolated position every frame.
                node.set_meta("field_placed",true)
                FootJumpMotion.place(node,_feet(person),false)
                node.rotation.y=float(person.heading)
        if person.id==host.character_id:
            ridden_mount=int(person.mountId)
            if mounted:
                mount_camera_height=vehicles[vehicle_id].get_meta("camera_height")
                mount_camera_distance=vehicles[vehicle_id].get_meta("camera_distance")
    for id in host.actors.keys():
        if id not in present:
            if riders.has(id): FieldRider.detach(host.actors[id])
            riders.erase(id)
            host._remove_actor(id)
    for id in vehicles.keys():
        if id not in drivers:
            vehicles[id].queue_free()
            vehicles.erase(id)
    var closest=-1
    var closest_species=""
    nearby_practice=-1
    var distance=6.0
    for target in field.targets:
        var index=int(target.index)
        var roster=zone.get("encounters",[])
        var resident=roster[int(target.get("speciesIndex",0))] if roster is Array and not roster.is_empty() else {"name":zone.species,"model":zone.model}
        if target.get("manualOnly",false): resident=zone.practice.enemy
        if not wildlife.has(index):
            var model=resident.model
            var key=str(model.nativeModelPath) + ("@v%04d" % int(model.nativeMaterialVariant) if int(model.nativeMaterialVariant)>1 else "")
            var actor=host.encounter_view._model(key)
            if actor==null: continue
            wildlife[index]=actor
            add_child(actor)
            actor.set_meta("resident_name",str(resident.name))
            var idle=host.encounter_view.lookup.get(key,{}).get("animations",{}).get("idle","")
            if not idle.is_empty(): host._play(actor,idle)
            actor.scale=Vector3.ONE*float(model.modelScale)
            actor.position=Vector3(target.x,terrain.height_at(target.x,target.z),target.z)
            actor.rotation.y=index*2.1
            var info=target.get("preview")
            if not info is Dictionary: info={"id":"wild.%d"%index,"name":str(resident.name)}
            target_preview.add_resident("wild.%d"%index,actor,false,info)
            var label=Label3D.new()
            label.text=("演練 · " if target.get("manualOnly",false) else "")+str(resident.name)
            label.position.y=0.75
            label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
            label.font_size=32
            label.pixel_size=0.004/float(model.modelScale)
            label.outline_size=6
            actor.add_child(label)
        wildlife[index].visible=target.available
        var d=Vector2(me.get("x",0)-target.x,me.get("z",0)-target.z).length()
        if target.get("manualOnly",false):
            if target.available and d<=2.15 and int(me.get("mountId",0))==0 and me.get("driver")==null: nearby_practice=index
            continue
        if target.available and d<=distance: closest=index;distance=d;closest_species=str(resident.name)
    if me.is_empty(): return
    var builds=host.catalog.get("builds",[]).filter(func(b): return career.selectedJobId in b.get("jobIds",[]))
    if builds.is_empty(): return
    var build_ids=builds.map(func(b):return str(b.id))
    if horde_build_id not in build_ids: horde_build_id=build_ids[0]
    if field.get("pack") is Dictionary and field.get("group") is Dictionary: _show_pack(field.pack,field.group)
    var preview_radius=float(field.pack.radius) if field.get("pack") is Dictionary else 0.0
    target_preview.configure_view(focus,int(me.mountId)==0 and me.driver==null and float(me.altitude)<.01,
        not travel_open,preview_radius,field.get("autoBattle",true))
    field_contact=field.get("contact")
    near_exit=Vector2(me.x,me.z-6).length()<=3.4 and me.driver==null and float(me.altitude)<.01
    if field_contact!=null and field.get("autoBattle",true) and not host.auto_request_pending and not engaging:
        _engage(false)
    var nearby=[]
    for p in field.people:
        if p.id!=me.id and p.boarding and float(p.altitude)<.01 and Vector2(me.x-p.x,me.z-p.z).length()<=5: nearby.append(p)
    var cleared=career.get("mainScenario",{}).get("completedQuestIds",[]).map(func(id):return int(id))
    var rides=host.adventure.rides.mounts.filter(func(m):return int(m.unlockQuestId) in cleared)
    mount_menu_available=not rides.is_empty() or not nearby.is_empty() or int(me.mountId)>0
    if not mount_menu_available: travel_open=false
    var hints=PackedStringArray()
    if nearby_practice>=0 and field_contact==null: hints.append("E　開始神槍束縛演練")
    if not field.get("autoBattle",true) and field_contact!=null:
        hints.append("E　挑戰怪潮" if int(field_contact)==-1 else "E　與%s交戰"%closest_species)
    if near_exit: hints.append("F　返回城鎮")
    if mount_menu_available: hints.append("M　坐騎")
    host.town_hint.text="　　".join(hints)
    host.town_hint.visible=not hints.is_empty() and not travel_open
    var menu_key=JSON.stringify([travel_open,int(me.mountId),me.driver,me.boarding,float(me.altitude)>.01,nearby.map(func(v):return v.id),field.flightUnlocked,rides.map(func(v):return v.id)])
    if menu_key==signature: return
    signature=menu_key
    host._clear_panel("field")
    host.target_hud.update_preview(target_preview.current_row())
    host.hud.text=str(zone.name)
    host.backdrop.visible=travel_open
    if not travel_open: return
    host.header.text="坐騎一覽"
    if int(me.mountId)>0:
        if me.driver==null:
            if me.altitude>.01:
                host._label("空白鍵上升　·　Ctrl 下降")
            elif field.flightUnlocked:
                host._label("空白鍵起飛" if automatic_takeoff else "空白鍵跳躍　·　跳起後再按一次起飛")
            else:
                host._label("空白鍵跳躍")
            var definition=host.adventure.rides.mounts.filter(func(m):return int(m.id)==int(me.mountId))
            if not definition.is_empty() and int(definition[0].seatCount)>1:
                host._button("關閉共乘" if me.boarding else "開放共乘",host._command.bind("field-boarding",{"open":not me.boarding}))
        var off=host._button("下坐騎",host._command.bind("field-dismount",{}))
        off.disabled=me.altitude>.01
    else:
        if not rides.is_empty():
            var notebook=preload("MountNotebook.gd").new()
            notebook.name="MountNotebook"
            host.panel.add_child(notebook)
            notebook.build(host,rides,control_preferences,preferences_path)
        for p in nearby: host._button("搭乘%s的坐騎" % p.name,host._command.bind("field-board",{"driverId":p.id}))
    var flight_mode=host._button("飛行操作類型　%s"%("自動" if automatic_takeoff else "手動"),_switch_takeoff_mode)
    flight_mode.tooltip_text="跳起的同時自動進入飛行狀態" if automatic_takeoff else "跳起之後再次按下跳躍鍵進入飛行狀態"
    host._button("關閉",shortcut.bind(KEY_ESCAPE))

func _switch_takeoff_mode() -> void:
    automatic_takeoff=not automatic_takeoff
    control_preferences.set_value("mount","automatic_takeoff",automatic_takeoff)
    if control_preferences.save(preferences_path)!=OK: push_warning("無法儲存角色飛行操作類型")
    signature=""
    if host.state.get("field") is Dictionary:
        refresh(host.state.field,host.state.character.career)

func _feet(p: Dictionary) -> Vector3:
    return Vector3(p.x,terrain.height_at(p.x,p.z)+float(p.altitude),p.z)

# Authority field ground speeds (FieldTravel.Tick): on foot 3.7 m/s, mounted 6 + 1.5 × ground tier,
# flying 9 m/s horizontally and 5 m/s vertically, input normalised by its 3D length when longer than 1.
func _local_speeds(me: Dictionary) -> Vector2:
    var mount_id=int(me.get("mountId",0))
    if mount_id==0: return Vector2(3.7,0.0)
    if float(me.get("altitude",0))>.01: return Vector2(9.0,5.0)
    var tier=0
    for ride in host.adventure.get("rides",{}).get("mounts",[]):
        if int(ride.id)==mount_id: tier=int(ride.get("groundSpeedTier",0))
    return Vector2(6.0+1.5*tier,5.0)

func _place_ground(at: Vector3) -> Vector3:
    return Vector3(at.x,terrain.height_at(at.x,at.z)+at.y,at.z)

func move_and_follow(delta: float) -> void:
    if not host.state.get("field") is Dictionary: return
    var field: Dictionary=host.state.field
    var me_row: Dictionary={}
    for person in field.people:
        if person.id==host.character_id: me_row=person
    # Input: camera-relative, sent on change plus a 0.1 s keep-alive (authority input lasts 24 ticks).
    var held:=Vector3.ZERO
    if not host.automated_check and not engaging and not me_row.is_empty() and me_row.driver==null:
        var flat: Vector2=host.orbit.to_world(host._movement_input(),atan2(.65,.76) if ridden_mount!=0 else 0.0) # mounted default camera heading
        var up=float(Input.is_physical_key_pressed(KEY_SPACE))-float(Input.is_physical_key_pressed(KEY_CTRL))
        held=Vector3(flat.x,up,flat.y)
        if not field.flightUnlocked or float(me_row.altitude)<=0: held.y=0
        host._stream_move("field-move",{"x":held.x,"y":held.y,"z":held.z},held==Vector3.ZERO,delta)
    host.held_intent=held
    var now: float=host._seconds()
    var motion_of: Dictionary={}
    for person in field.people:
        if person.driver!=null: continue   # passengers ride their driver's mount
        var id=str(person.id)
        var at: Vector3
        var moving:=false
        var heading:=NAN
        if id==host.character_id and host.predictor.initialized:
            var speeds:=_local_speeds(person)
            var intent: Vector3=host._local_intent(24)
            at=host.predictor.step(delta,host.clock.server_now(now),intent,speeds.x,speeds.y,host.clock.rate/60.0)
            moving=host.predictor.moving or absf(host.predictor.velocity.y)>0.4   # climbing/descending counts as moving
            if moving or Vector2(intent.x,intent.z)!=Vector2.ZERO: heading=host.predictor.heading
        else:
            var buffer=host.motion_buffers.get(host.person_key(person))
            if buffer==null or buffer.is_empty(): continue
            at=buffer.sample(host.render_tick)
            moving=buffer.moving or absf(buffer.velocity.y)>0.4
            heading=buffer.yaw
        motion_of[id]=moving
        var feet:=_place_ground(at)
        if id==host.character_id: focus=feet
        var mount: Node3D=vehicles.get(id)
        if mount!=null:
            FootJumpMotion.place(mount,feet,moving)
            if not is_nan(heading): mount.rotation.y=lerp_angle(mount.rotation.y,heading,1-exp(-delta*18))
            var flying=bool(mount.get_meta("airborne",false))
            var clip=("cbnm_fmt_02f_lp0" if moving else "cbnm_fmt_id0") if flying else ("cbnm_02f_lp0" if moving else "cbnm_id0")
            if Time.get_ticks_msec()>=int(mount.get_meta("transition_until",0)): host._play(mount,clip)
        var node: Node3D=host.actors.get(id)
        if node!=null and not riders.has(id):
            FootJumpMotion.place(node,feet,moving)
            if not is_nan(heading): node.rotation.y=lerp_angle(node.rotation.y,heading,1-exp(-delta*18))
            host._play(node,"move_forward" if moving else "idle")
    if not me_row.is_empty() and me_row.driver!=null and vehicles.has(str(me_row.driver)):
        focus=FootJumpMotion.ground_position(vehicles[str(me_row.driver)])
    for id in riders:
        var row=field.people.filter(func(p):return str(p.id)==str(id))
        if row.is_empty() or not host.actors.has(id): continue
        var driver=str(id) if row[0].driver==null else str(row[0].driver)
        var mount: Node3D=vehicles.get(driver)
        if mount==null: continue
        FieldRider.update_motion(host.actors[id],motion_of.get(driver,false),bool(mount.get_meta("airborne",false)),str(mount.get_meta("native_jump_phase","")))
    var field_offset=Vector3(0,3.4,5.5)
    var look=Vector3.UP*0.95
    if ridden_mount!=0:
        look=Vector3.UP*mount_camera_height
        field_offset=Vector3.UP*mount_camera_height+Vector3(.65,.40,.76).normalized()*mount_camera_distance
    host.orbit.follow(host.camera,focus,field_offset,look,delta,8.0,terrain.height_at)
