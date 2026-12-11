extends SceneTree

func _initialize() -> void:
    call_deferred("verify")

func capture() -> Image:
    await process_frame
    await RenderingServer.frame_post_draw
    return root.get_texture().get_image()

func verify() -> void:
    var client=load("res://Main.gd").new()
    root.add_child(client)
    var project: String=client.project_root
    client.catalog=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/blackmage-v31.json"))
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    client._show_create()
    client.panel.find_child("CustomizeAppearance",true,false).pressed.emit()
    var editor=client.appearance_panel
    var player: AnimationPlayer=client.actors.preview.find_children("*","AnimationPlayer",true,false)[0]
    player.pause()
    for i in editor.group.item_count:
        if editor.group.get_item_metadata(i)=="hairHighlightColor":
            editor.group.select(i)
            editor.group.item_selected.emit(i)
            break
    var options=editor.grid.get_children()
    if options.size()<2:
        push_error("The native highlight palette is missing")
        quit(1)
        return
    var base: Image=await capture()
    var hair_color=editor.values.hairColor
    var contrasting: Button=options[1]
    var distance=-1.0
    for i in range(1,options.size()):
        var color=Color(editor.Colors.highlights[i-1].color)
        var delta=Vector3(color.r,color.g,color.b)-Vector3(Color(hair_color).r,Color(hair_color).g,Color(hair_color).b)
        if delta.length_squared()>distance:
            distance=delta.length_squared()
            contrasting=options[i]
    contrasting.pressed.emit()
    var tinted: Image=await capture()
    var chosen=editor.values.get("hairHighlightColor")
    var shader_match=false
    for mesh in client.actors.preview.find_children("*","MeshInstance3D",true,false):
        if mesh.mesh==null: continue
        for i in mesh.mesh.get_surface_count():
            var mat=mesh.get_surface_override_material(i)
            if mat is ShaderMaterial and mat.shader==preload("res://NativeHair.gdshader"):
                var actual: Color=mat.get_shader_parameter("highlight_swatch")
                shader_match=shader_match or actual.is_equal_approx(Color(chosen))
    options[0].pressed.emit()
    var restored: Image=await capture()
    var area=Rect2i(Vector2i(base.get_width()*.42,base.get_height()*.17),Vector2i(base.get_width()*.16,base.get_height()*.43))
    var first=base.get_region(area)
    var second=tinted.get_region(area)
    var last=restored.get_region(area)
    var changed=0
    var reversed=0
    for x in first.get_width():
        for y in first.get_height():
            var diff=first.get_pixel(x,y)-second.get_pixel(x,y)
            if maxf(absf(diff.r),maxf(absf(diff.g),absf(diff.b)))<0.12: continue
            changed+=1
            var residual=first.get_pixel(x,y)-last.get_pixel(x,y)
            if maxf(absf(residual.r),maxf(absf(residual.g),absf(residual.b)))<0.03: reversed+=1
    var passed=shader_match and changed>50 and reversed>changed*.75 and editor.values.get("hairHighlightColor")==null
    var output=project+"/evidence/client/creation/"
    var angles={}
    for button in editor.find_children("*","Button",true,false):
        if button.text not in ["正面","側面","背面"]: continue
        button.pressed.emit()
        angles[button.text]=client.preview_yaw-client.actors.preview.rotation.y
    passed=passed and angles.size()==3 and is_equal_approx(angles["正面"],0.0) and is_equal_approx(angles["側面"],PI/2) and is_equal_approx(angles["背面"],PI)
    tinted.save_png(output+"hair-highlights.png")
    var pair=Image.create_empty(first.get_width()*2,first.get_height(),false,first.get_format())
    pair.blit_rect(first,Rect2i(Vector2i.ZERO,first.get_size()),Vector2i.ZERO)
    pair.blit_rect(second,Rect2i(Vector2i.ZERO,second.get_size()),Vector2i(first.get_width(),0))
    pair.save_png(output+"hair-highlight-comparison.png")
    var file=FileAccess.open(output+"highlight-render.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":passed,"nativeSwatches":options.size()-1,"selected":chosen,"shaderMatchesSelection":shader_match,"changedPixels":changed,"restoredPixels":reversed,"viewAngles":angles},"  "))
    file.close()
    quit(0 if passed else 1)
