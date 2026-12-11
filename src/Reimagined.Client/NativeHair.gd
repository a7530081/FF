extends RefCounted

const Surface=preload("NativeHair.gdshader")
static var surfaces:Dictionary={}
static var textures:Dictionary={}
static var root_path:String=""
static var loaded_groups:Dictionary={}

static func texture(native:String) -> Texture2D:
    if not textures.has(native):
        var image=Image.load_from_file(root_path.path_join(native))
        if image==null:return null
        image.generate_mipmaps()
        if textures.size()>=48: textures.erase(textures.keys()[0])
        textures[native]=ImageTexture.create_from_image(image)
    return textures[native]

static func descriptor_for(name:String) -> Dictionary:
    if root_path.is_empty():
        root_path=ProjectSettings.globalize_path("res://../..").simplify_path()
        var file=root_path.path_join("state/conversion-cache/creation/appearance/hair-materials.json")
        if FileAccess.file_exists(file):surfaces=JSON.parse_string(FileAccess.get_file_as_string(file))
    if not surfaces.has(name):
        var directory=root_path.path_join("state/conversion-cache/creation/races")
        for group in DirAccess.get_directories_at(directory):
            if loaded_groups.has(group):continue
            var path=directory.path_join(group+"/appearance/hair-materials.json")
            if FileAccess.file_exists(path):
                surfaces.merge(JSON.parse_string(FileAccess.get_file_as_string(path)))
                loaded_groups[group]=true
    return surfaces.get(name,{})

static func material(base:BaseMaterial3D,swatch:Color,highlight:Color) -> Material:
    var descriptor=descriptor_for(base.resource_name.get_file().get_basename())
    if not descriptor.is_empty():
        var normal=texture(descriptor.normal)
        var mask=texture(descriptor.mask)
        if normal!=null and mask!=null:
            var result=ShaderMaterial.new()
            result.shader=Surface
            result.set_shader_parameter("source_normal",normal)
            result.set_shader_parameter("source_mask",mask)
            result.set_shader_parameter("coverage_cutoff",descriptor.alphaThreshold)
            result.set_shader_parameter("diffuse_multiplier",Vector3(descriptor.diffuseMultiplier[0],descriptor.diffuseMultiplier[1],descriptor.diffuseMultiplier[2]))
            result.set_shader_parameter("swatch",swatch)
            result.set_shader_parameter("highlight_swatch",highlight if descriptor.get("supportsHighlights",false) else swatch)
            return result
    var fallback=base.duplicate()
    fallback.albedo_color=swatch
    return fallback
