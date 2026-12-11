extends SceneTree

class Ground extends Node3D:
    func height_at(_x: float, _z: float) -> float:
        return 0.0

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var project = ProjectSettings.globalize_path("res://../..").simplify_path()
    var manifest_path = project.path_join("state/conversion-cache/audio/mount-effects/bindings.json")
    var manifest = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
    var world := Ground.new()
    root.add_child(world)
    var camera := Camera3D.new()
    world.add_child(camera)
    camera.position = Vector3(0, 1, 2)
    camera.make_current()
    var effects = preload("res://FieldMountEffects.gd").new()
    world.add_child(effects)
    effects.configure(project)
    var capture := AudioEffectCapture.new()
    capture.buffer_length = 1.0
    var effect_index = AudioServer.get_bus_effect_count(0)
    AudioServer.add_bus_effect(0, capture)
    var person = {"id":"driver","driver":null,"mountId":0,"x":0.0,"z":0.0,"altitude":0.0}
    effects.sync([person], world)
    var results = {}
    var passed = true
    for mount_id in [15,222,247,318]:
        for action in ["call","bye"]:
            var key = "%d-%s" % [mount_id,action]
            var before = effects.played.count(key)
            person.mountId = mount_id if action=="call" else 0
            capture.clear_buffer()
            effects.sync([person], world)
            effects.sync([person], world)
            await create_timer(0.45).timeout
            var frames = capture.get_buffer(capture.get_frames_available())
            var energy = 0.0
            for frame in frames:
                energy += frame.length_squared()
            var rms = sqrt(energy / maxf(1.0, frames.size()*2.0))
            var voices = effects.get_children()
            var ok = effects.played.count(key)==before+1 and voices.size()==1 and frames.size()>0 and rms>0.0001
            if voices.size()==1:
                ok = ok and voices[0].stream==effects.sounds.get(key) and voices[0].playing
                voices[0].stop()
                voices[0].queue_free()
            var path = manifest_path.get_base_dir().path_join(manifest[key].file)
            ok = ok and FileAccess.get_sha256(path)==manifest[key].sha256
            results[key] = {"passed":ok,"mixedFrames":frames.size(),"mixedRms":rms,"sha256":manifest[key].sha256}
            passed = passed and ok
            await create_timer(0.15).timeout
    AudioServer.remove_bus_effect(0,effect_index)
    var file = FileAccess.open(project.path_join("evidence/client/field/mount-sound-playback.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":passed,"sounds":results,"scope":"FieldMountEffects snapshot transitions, 3D voices and Godot master bus capture"}, "  "))
    print("MOUNT SOUND MIX ", passed)
    quit(0 if passed else 1)
