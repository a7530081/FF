extends Node3D

var ground: Dictionary = {}
var geometry: Node3D
var story_sky: Environment
var local_facing:=1

func build(project_root: String, quest: String, region_type: String = "job-trials") -> void:
    var cache := project_root.path_join("state/conversion-cache").path_join(region_type).path_join(quest)
    var manifest := cache.path_join("region.json")
    if not FileAccess.file_exists(manifest):
        push_error("缺少區域的原場景：" + quest)
        return
    var region = JSON.parse_string(FileAccess.get_file_as_string(manifest))
    if not region is Dictionary or not region.has("ground"):
        push_error("缺少區域的地形取樣：" + quest)
        return
    ground = region.ground
    local_facing=int(region.get("localFacing",1))
    var center := Vector3(region.center[0],region.center[1],region.center[2])
    geometry = preload("NativeScene.gd").new()
    if local_facing==-1: geometry.rotation.y=PI
    add_child(geometry)
    if region.has("lights"):
        var lighting=Node3D.new()
        lighting.name="NativeLayoutLights"
        geometry.add_child(lighting)
        preload("NativeEnvironment.gd").add_local_lights(lighting,region.lights,center)
    var packed=cache.path_join("field.scn" if region_type in ["field-hunts","sastasha"] else "forest.scn")
    if region_type in ["job-trials","field-hunts","sastasha"] and FileAccess.file_exists(packed):
        var source=load(packed).instantiate()
        geometry.add_child(source)
        geometry.loaded_instances=int(source.get_meta("native_instances"))
        return
    geometry.load_manifest(manifest,cache.path_join("models/model-lookup.json"),center,INF,region_type in ["field-hunts","story-battles","job-trials"])

func story_environment(host, quest: String,weather_file: String = "config/story/battle-weather.json") -> void:
    host.preview_light.light_energy=0.0
    if story_sky!=null:
        host.view_environment.environment=story_sky
        return
    var path: String=host.project_root.path_join(weather_file)
    var profile: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(path))[quest]
    var mid: Environment=host.preview_environment.duplicate(true)
    var fog: Array=profile.fog.fog_color.rgba
    var horizon=Color8(fog[0],fog[1],fog[2])
    mid.background_color=horizon
    mid.ambient_light_color=horizon.lightened(0.58)
    mid.ambient_light_energy=0.55*float(profile.sun.ambient_light_scale)
    var local_lights=geometry.has_node("NativeLayoutLights")
    if local_lights:
        # The game also adapts exposure in the cave. Lift the software ambient
        # fill so the models outside a light's radius remain legible.
        mid.ambient_light_color=horizon.lightened(0.8)
        mid.ambient_light_energy=1.45*float(profile.sun.ambient_light_scale)
        mid.tonemap_exposure=1.25
    var sunlight: Array=profile.sun.sunlight.rgba
    var color=Color8(sunlight[0],sunlight[1],sunlight[2])
    # The local ambient probes / cutscene lights run separately in the original.
    # Keep a soft key for this bounded encounter where the ENVB has no sun.
    var light=DirectionalLight3D.new()
    light.rotation=host.preview_light.rotation
    light.shadow_enabled=true
    light.light_color=color if color.v>0.05 else Color.WHITE
    light.light_energy=minf(0.8,float(profile.sun.sunlight.intensity)) if color.v>0.05 else (0.0 if local_lights else 0.42)
    add_child(light)
    preload("NativeEnvironment.gd").configure_town_fog(mid,quest,path)
    # These native sky domes are meshes. Godot's shared depth fog otherwise
    # covers the entire nebula even when fog_sky_affect is zero.
    if quest in ["70000","70495"]:
        mid.fog_enabled=false
    host.view_environment.environment=mid
    story_sky=mid

func height_at(x: float,z: float) -> float:
    if ground.is_empty(): return 0.0
    var width := int(ground["size"])
    var px := clampf(x*local_facing + float(ground.halfWidth),0,width-1)
    var pz := clampf(z*local_facing + float(ground.halfWidth),0,width-1)
    var ix := mini(floori(px),width-2)
    var iz := mini(floori(pz),width-2)
    var i := iz*width + ix
    return lerpf(lerpf(ground.heights[i],ground.heights[i+1],px-ix),
                 lerpf(ground.heights[i+width],ground.heights[i+width+1],px-ix),pz-iz)
