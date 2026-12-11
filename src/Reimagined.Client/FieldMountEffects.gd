extends Node3D

var sounds: Dictionary={}
var previous: Dictionary={}
var initialized:=false
var played: Array[String]=[]

func configure(project_root: String) -> void:
    var folder=project_root.path_join("state/conversion-cache/audio/mount-effects")
    var path=folder.path_join("bindings.json")
    if not FileAccess.file_exists(path): return
    var manifest=JSON.parse_string(FileAccess.get_file_as_string(path))
    for key in manifest:
        var filename=manifest[key].get("file","")
        if filename!="":
            sounds[key]=AudioStreamWAV.load_from_file(folder.path_join(filename))

func sync(people: Array,terrain: Node) -> void:
    var current: Dictionary={}
    for person in people:
        var id=str(person.id)
        var mount_id=0 if person.driver!=null else int(person.mountId)
        current[id]=mount_id
        if not initialized or not previous.has(id) or previous[id]==mount_id: continue
        var spot=Vector3(person.x,terrain.height_at(person.x,person.z)+person.altitude+1,person.z)
        if previous[id]>0: _sound("%d-bye"%previous[id],spot)
        if mount_id>0: _sound("%d-call"%mount_id,spot)
    previous=current
    initialized=true

func _sound(key: String,spot: Vector3) -> void:
    if sounds.get(key)==null: return
    var voice=AudioStreamPlayer3D.new()
    voice.stream=sounds[key]
    add_child(voice)
    voice.position=spot
    voice.finished.connect(voice.queue_free)
    voice.play()
    played.append(key)
    if played.size()>16: played.pop_front()
