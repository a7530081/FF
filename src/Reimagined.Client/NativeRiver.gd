extends RefCounted

static func apply(scene: Node3D,state: GLTFState,folder: String,rows: Array) -> void:
    var materials=state.get_materials()
    var overrides={}
    for source in rows:
        var river=ShaderMaterial.new()
        river.shader=preload("NativeRiver.gdshader")
        for name in ["wave","whitecap"]:
            var image=Image.load_from_file(folder.path_join(source[name]))
            image.generate_mipmaps()
            river.set_shader_parameter(name,ImageTexture.create_from_image(image))
        for keys in [["tint0","tint0"],["tint1","tint1"],["surfaceTint","surface_tint"]]:
            var rgb=source[keys[0]]
            river.set_shader_parameter(keys[1],Vector3(rgb[0],rgb[1],rgb[2]))
        river.set_shader_parameter("flow",float(source.flow))
        overrides[materials[int(source.index)].get_rid()]=river
    for node in scene.find_children("*","MeshInstance3D",true,false):
        for i in node.mesh.get_surface_count():
            var mat=node.mesh.surface_get_material(i)
            if mat!=null and overrides.has(mat.get_rid()):
                node.set_surface_override_material(i,overrides[mat.get_rid()])
