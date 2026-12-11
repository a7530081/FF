extends SceneTree

var stage=Node3D.new()
var camera=Camera3D.new()
var names=Label.new()
var issues=[]

func _initialize() -> void: call_deferred("exercise")

func pose(player: AnimationPlayer,rig: Skeleton3D,clip: String,time: float) -> Array:
    player.play(clip,0.0)
    player.seek(time,true)
    player.pause()
    var rotations=[]
    for bone in rig.get_bone_count(): rotations.append(rig.get_bone_pose_rotation(bone))
    return rotations

func exercise() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var dest=project+"/evidence/client/field"
    DirAccess.make_dir_recursive_absolute(dest)
    var lookup=JSON.parse_string(FileAccess.get_file_as_string(project+"/state/conversion-cache/field-hunts/enemies.json"))
    var zones=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/travel/fields.json"))
    root.content_scale_size=Vector2i.ZERO
    root.add_child(stage)
    var sky=WorldEnvironment.new()
    sky.environment=Environment.new()
    sky.environment.background_mode=Environment.BG_COLOR
    sky.environment.background_color=Color("263143")
    sky.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    sky.environment.ambient_light_color=Color.WHITE
    sky.environment.ambient_light_energy=.85
    stage.add_child(sky)
    var light=DirectionalLight3D.new()
    light.rotation_degrees=Vector3(-48,-34,0)
    light.light_energy=.75
    stage.add_child(light)
    stage.add_child(camera)
    camera.fov=28
    camera.current=true
    var overlay=CanvasLayer.new()
    root.add_child(overlay)
    overlay.add_child(names)
    names.position=Vector2(12,10)
    names.add_theme_font_size_override("font_size",19)
    var rows={}
    var cards=[]
    for zone in zones:
        for encounter in zone.encounters:
            var spec=encounter.model
            var key=str(spec.nativeModelPath)
            if int(spec.nativeMaterialVariant)!=1: key+="@v%04d" % int(spec.nativeMaterialVariant)
            if rows.has(key): continue
            var binding=lookup[key]
            var scene=load(binding.animatedScene).instantiate()
            stage.add_child(scene)
            var rig: Skeleton3D=scene.get_node(scene.get_meta("skeleton_path"))
            var player: AnimationPlayer=scene.get_node(scene.get_meta("animation_player_path"))
            var bounds=AABB()
            for mesh in scene.find_children("*","MeshInstance3D",true,false):
                var box=mesh.global_transform*mesh.get_aabb()
                bounds=box if not bounds.has_volume() else bounds.merge(box)
            var focus=bounds.get_center()
            camera.position=focus+Vector3(1.0,0.48,0.85).normalized()*maxf(0.8,bounds.size.length()*1.65)
            camera.look_at(focus)
            var result={}
            for role in ["idle","defaultRelease","death","move","walk"]:
                var clip=str(binding.animations[role])
                if not player.has_animation(clip): issues.append(key+"/"+role); continue
                var anim=player.get_animation(clip)
                var a=pose(player,rig,clip,anim.length*.15)
                var b=pose(player,rig,clip,anim.length*.56)
                var changed=0
                for i in a.size():
                    if a[i].angle_to(b[i])>.02: changed+=1
                var loops=anim.loop_mode==Animation.LOOP_LINEAR
                if changed<2 or loops!=(role in ["idle","move","walk"]): issues.append(key+"/"+role+" invalid motion or looping")
                result[role]={"clip":clip,"seconds":anim.length,"loop":loops,"changedBones":changed}
            rows[key]={"name":encounter.name,"sourcePap":binding.sourcePap,"source":binding.locomotionSource,"playback":result}
            var tile=[]
            for fraction in [.15,.56]:
                var clip=binding.animations.move
                pose(player,rig,clip,player.get_animation(clip).length*fraction)
                names.text=str(encounter.name)+"　"+str(int(fraction*100))+"%"
                await RenderingServer.frame_post_draw
                await RenderingServer.frame_post_draw
                tile.append(root.get_texture().get_image())
            cards.append(tile)
            scene.queue_free()
            await process_frame
    if rows.size()!=4: issues.append("Expected four appearance variants")
    var first: Image=cards[0][0]
    var size=first.get_size()
    var montage=Image.create_empty(size.x*2,size.y*cards.size(),false,first.get_format())
    for y in cards.size():
        for x in 2: montage.blit_rect(cards[y][x],Rect2i(Vector2i.ZERO,size),Vector2i(x*size.x,y*size.y))
    if montage.save_png(dest+"/wildlife-locomotion.png")!=OK: issues.append("Could not save the montage")
    var evidence={"issues":issues,"rows":rows,"capture":"Two poses of the original combat forward loop taken from each game actor scene"}
    FileAccess.open(dest+"/wildlife-locomotion.json",FileAccess.WRITE).store_string(JSON.stringify(evidence,"  "))
    print("Native wildlife playback: ",rows.size()," appearances, issues ",issues)
    quit(0 if issues.is_empty() else 1)
