extends RefCounted

static var rows: Array=[]
static var by_clan_gender: Dictionary={}
static var scenes: Dictionary={}

static func configure(project: String) -> void:
    if not rows.is_empty(): return
    var file=project.path_join("config/characters/appearance.json")
    if not FileAccess.file_exists(file): return
    rows=JSON.parse_string(FileAccess.get_file_as_string(file)).get("identities",[])
    for row in rows:
        by_clan_gender[Vector2i(int(row.tribeId),int(row.gender))]=row

static func resolve(appearance: Dictionary) -> Dictionary:
    return by_clan_gender.get(Vector2i(int(appearance.get("tribeId",1)),int(appearance.get("gender",0))),{})

static func compatible_hair(row: Dictionary,face: int) -> Array:
    var ids=[]
    for value in row.get("hairIds",[]):
        var requires=int(row.get("hairFaceRequirements",{}).get(str(int(value)),0))
        if requires==0 or requires==face: ids.append(int(value))
    return ids

static func actor_scene(project: String,menu: int,job: String) -> PackedScene:
    var key="%d/%s"%[menu,job]
    if not scenes.has(key):
        var file=project.path_join("state/conversion-cache/creation/races/"+key+".scn")
        if not FileAccess.file_exists(file): return null
        if scenes.size()>=4: scenes.erase(scenes.keys()[0])
        scenes[key]=load(file)
    return scenes[key]
