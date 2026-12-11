extends SceneTree

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var row=str(OS.get_cmdline_user_args()[0])
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var directory=project.path_join("state/conversion-cache/creation/races").path_join(row)
    var recipe:Dictionary
    var scenes=directory
    if row=="0":
        directory=project.path_join("state/conversion-cache/creation/appearance")
        scenes=project.path_join("state/conversion-cache/c0101")
        recipe=JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("converted-options.json")))
        recipe.merge({"appearance":JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("manifest.json"))),
            "defaultFaceId":1,"defaultHairId":1,"modelRaceCode":"c0101",
            "scenes":{"THM":"player-starter.scn","CNJ":"player-conjurer.scn","MRD":"player-marauder.scn","ARC":"player-archer.scn"}})
    else:recipe=JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("manifest.json")))
    var folder=project.path_join("evidence/client/creation/races").path_join(row)
    DirAccess.make_dir_recursive_absolute(folder)
    var camera=Camera3D.new()
    root.add_child(camera)
    camera.environment=Environment.new()
    camera.environment.background_mode=Environment.BG_COLOR
    camera.environment.background_color=Color("28313b")
    camera.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color=Color("d9e3eb")
    camera.environment.ambient_light_energy=.82
    var light=DirectionalLight3D.new()
    root.add_child(light)
    light.rotation_degrees=Vector3(-40,-20,0)
    light.light_energy=.95
    var jobs={}
    var ok=true
    preload("res://PlayerColors.gd").configure(project)
    var sheet=Image.create_empty(160*8,140*ceili(recipe.hairIds.size()/8.0),false,Image.FORMAT_RGB8)
    var gallery_ids=[]
    for job in ["THM","CNJ","MRD","ARC"]:
        var player=load(scenes.path_join(recipe.scenes[job])).instantiate()
        root.add_child(player)
        var meta:Dictionary=player.get_meta("native_asset_manifest")
        var rig:Skeleton3D=player.get_node(player.get_meta("skeleton_path"))
        var anim:AnimationPlayer=player.get_node(player.get_meta("animation_player_path"))
        anim.play("idle",0,0)
        anim.seek(.16,true)
        await process_frame
        var bound=true
        for component in meta.parts:bound=bound and component.missing_bones.is_empty() and component.weighted_influences>0
        var variants=[]
        for kind in ["face","hair"]:
            for id in recipe[kind+"Ids"]:
                var look={"modelRaceCode":recipe.modelRaceCode,"faceId":int(recipe.defaultFaceId),"hairId":int(recipe.defaultHairId)}
                look[kind+"Id"]=int(id)
                if kind=="hair":
                    var required=int(recipe.requiredFaces.get(str(int(id)),0))
                    if required:look.faceId=required
                else:
                    var compatible=recipe.hairIds.filter(func(h):return int(recipe.requiredFaces.get(str(int(h)),0)) in [0,look.faceId])
                    if compatible.is_empty():
                        ok=false
                        print("Missing hair for ",row," face ",id)
                        continue
                    look.hairId=int(compatible[0])
                preload("res://NativeAppearance.gd").apply(player,look)
                var holder=player.get_node(meta.get("shape_nodes",preload("res://NativeAppearance.gd").ORIGINAL)[kind])
                var changed:MeshInstance3D=holder.find_children("*","MeshInstance3D",true,false)[0]
                var source=recipe.appearance["%s-%d"%[kind,int(id)]]
                var matches=changed.get_meta("native_appearance_path","")==source.source and changed.get_meta("native_appearance_id",0)==int(id) and changed.mesh.get_faces().size()/3==int(source.triangles)
                for i in changed.skin.get_bind_count(): matches=matches and rig.find_bone(changed.skin.get_bind_name(i))>=0
                if kind=="hair" and job=="THM":
                    preload("res://PlayerColors.gd").apply(player,look)
                    var head_id=rig.find_bone("j_kao")
                    var posed=rig.get_bone_global_pose(head_id)*rig.get_bone_global_rest(head_id).affine_inverse()
                    var box:AABB=rig.global_transform*posed*changed.mesh.get_aabb()
                    var center=box.get_center()
                    var aim=.5*maxf(box.size.y,box.size.x/.95)
                    var reach=maxf(.24,aim*1.5)/tan(deg_to_rad(22.0))+.6*box.size.z
                    camera.fov=44
                    camera.position=center+Vector3(.44,.10,1).normalized()*reach
                    camera.look_at(center)
                    await process_frame
                    await RenderingServer.frame_post_draw
                    var img=root.get_texture().get_image()
                    var width=roundi(img.get_height()*160.0/140)
                    var cut=img.get_region(Rect2i((img.get_width()-width)/2,0,width,img.get_height()))
                    cut.resize(160,140,Image.INTERPOLATE_LANCZOS)
                    cut.convert(Image.FORMAT_RGB8)
                    var n=gallery_ids.size()
                    sheet.blit_rect(cut,Rect2i(0,0,160,140),Vector2i(160*(n%8),140*(n/8)))
                    gallery_ids.append(int(id))
                variants.append({"kind":kind,"id":int(id),"face":look.faceId,"hair":look.hairId,"matches":matches})
                ok=ok and matches
        preload("res://NativeAppearance.gd").apply(player,{"modelRaceCode":recipe.modelRaceCode,
            "faceId":recipe.defaultFaceId,"hairId":recipe.defaultHairId})
        var clip={"THM":"cast_release","CNJ":"cast_release","MRD":"action_31_cbbm_ws_h02","ARC":"action_97_cbbp_u_ws_s09"}[job]
        if not anim.has_animation(clip):
            print("Missing expected job motion ",job,clip)
            ok=false
            clip="idle"
        anim.play("idle",0,0)
        anim.seek(.2,true)
        await process_frame
        var head=rig.to_global(rig.get_bone_global_pose(rig.find_bone("j_kao")).origin)
        camera.fov=36
        camera.position=Vector3(.85*head.y,head.y*.92,head.y*1.77)
        camera.look_at(Vector3(0,head.y*.62,0))
        anim.play(clip,0,0)
        anim.seek(.52,true)
        await process_frame
        var bounds=AABB()
        var first=true
        var meshes=player.find_children("*","MeshInstance3D",true,false)
        for instance in meshes:
            var posed=instance.bake_mesh_from_current_skeleton_pose() if instance.skin!=null else instance.mesh
            if posed==null:continue
            var box:AABB=instance.global_transform*posed.get_aabb()
            bounds=box if first else bounds.merge(box)
            first=false
        var center=bounds.get_center()
        var reach=1.25*maxf(bounds.size.y,bounds.size.x/(900.0/700.0))*.5/tan(deg_to_rad(camera.fov*.5))+bounds.size.z*.48
        camera.position=center+Vector3(.31,.09,1).normalized()*reach
        camera.look_at(center)
        await RenderingServer.frame_post_draw
        var shot=job+".png"
        var image=root.get_texture().get_image()
        var distinct={}
        for x in range(int(image.get_width()*.25),int(image.get_width()*.75),8):
            for y in range(int(image.get_height()*.18),int(image.get_height()*.9),8):
                distinct[image.get_pixel(x,y).to_html(false)]=true
        ok=ok and bound and head.y>.25 and head.y<4 and meshes.size()>=7 and image.save_png(folder.path_join(shot))==OK and distinct.size()>75
        jobs[job]={"jobScene":recipe.scenes[job],"rig":meta.get("native_base_rig","chara/human/c0101/skeleton/base/b0001/skl_c0101b0001.sklb"),"bones":rig.get_bone_count(),
            "headdressHeight":head.y,"sourceMenuId":meta.get("character_menu_id",0),"meshes":meshes.size(),"skinBindings":bound,
            "optionChecks":variants,"played":anim.current_animation,"sampleColors":distinct.size(),"image":shot}
        player.free()
    ok=ok and gallery_ids.size()==recipe.hairIds.size() and sheet.save_jpg(folder.path_join("hairstyles.jpg"),.93)==OK
    var report={"passed":ok,"row":int(row),"gpu":RenderingServer.get_video_adapter_name(),"jobs":jobs,"hairGalleryOrder":gallery_ids}
    for path in [directory.path_join("render-check.json"),folder.path_join("render-check.json")]:
        FileAccess.open(path,FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    if ok and row=="0":
        FileAccess.open(directory.path_join("verified-options.json"),FileAccess.WRITE).store_string(JSON.stringify({"faceIds":recipe.faceIds,"hairIds":recipe.hairIds},"  "))
    print("RACE RENDER ",row," ",ok)
    quit(0 if ok else 1)
