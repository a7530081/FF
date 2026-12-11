extends RefCounted

# Town names from the local TC PlaceName rows 51, 39 and 27.
const TOWN_NAMES = {"uldah":"烏爾達哈","gridania":"格里達尼亞","limsa":"利姆薩・羅敏薩"}

static func job(catalog: Dictionary, id: String) -> Dictionary:
    for entry in catalog.get("jobs",[]):
        if entry.id == id: return entry
    return {}

static func origin(career: Dictionary) -> String:
    var town = career.get("originTownId")
    if town is String and not town.is_empty(): return town
    # Earlier saves could only start as THM, including characters promoted to BLM.
    return "uldah" if career.get("selectedJobId","") in ["THM","BLM"] else ""

static func town_name(id: String) -> String:
    return TOWN_NAMES.get(id,id if not id.is_empty() else "出生地未知")

static func level(career: Dictionary, catalog: Dictionary, job_id: String) -> int:
    var definition = job(catalog,job_id)
    var track = definition.get("progressionTrackId")
    if track == null: track = definition.get("baseJobId")
    return int(career.get("progress",{}).get(job_id if track == null else track,{}).get("level",1))
