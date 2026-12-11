extends SceneTree

const STARTERS={"THM":"starter","CNJ":"conjurer","MRD":"marauder","ARC":"archer"}

func _initialize() -> void:
    call_deferred("check")

func check() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var wardrobe=load("res://NativeWardrobe.gd").new()
    wardrobe.configure(project,"creation/job-outfits")
    var rows=[]
    var errors=[]
    for menu in 32:
        for job in STARTERS:
            var relative="creation/races/%d/%s.scn"%[menu,job] if menu else "c0101/player-%s.scn"%STARTERS[job]
            var actor:Node3D=load(project+"/state/conversion-cache/"+relative).instantiate()
            root.add_child(actor)
            var gear={}
            var slots=["head","body","hands","legs","boots","weapon"]
            if job=="ARC":slots.append("offhand")
            for slot in slots:gear[slot]="preview.%s.%s"%[job.to_lower(),slot]
            wardrobe.dress(actor,gear,{})
            var body:Node3D=actor.get_children().filter(func(n):return str(n.name).ends_with("_top"))[0]
            var rig:Skeleton3D=actor.find_children("*","Skeleton3D",true,false)[0]
            var ok=actor.get_meta("native_worn_items",{})==gear and not body.visible
            var bindings=0
            var weapons=0
            for node in actor.get_meta("wardrobe_nodes",[]):
                if node is BoneAttachment3D:
                    ok=ok and rig.find_bone(node.bone_name)>=0
                    for mesh in node.find_children("*","MeshInstance3D",true,false):
                        for i in mesh.mesh.get_surface_count():
                            var mat=mesh.mesh.surface_get_material(i)
                            ok=ok and mat is BaseMaterial3D and mat.albedo_texture!=null
                    weapons+=1
                else:
                    for mesh in node.find_children("*","MeshInstance3D",true,false):
                        ok=ok and mesh.skin!=null and mesh.get_node_or_null(mesh.skeleton)==rig
                        bindings+=1
            wardrobe.dress(actor,{},{})
            ok=ok and bindings>=5 and weapons==slots.size()-5 and body.visible and actor.get_meta("native_worn_items",{}).is_empty()
            if not ok:errors.append("%d:%s"%[menu,job])
            rows.append({"sourceMenuId":menu,"job":job,"armorMeshes":bindings,"texturedWeaponAttachments":weapons,"passed":ok})
            actor.free()
    var result={"passed":errors.is_empty(),"checked":rows.size(),"errors":errors,"rows":rows}
    FileAccess.open(project+"/evidence/client/creation/job-outfits/all-bindings.json",FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("TC creator outfit bindings: ",rows.size()," pairs, ",errors)
    quit(0 if errors.is_empty() else 1)
