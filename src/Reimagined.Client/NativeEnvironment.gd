extends RefCounted

# Shadow budget for the Toto-Rak local lights. The source data flags 12 of its 16 local lights as
# shadow casters (BGShadowEnabled); drawing all of them cost 13.2 ms/frame versus 1.96 ms without
# (22,109 vs 674 draw calls). Only the SHADOW_BUDGET nearest flagged lights cast shadows at any
# moment. This is a performance approximation, not the original game's behaviour. Every light keeps
# its illumination and the source flag remains in the "source_shadow_enabled" meta.
const SHADOW_BUDGET := 2
const SHADOW_REEVALUATE_SECONDS := 0.25
# A light that currently casts keeps its slot unless a challenger is closer than 80% of its distance.
const SHADOW_HYSTERESIS := 0.8

class ShadowBudget extends Node:
    var elapsed := SHADOW_REEVALUATE_SECONDS

    func _process(delta: float) -> void:
        elapsed += delta
        if elapsed < SHADOW_REEVALUATE_SECONDS: return
        elapsed = 0.0
        var group := get_parent() as Node3D
        var camera := get_viewport().get_camera_3d()
        if group == null or camera == null or not group.is_visible_in_tree(): return
        var scored: Array = []
        for light in group.get_children():
            if light is Light3D and light.get_meta("source_shadow_enabled",false):
                var distance: float = light.global_position.distance_to(camera.global_position)
                scored.append({"light":light,"score":distance*(SHADOW_HYSTERESIS if light.shadow_enabled else 1.0)})
        scored.sort_custom(func(a,b): return a.score<b.score)
        for index in scored.size():
            scored[index].light.shadow_enabled = index < SHADOW_BUDGET

# The TC town ENVBs carry the original distance fog plus a marked 7.x height
# fog record. Godot Compatibility can reproduce a clear near field and a
# distance gradient. Its single gradient cannot reproduce both height layers.
static func configure_town_fog(environment: Environment, city: String, source_path: String) -> void:
    environment.fog_enabled = false
    if not FileAccess.file_exists(source_path):
        push_warning("Missing town daylight data: " + source_path)
        return
    var records = JSON.parse_string(FileAccess.get_file_as_string(source_path))
    if not records is Dictionary or not records.has(city):
        push_warning("Missing town daylight profile: " + city)
        return
    var fog: Dictionary = records[city].fog
    var height_fog: Dictionary = fog.get("dawntrail", {})
    var start := float(fog.start_distance)
    if height_fog.get("use_height_fog_update", false):
        start = float(height_fog.start_distance)
    var rgba: Array = fog.fog_color.rgba
    environment.fog_mode = Environment.FOG_MODE_DEPTH
    environment.fog_depth_begin = start
    environment.fog_depth_end = maxf(float(fog.fade_distance), start + 1.0)
    environment.fog_light_color = Color8(int(rgba[0]), int(rgba[1]), int(rgba[2]))
    environment.fog_light_energy = float(fog.fog_color.intensity)
    environment.fog_density = clampf(float(fog.blend), 0.0, 1.0)
    # The temporary sky already defines its own horizon. Mixing the entire
    # dome with the far fog would hide its gradient even on clear days.
    environment.fog_sky_affect = 0.0
    environment.fog_enabled = true

# Reuses original environment/light values. This is a renderer adapter candidate,
# not native SH convolution, intensity calibration, weather or attenuation parity.
static func configure(environment: Environment, parent: Node3D, center: Vector3,
        source_path: String, weather_slot: int = 1, time_seconds: float = 43200.0) -> Dictionary:
    if not FileAccess.file_exists(source_path):
        return {"error":"Missing source environment contract"}
    var source: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(source_path))
    var frames: Array = source.ambient.frames
    var selected: Dictionary = {}
    var distance := INF
    for frame in frames:
        if int(frame.weather_slot) != weather_slot:
            continue
        var delta: float = absf(float(frame.time_seconds)-time_seconds)
        if delta < distance:
            selected = frame
            distance = delta
    if selected.is_empty():
        return {"error":"Unsupported native AMB weather slot"}
    # Source local ENVB owner2 has native ambient scale1.2. Keep exact timeline
    # in the contract; this candidate uses the first owner while selection awaits.
    var ambient_scale := 1.0
    for timeline in source.environment.sections[0].timelines:
        if int(timeline.kind) == 0:
            ambient_scale = float(timeline.frames[0].ambient_light_scale)
    var l0 := Vector3(selected.red[0],selected.green[0],selected.blue[0])
    var maximum := maxf(l0.x,maxf(l0.y,l0.z))
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    if maximum > 0:
        # Conventional normalized real SH Y00. Higher bands remain preserved in
        # JSON; exact game's irradiance/convolution normalization is unverified.
        var color := Color(l0.x/maximum,l0.y/maximum,l0.z/maximum)
        environment.ambient_light_color = color.linear_to_srgb()
        environment.ambient_light_energy = maximum * 0.2820947918 * ambient_scale
    else:
        environment.ambient_light_energy = 0
    var disabled := 0
    if source.verified.sunlight_zero_in_all_local_sections:
        for light in parent.find_children("*","DirectionalLight3D",true,false):
            light.light_energy = 0
            disabled += 1
    var previous := parent.get_node_or_null("NativeSourceLights")
    if previous != null:
        parent.remove_child(previous)
        previous.queue_free()
    var group := Node3D.new()
    group.name = "NativeSourceLights"
    parent.add_child(group)
    var lights = add_local_lights(group,source.lights,center,true)
    var budget := ShadowBudget.new()
    budget.name = "ShadowBudget"
    group.add_child(budget)
    var report := {"source":source_path,"disabled_directional":disabled,
        "ambient_weather_slot":weather_slot,"ambient_keyframe_time":selected.time_seconds,
        "ambient_linear_l0":l0,"ambient_native_scale":ambient_scale,
        "candidate_ambient_energy":environment.ambient_light_energy,"local_lights":lights,
        "scope":source.candidate}
    group.set_meta("source_environment_report",report)
    return report

static func add_local_lights(group: Node3D, rows: Array, center: Vector3, budgeted: bool = false) -> Array:
    var lights: Array = []
    for item in rows:
        var native: Dictionary = item.native
        var type := int(native.LightType)
        if type not in [2,3]:
            continue
        var light: Light3D = OmniLight3D.new() if type == 2 else SpotLight3D.new()
        var matrix: Array = item.matrix
        var basis := Basis(Vector3(matrix[0],matrix[1],matrix[2]),
            Vector3(matrix[4],matrix[5],matrix[6]),Vector3(matrix[8],matrix[9],matrix[10]))
        light.transform = Transform3D(basis.orthonormalized(),Vector3(matrix[12],matrix[13],matrix[14])-center)
        var color: Dictionary = native.DiffuseColorHDRI
        light.light_color = Color(float(color.Red)/255.0,float(color.Green)/255.0,float(color.Blue)/255.0)
        light.light_energy = float(color.Intensity)
        light.shadow_enabled = bool(native.BGShadowEnabled)
        if budgeted:
            # The source flag stays in the metadata; ShadowBudget decides which lights actually cast.
            light.set_meta("source_shadow_enabled",light.shadow_enabled)
            light.shadow_enabled = false
        light.light_specular = 1.0 if bool(native.SpecularEnabled) else 0.0
        # Finite support for Godot only: inverse-square cutoff at .01 candidate
        # irradiance. This is explicitly not an exact radius from the game.
        var radius := sqrt(maxf(float(color.Intensity),0.0)/0.01)*float(native.RangeRate)
        radius = maxf(radius,0.01)
        if light is OmniLight3D:
            light.omni_range = radius
            light.omni_attenuation = float(native.Attenuation)
        else:
            light.spot_range = radius
            light.spot_attenuation = float(native.Attenuation)
            light.spot_angle = clampf(float(native.ConeDegree)*0.5,0.1,89.0)
            light.spot_angle_attenuation = float(native.AttenuationConeCoefficient)
        light.name = "NativeLight_"+str(item.id).get_file()
        light.set_meta("native_source",item)
        group.add_child(light)
        lights.append({"id":item.id,"candidate_godot_range":radius,"exact_native_radius":null})
    return lights
