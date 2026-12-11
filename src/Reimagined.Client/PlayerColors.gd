extends RefCounted

const Surface=preload("PlayerSkin.gdshader")
const DEFAULT={"modelRaceCode":"c0101","raceId":1,"tribeId":1,"gender":0,"faceId":1,"hairId":1,"skinTone":"#CAC2B0","hairColor":"#423627","eyeColor":"#998C70"}
static var data: Dictionary={}
static var directory: String
static var textures: Dictionary={}
static var variants: Dictionary={}
static var highlights: Array=[]

static func configure(project: String) -> void:
    if not data.is_empty(): return
    directory=project.path_join("state/conversion-cache/creation/appearance/colors")
    var path=directory.path_join("palette.json")
    if FileAccess.file_exists(path): data=JSON.parse_string(FileAccess.get_file_as_string(path))
    var highlight_path=directory.path_join("highlights.json")
    if FileAccess.file_exists(highlight_path): highlights=JSON.parse_string(FileAccess.get_file_as_string(highlight_path)).swatches

static func _texture(file: String) -> Texture2D:
    if not textures.has(file):
        var image=Image.load_from_file(directory.path_join(file))
        image.generate_mipmaps()
        textures[file]=ImageTexture.create_from_image(image)
    return textures[file]

static func swatches(appearance: Dictionary) -> Dictionary:
    var identity=preload("CreationIdentities.gd").resolve(appearance)
    return data.get("palettes",{}).get(str(int(identity.get("sourceMenuId",0))),{})

static func apply(actor: Node3D,appearance: Dictionary) -> void:
    if data.is_empty(): return
    var signature=[appearance.get("faceId",1),appearance.get("hairId",1)]
    for key in ["skinTone","hairColor","eyeColor"]: signature.append(appearance.get(key,DEFAULT[key]))
    signature.append(actor.get_meta("gear_signature",""))
    signature.append(appearance.get("hairHighlightColor"))
    if actor.get_meta("displayed_customization",[])==signature: return
    var channels={}
    for instance in actor.find_children("*","MeshInstance3D",true,false):
        if instance.mesh==null: continue
        for i in instance.mesh.get_surface_count():
            var base=instance.mesh.surface_get_material(i)
            if not base is BaseMaterial3D: continue
            var name=str(base.resource_name).get_file().get_basename()
            var row=data.materials.get(name)
            if row==null and instance.get_meta("appearance_part","")=="hair" and not preload("NativeHair.gd").descriptor_for(name).is_empty():
                row={"channel":"hairColor"}
            if row==null and instance.get_meta("appearance_part","")=="hair" and "_hir_" in name:
                row={"channel":"hairColor"}
            if not row is Dictionary: continue
            var hex=appearance.get(row.channel,DEFAULT[row.channel])
            var key="%d:%s"%[base.get_instance_id(),hex]
            var highlight=appearance.get("hairHighlightColor")
            if row.channel=="hairColor" and highlight!=null: key+=":"+str(highlight)
            if not variants.has(key):
                if variants.size()>=192: variants.erase(variants.keys()[0])
                if row.channel=="hairColor":
                    variants[key]=preload("NativeHair.gd").material(base,Color(hex),Color(highlight) if highlight!=null else Color(hex))
                else:
                    var surface=ShaderMaterial.new()
                    surface.shader=Surface
                    surface.set_shader_parameter("source_base",_texture(row.base))
                    surface.set_shader_parameter("original_mask",_texture(row.mask))
                    surface.set_shader_parameter("swatch",Color(hex))
                    surface.set_shader_parameter("iris",row.channel=="eyeColor")
                    variants[key]=surface
            instance.set_surface_override_material(i,variants[key])
            channels[row.channel]=hex
    actor.set_meta("displayed_customization",signature)
    actor.set_meta("native_color_channels",channels)
