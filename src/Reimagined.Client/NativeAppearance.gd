extends RefCounted

const ORIGINAL={"face":"c0101f0001_fac","hair":"c0101h0001_hir"}
static var registered: Dictionary={}
static var packed_options:Dictionary={}
static var resources: Dictionary={}

static func options(row: int=0) -> Dictionary:
    if registered.has(row):return registered[row]
    var path=ProjectSettings.globalize_path("res://../../config/characters/appearance.json").simplify_path()
    if not FileAccess.file_exists(path):return {}
    var document=JSON.parse_string(FileAccess.get_file_as_string(path))
    if not document is Dictionary:return {}
    var choices=document.get("models",{}).get("c0101",{}) if row==0 else {}
    for identity in document.get("identities",[]):
        if int(identity.sourceMenuId)==row and identity.available:
            choices=identity
            break
    if choices.is_empty():return {}
    var mapped={}
    for kind in ORIGINAL:
        mapped[kind]=choices.get(kind+"Ids",[]).map(func(id):return int(id))
    registered[row]=mapped
    return mapped

static func apply(actor: Node3D,appearance: Dictionary) -> void:
    if not actor.has_meta("skeleton_path"):return
    var manifest:Dictionary=actor.get_meta("native_asset_manifest",{})
    if str(manifest.get("race_model","c0101"))!=appearance.get("modelRaceCode","c0101"):return
    var rig:Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
    var menu=int(manifest.get("character_menu_id",0))
    var root=ProjectSettings.globalize_path("res://../../state/conversion-cache/creation").simplify_path()
    var directory=root.path_join("appearance" if menu==0 else "races/%d/appearance"%menu)
    if not packed_options.has(menu):
        var inventory=directory.path_join("manifest.json")
        var decoded=JSON.parse_string(FileAccess.get_file_as_string(inventory)) if FileAccess.file_exists(inventory) else {}
        var found={}
        if decoded is Dictionary:
            for name in decoded:
                var bits=str(name).split("-")
                if bits.size()!=2 or not ORIGINAL.has(bits[0]):continue
                if not found.has(bits[0]):found[bits[0]]=[]
                found[bits[0]].append(int(bits[1]))
        packed_options[menu]=found if not found.is_empty() else manifest.get("shape_options",options(menu))
    var available:Dictionary=packed_options[menu]
    var names:Dictionary=manifest.get("shape_nodes",ORIGINAL)
    var defaults:Dictionary=manifest.get("shape_defaults",{"face":1,"hair":1})
    for kind in available:
        var id=int(appearance.get(kind+"Id",defaults[kind]))
        if not available[kind].any(func(valid):return int(valid)==id):id=int(defaults[kind])
        if actor.get_meta("appearance_"+kind,0)==id:continue
        var original=actor.get_node_or_null(names[kind])
        if original==null:continue
        var key="%d.%s-%d"%[menu,kind,id]
        if not resources.has(key):
            var path=directory.path_join("%s-%d.scn"%[kind,id])
            if not FileAccess.file_exists(path):continue
            if resources.size()>=32:resources.erase(resources.keys()[0])
            resources[key]=load(path)
        var part=resources[key].instantiate()
        for info in part.get_meta("extra_bones",[]):
            if rig.find_bone(info[0])>=0:continue
            var bone=rig.add_bone(info[0])
            rig.set_bone_parent(bone,rig.find_bone(info[1]))
            rig.set_bone_rest(bone,info[2])
            rig.reset_bone_pose(bone)
        var replacement:MeshInstance3D=part.find_children("*","MeshInstance3D",true,false)[0]
        var mesh:MeshInstance3D=original.find_children("*","MeshInstance3D",true,false)[0]
        for surface in mesh.get_surface_override_material_count():
            mesh.set_surface_override_material(surface,null)
        mesh.mesh=replacement.mesh
        mesh.skin=replacement.skin
        mesh.set_meta("appearance_part",kind)
        mesh.set_meta("native_appearance_id",id)
        mesh.set_meta("native_appearance_path",part.get_meta("native_path"))
        actor.set_meta("appearance_"+kind,id)
        part.free()
