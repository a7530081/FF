extends RefCounted

# Builds an actual source actor from converted MDL palettes and evaluated PAP FBX.
# The renderer remains a candidate, with native shader fidelity tracked separately.
static func build(config: Dictionary, parent: Node) -> Node3D:
    var imported := import_fbx(config["animations"][config.get("rig_clip","move_forward")])
    if imported == null:
        return null
    var actor := Node3D.new()
    actor.name = "NativePlayer"
    parent.add_child(actor)
    imported.name = "Rig"
    actor.add_child(imported)
    var skeleton: Skeleton3D = imported.find_children("*", "Skeleton3D")[0]
    var player: AnimationPlayer = imported.find_children("*", "AnimationPlayer")[0]
    player.name = "AnimationPlayer"
    var manifest := {"parts": [], "attachments": [], "partial_skeletons": [], "clips": {}, "native_shader_complete": false}
    manifest["appearance_items"] = config.get("appearance_items", {})
    if config.has("npc_manifest"):
        manifest.merge(config.npc_manifest)
    if config.has("action_sequences"):
        manifest["action_sequences"] = config.action_sequences
    for partial in config.get("partial_skeletons", []):
        var merged := merge_skeleton(partial, skeleton, actor)
        if merged.has("error"):
            push_error(str(merged))
            actor.queue_free()
            return null
        manifest["partial_skeletons"].append(merged)
    for part in config["parts"]:
        var result := attach_part(part, skeleton, actor)
        if result.has("error"):
            push_error(str(result))
            actor.queue_free()
            return null
        manifest["parts"].append(result)
    for attachment in config.get("attachments", []):
        var bone_index := skeleton.find_bone(attachment["bone"])
        if bone_index < 0:
            push_error("Unknown attachment bone " + attachment["bone"])
            actor.queue_free()
            return null
        var document := GLTFDocument.new()
        var state := GLTFState.new()
        if document.append_from_file(attachment["model"], state) != OK:
            actor.queue_free()
            return null
        var socket := BoneAttachment3D.new()
        socket.name = "WeaponSocket"
        socket.bone_name = attachment["bone"]
        skeleton.add_child(socket)
        var equipment := document.generate_scene(state)
        socket.add_child(equipment)
        if attachment.has("offset"):
            var offset: Array = attachment.offset
            var radians: Array = attachment.rotation_rad
            var rotation := Basis.from_euler(Vector3(radians[0],radians[1],radians[2]), EULER_ORDER_ZYX)
            equipment.transform = Transform3D(rotation.scaled(Vector3.ONE * float(attachment.scale)),
                                              Vector3(offset[0],offset[1],offset[2]))
        manifest["attachments"].append(attachment)
    for library in player.get_animation_library_list():
        player.remove_animation_library(library)
    var animations := AnimationLibrary.new()
    for clip in config["animations"]:
        var animation_scene := import_fbx(config["animations"][clip])
        if animation_scene == null:
            actor.queue_free()
            return null
        var source_player: AnimationPlayer = animation_scene.find_children("*", "AnimationPlayer")[0]
        var source_animation: Animation = source_player.get_animation(source_player.get_animation_list()[0])
        var animation: Animation = source_animation.duplicate(true)
        if clip in config.get("retarget_clips",[]):
            var source_rig: Skeleton3D = animation_scene.find_children("*","Skeleton3D")[0]
            _retarget_shared_clip(animation,source_rig,skeleton)
        var imported_length := animation.length
        var final_key := 0.0
        for track in range(animation.get_track_count()):
            var count := animation.track_get_key_count(track)
            if count:
                final_key = maxf(final_key, animation.track_get_key_time(track, count - 1))
        # Preserve actual exported key timestamps when the FBX take range is empty.
        animation.length = maxf(animation.length, final_key)
        var plays_once = clip.begins_with("jump_") or clip.begins_with("cast_release") or clip == "cast_start" or clip in config.get("one_shots",[])
        animation.loop_mode = Animation.LOOP_NONE if plays_once else Animation.LOOP_LINEAR
        animations.add_animation(clip, animation)
        manifest["clips"][clip] = {"source": config["animations"][clip], "tracks": animation.get_track_count(), "imported_take_length": imported_length, "duration": animation.length, "last_key": final_key}
        animation_scene.free()
    player.add_animation_library("", animations)
    manifest["bone_count"] = skeleton.get_bone_count()
    actor.set_meta("native_asset_manifest", manifest)
    actor.set_meta("animation_player_path", actor.get_path_to(player))
    actor.set_meta("skeleton_path", actor.get_path_to(skeleton))
    player.play("idle")
    return actor

# Shared weapon PAPs carry local translations from their source body. Preserve
# the destination bone lengths and rest axes, including through unkeyed joints.
static func _retarget_shared_clip(clip: Animation, source: Skeleton3D, target: Skeleton3D) -> void:
    for i in range(clip.get_track_count()-1,-1,-1):
        var path:=clip.track_get_path(i)
        if path.get_subname_count()!=1: continue
        var bone:=path.get_subname(0)
        var from:=source.find_bone(bone)
        var to:=target.find_bone(bone)
        if from<0 or to<0:
            clip.remove_track(i)
            continue
        var from_rest:=source.get_bone_rest(from)
        var to_rest:=target.get_bone_rest(to)
        var correction:=to_rest.basis.get_rotation_quaternion()*from_rest.basis.get_rotation_quaternion().inverse()
        var ratio:=1.0
        if from_rest.origin.length()>.0001 and to_rest.origin.length()>.0001:
            ratio=to_rest.origin.length()/from_rest.origin.length()
        for key in clip.track_get_key_count(i):
            var v=clip.track_get_key_value(i,key)
            match clip.track_get_type(i):
                Animation.TYPE_POSITION_3D:
                    clip.track_set_key_value(i,key,to_rest.origin+correction*(v-from_rest.origin)*ratio)
                Animation.TYPE_ROTATION_3D:
                    clip.track_set_key_value(i,key,(correction*v).normalized())
                Animation.TYPE_SCALE_3D:
                    clip.track_set_key_value(i,key,to_rest.basis.get_scale()*(v/from_rest.basis.get_scale()))

static func import_fbx(path: String) -> Node3D:
    var document := FBXDocument.new()
    var state := FBXState.new()
    var status := document.append_from_file(path, state)
    if status != OK:
        push_error("FBX import failed " + path + " code " + str(status))
        return null
    return document.generate_scene(state)

static func merge_skeleton(path: String, target: Skeleton3D, parent: Node3D) -> Dictionary:
    var scene := import_fbx(path)
    if scene == null:
        return {"error": "partial skeleton import failed", "path": path}
    parent.add_child(scene)
    var source: Skeleton3D = scene.find_children("*", "Skeleton3D")[0]
    var added: Array[int] = []
    for index in range(source.get_bone_count()):
        if target.find_bone(source.get_bone_name(index)) < 0:
            target.add_bone(source.get_bone_name(index))
            added.append(index)
    for source_index in added:
        var target_index := target.find_bone(source.get_bone_name(source_index))
        var parent_index := source.get_bone_parent(source_index)
        if parent_index >= 0:
            target.set_bone_parent(target_index, target.find_bone(source.get_bone_name(parent_index)))
        target.set_bone_rest(target_index, source.get_bone_rest(source_index))
        target.set_bone_pose_position(target_index, source.get_bone_rest(source_index).origin)
        target.set_bone_pose_rotation(target_index, source.get_bone_rest(source_index).basis.get_rotation_quaternion())
        target.set_bone_pose_scale(target_index, source.get_bone_rest(source_index).basis.get_scale())
    var source_count := source.get_bone_count()
    scene.free()
    return {"path": path, "source_bones": source_count, "new_bones": added.size()}

static func attach_part(entry: Dictionary, skeleton: Skeleton3D, parent: Node3D) -> Dictionary:
    var document := GLTFDocument.new()
    var state := GLTFState.new()
    if document.append_from_file(entry["model"], state) != OK:
        return {"error": "model import failed", "path": entry["model"]}
    var model := document.generate_scene(state)
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(entry["skin"]))
    model.name = String(data["nativePath"]).get_file().get_basename()
    parent.add_child(model)
    var instance: MeshInstance3D = model.find_children("*", "MeshInstance3D")[0]
    var source_mesh: ArrayMesh = instance.mesh
    var mesh := ArrayMesh.new()
    var missing: Array[String] = []
    var terminal_bones:Dictionary={}
    var influence_count := 0
    var deformers: Array = []
    for path in entry.get("deformers", []):
        deformers.append(make_deformer(path, skeleton))
    for part in data["parts"]:
        var hidden = entry.get("hide_attributes",[]).any(func(a): return a in part.get("nativeAttributes",[]))
        if hidden: continue
        if entry.has("attribute_prefix"):
            var excluded = false
            for attribute in part.get("nativeAttributes",[]):
                if str(attribute).begins_with(entry.attribute_prefix) and str(attribute).length() == str(entry.attribute_prefix).length()+1:
                    var bit: int = str(attribute).unicode_at(str(attribute).length()-1) - 97
                    if bit >= 0 and bit < 10 and (int(entry.attribute_mask) & (1 << bit)) == 0: excluded = true
            if excluded: continue
        var surface := int(part["primitive"])
        var arrays: Array = source_mesh.surface_get_arrays(surface)
        var bones := PackedInt32Array()
        var weights := PackedFloat32Array()
        var palette: Array = part["bones"]
        for index in range(part["joints"].size()):
            var weight := float(part["weights"][index])
            var name: String = palette[int(part["joints"][index])]
            var joint := skeleton.find_bone(name)
            if joint<0 and weight>0.0 and entry.get("kind")=="hair" and (name.begins_with("e_") or name.begins_with("c_")):
                # Some legacy hair palettes weight terminal/helper names absent from their own SKLB.
                var joint_name="j_"+name.substr(2)
                joint=skeleton.find_bone(joint_name)
                if joint>=0:terminal_bones[name]=joint_name
            if joint < 0 and weight > 0.0 and not missing.has(name):
                missing.append(name)
            bones.append(maxi(0, joint))
            weights.append(weight)
            if weight > 0.0:
                influence_count += 1
        arrays[Mesh.ARRAY_BONES] = bones
        arrays[Mesh.ARRAY_WEIGHTS] = weights
        for stage in deformers:
            apply_deformer(arrays,bones,weights,stage)
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
        var material = source_mesh.surface_get_material(surface)
        var colors: Dictionary = entry.get("colors",{})
        if material is BaseMaterial3D and not colors.is_empty():
            var name = str(material.resource_name).to_lower()
            var channel = ""
            if "_hir_" in name: channel = "hair"
            elif "_iri_" in name: channel = "eyes"
            elif "_fac_" in name or ("/material/mt_c" in name and "b000" in name): channel = "skin"
            if colors.has(channel):
                material = material.duplicate()
                material.albedo_color = Color(str(colors[channel]))
        mesh.surface_set_material(mesh.get_surface_count()-1,material)
    if missing.size():
        model.free()
        return {"error": "missing weighted bones", "bones": missing, "path": data["nativePath"]}
    var binding := Skin.new()
    for bone in range(skeleton.get_bone_count()):
        binding.add_bind(bone, skeleton.get_bone_global_rest(bone).affine_inverse())
    instance.mesh = mesh
    instance.skin = binding
    instance.skeleton = instance.get_path_to(skeleton)
    instance.custom_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 5, 6))
    return {"native_path": data["nativePath"], "surfaces": mesh.get_surface_count(), "weighted_influences": influence_count, "missing_bones": missing, "pbd":entry.get("deformers",[]),"terminalBones":terminal_bones}

static func make_deformer(path: String, skeleton: Skeleton3D) -> Dictionary:
    var native: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
    var transforms := []
    var normal_matrices := []
    for index in range(skeleton.get_bone_count()):
        var bone := index
        while bone >= 0 and not native.has(str(skeleton.get_bone_name(bone))):
            bone = skeleton.get_bone_parent(bone)
        var transform := Transform3D.IDENTITY
        if bone >= 0:
            var m: Array = native[str(skeleton.get_bone_name(bone))]
            var basis := Basis(Vector3(m[0],m[4],m[8]),Vector3(m[1],m[5],m[9]),Vector3(m[2],m[6],m[10]))
            transform = Transform3D(basis, Vector3(m[3],m[7],m[11]))
        transforms.append(transform)
        normal_matrices.append(transform.basis.inverse().transposed())
    return {"transforms":transforms,"normals":normal_matrices}

static func apply_deformer(arrays: Array, bones: PackedInt32Array, weights: PackedFloat32Array, stage: Dictionary) -> void:
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
    var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT] if arrays[Mesh.ARRAY_TANGENT] != null else PackedFloat32Array()
    for i in range(vertices.size()):
        var position := Vector3.ZERO
        var normal := Vector3.ZERO
        var tangent := Vector3.ZERO
        var direction := Vector3.ZERO
        if tangents.size(): direction = Vector3(tangents[4*i], tangents[4*i+1], tangents[4*i+2])
        for n in range(8):
            var joint := bones[i*8+n]
            var weight := weights[i*8+n]
            if weight <= 0: continue
            var transform: Transform3D = stage.transforms[joint]
            position += (transform * vertices[i]) * weight
            normal += (stage.normals[joint] * normals[i]) * weight
            if tangents.size(): tangent += (transform.basis * direction) * weight
        vertices[i] = position
        normals[i] = normal.normalized()
        if tangents.size():
            tangent = tangent.normalized()
            tangents[4*i] = tangent.x
            tangents[4*i+1] = tangent.y
            tangents[4*i+2] = tangent.z
    arrays[Mesh.ARRAY_VERTEX] = vertices
    arrays[Mesh.ARRAY_NORMAL] = normals
    if tangents.size(): arrays[Mesh.ARRAY_TANGENT] = tangents
