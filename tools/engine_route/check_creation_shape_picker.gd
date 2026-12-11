extends "check_creation_identities.gd"

func verify():
    var client=load("res://Main.gd").new()
    root.add_child(client)
    var project: String=client.project_root
    client.catalog=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/blackmage-v31.json"))
    client._show_create()
    client.panel.find_child("CustomizeAppearance",true,false).pressed.emit()
    var editor=client.appearance_panel
    var source=JSON.parse_string(FileAccess.get_file_as_string(project+"/evidence/client/creation/tc-creation-identities.json"))
    var failures=[]
    var faces=0
    var hairs=0
    for row in source.menus:
        if not (choose(editor.race,int(row.raceId)) and choose(editor.tribe,int(row.tribeId)) and choose(editor.gender,int(row.gender))):
            failures.append([row.sourceMenuId,"identity unavailable"])
            continue
        var seen={}
        for face in row.faces:
            editor.group.select(0)
            editor.group.item_selected.emit(0)
            var button=editor.grid.get_node_or_null("faceId_%d"%int(face.id))
            if button==null or button.disabled or button.icon==null:
                failures.append([row.sourceMenuId,face.id,"face unavailable"])
                continue
            button.pressed.emit()
            faces+=1
            editor.group.select(1)
            editor.group.item_selected.emit(1)
            var expected=[]
            for hair in row.hairs:
                if int(hair.requiredFaceId) in [0,int(face.id)]: expected.append(int(hair.id))
            var visible=[]
            for choice in editor.grid.get_children():
                var id=int(str(choice.name).trim_prefix("hairId_"))
                visible.append(id)
                seen[id]=true
                if choice.icon==null: failures.append([row.sourceMenuId,id,"missing portrait"])
            if visible!=expected or visible.is_empty():
                failures.append([row.sourceMenuId,face.id,"hair choices differ"])
                continue
            var last=int(expected.back())
            editor.grid.get_node("hairId_%d"%last).pressed.emit()
            if client.actors.preview.get_meta("appearance_hair")!=last or client.actors.preview.get_meta("appearance_face")!=int(face.id):
                failures.append([row.sourceMenuId,face.id,last,"preview mismatch"])
            await process_frame
        hairs+=seen.size()
    var passed=failures.is_empty() and faces==132 and hairs==1509
    var file=FileAccess.open(project+"/evidence/client/creation/shape-picker.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":passed,"faces":faces,"hairChoicesByIdentity":hairs,"errors":failures},"  "))
    file.close()
    quit(0 if passed else 1)
