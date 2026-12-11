extends RefCounted

const SLOT_SUFFIX = {"head":"_met","body":"_top","hands":"_glv","legs":"_dwn","boots":"_sho","hair":"_hir"}
# Existing authored dungeon items use these TC shapes as their appearances.
const FIELD_LOOKS = {"field.woven-vest":"item.3003","field.quarry-guardcoat":"item.3005",
    "field.trail-boots":"item.3770.d9","field.nightwatch-band":"item.4091","field.ironridge-band":"item.4421"}
var directory := ""
var manifest: Dictionary = {}
var race_lookups: Dictionary={}

func configure(project: String,collection: String="quest-gear") -> void:
    directory=project.path_join("state/conversion-cache").path_join(collection)
    if FileAccess.file_exists(directory+"/manifest.json"):
        manifest=JSON.parse_string(FileAccess.get_file_as_string(directory+"/manifest.json"))

func dress(actor: Node3D,equipment: Dictionary,wardrobe: Dictionary) -> void:
    var look := equipment.duplicate()
    look.merge(wardrobe,true)
    var signature := JSON.stringify(look)
    if actor.get_meta("gear_signature","")==signature: return
    actor.set_meta("gear_signature",signature)
    var rigs=actor.find_children("*","Skeleton3D",true,false)
    if rigs.is_empty(): return
    var rig: Skeleton3D=rigs[0]
    var mounted:=actor.has_meta("riding_parent")
    if mounted: preload("FieldRider.gd").set_weapon_pose(actor,false)
    if actor.has_meta("equipped_arrow"): actor.remove_meta("equipped_arrow")
    for old in actor.get_meta("wardrobe_nodes",[]):
        if is_instance_valid(old): old.free()
    var added: Array = []
    var hidden: Dictionary = {}
    var displayed: Dictionary = {}
    var menu=int(actor.get_meta("native_asset_manifest",{}).get("character_menu_id",0))
    var local_directory=directory if menu==0 else directory.path_join("races/%d"%menu)
    var lookup=items_for(menu)
    for slot in look:
        var id: String = FIELD_LOOKS.get(look[slot],look[slot])
        if not lookup.has(id): continue
        var shape: Dictionary = lookup[id]
        var file: String = (directory if shape.get("sharedRigid",false) else local_directory)+"/scenes/"+id+".scn"
        var resource := load(file) as PackedScene
        if resource==null: continue
        var part := resource.instantiate() as Node3D
        if part.has_meta("bone"):
            var attached:Dictionary=shape.get("attachment",{})
            var bone: String=attached.get("bone",part.get_meta("bone"))
            if rig.find_bone(bone)<0:
                part.free()
                continue
            var quiver=part.get_node_or_null("NativeQuiver")
            if quiver!=null:
                var secondary: Dictionary=shape.get("secondaryAttachment",{})
                if secondary.is_empty() or rig.find_bone(secondary.bone)<0:
                    part.free()
                    continue
                quiver.owner=null
                for child in quiver.find_children("*","Node",true,false):
                    if child.owner==part: child.owner=quiver
                part.remove_child(quiver)
                added.append(_attach(rig,quiver,secondary.bone,secondary))
            added.append(_attach(rig,part,bone,attached))
            var arrow=part.find_child("NockedArrow",true,false)
            if arrow is MeshInstance3D: actor.set_meta("equipped_arrow",arrow)
        else:
            actor.add_child(part)
            for info in part.get_meta("extra_bones",[]):
                if rig.find_bone(info[0])>=0: continue
                var child:=rig.add_bone(info[0])
                rig.set_bone_parent(child,rig.find_bone(info[1]))
                rig.set_bone_rest(child,info[2])
                rig.reset_bone_pose(child)
            for mesh in part.find_children("*","MeshInstance3D",true,false):
                mesh.skeleton=mesh.get_path_to(rig)
            added.append(part)
        hidden[shape.slot]=true
        if shape.get("hideHair",false): hidden.hair=true
        for occupied in shape.get("occupied",[]): hidden[occupied]=true
        displayed[shape.slot]=id
    for child in actor.get_children():
        for slot in SLOT_SUFFIX:
            if str(child.name).ends_with(SLOT_SUFFIX[slot]): child.visible=not hidden.has(slot)
    var original_bones={}
    for attachment in actor.get_meta("native_asset_manifest",{}).get("attachments",[]):
        original_bones[attachment.bone]=true
    for weapon in rig.get_children():
        if weapon is BoneAttachment3D and not weapon.has_meta("equipped_weapon") and (weapon.name=="WeaponSocket" or original_bones.has(str(weapon.bone_name))):
            weapon.visible=not hidden.has("weapon")
    actor.set_meta("wardrobe_nodes",added)
    actor.set_meta("native_worn_items",displayed)
    if mounted: preload("FieldRider.gd").set_weapon_pose(actor,true)

func _attach(rig: Skeleton3D,part: Node3D,bone: String,attachment: Dictionary) -> BoneAttachment3D:
    var socket:=BoneAttachment3D.new()
    socket.set_meta("equipped_weapon",true)
    socket.bone_name=bone
    rig.add_child(socket)
    socket.add_child(part)
    if not attachment.is_empty():
        var t=attachment.offset
        var e=attachment.rotation_rad
        var rotation=Basis.from_euler(Vector3(e[0],e[1],e[2]),EULER_ORDER_ZYX)
        part.transform=Transform3D(rotation.scaled(Vector3.ONE*float(attachment.scale)),Vector3(t[0],t[1],t[2]))
    return socket

func items_for(menu: int) -> Dictionary:
    if menu==0: return manifest
    if not race_lookups.has(menu):
        var registry=directory.path_join("races/%d/manifest.json"%menu)
        race_lookups[menu]=JSON.parse_string(FileAccess.get_file_as_string(registry)) if FileAccess.file_exists(registry) else {}
    return race_lookups[menu]
