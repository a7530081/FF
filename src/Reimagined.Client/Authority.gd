extends Node

var base_url = "http://127.0.0.1:17431"
var token = ""
var last_error = ""
var last_reason = ""     # `reason` of the last rejected command ("" otherwise), e.g. unknown-command, aethernet-not-in-range
const WEAPON_MISMATCH="主手武器與目前職業不符，請換上適用的武器。"

static func reason_text(reason: String) -> String:
    match reason:
        "weapon-job-mismatch": return WEAPON_MISMATCH
        "party-unavailable": return "找不到這支隊伍。請確認隊伍碼及副本是否仍在進行。"
        "party-full": return "這支隊伍的人數已滿。"
        "solo-job-trial": return "這項職業試煉限單人進入。"
        "character-already-in-party": return "你已加入另一支隊伍。"
        "dungeon-locked": return "目前職業尚未達到這個副本的入場等級。"
        _: return reason

# A fixed set of HTTPRequest nodes, one per lane ("move", "poll", "cmd"), is reused for every call.
# Calls on one lane are served strictly one at a time in call order, so a stalled server can never
# pile up requests or threads. Movement and polling use a short timeout; other commands keep 8 s.
const LANE_TIMEOUT := {"move": 2.0, "poll": 2.0, "cmd": 8.0}
signal lane_released
signal dispatched(path: String, body)   # emitted when a queued call actually leaves on its lane
var lane_nodes := {}
var lane_busy := {}

func _lane_for(path: String, body) -> String:
    if path.begins_with("/api/state"): return "poll"
    if body is Dictionary and str(body.get("kind", "")) in ["move", "field-move"]: return "move"
    return "cmd"

func request(path: String, body = null) -> Dictionary:
    var lane := _lane_for(path, body)
    while lane_busy.get(lane, false):
        await lane_released
    lane_busy[lane] = true
    var http: HTTPRequest = lane_nodes.get(lane)
    if http == null:
        http = HTTPRequest.new()
        http.use_threads = false
        http.timeout = LANE_TIMEOUT.get(lane, 8.0)
        add_child(http)
        lane_nodes[lane] = http
    var headers = PackedStringArray(["Content-Type: application/json"])
    if not token.is_empty():
        headers.append("Authorization: Bearer " + token)
    var method = HTTPClient.METHOD_GET if body == null else HTTPClient.METHOD_POST
    dispatched.emit(path, body)
    var error = http.request(base_url + path, headers, method, "" if body == null else JSON.stringify(body))
    if error != OK:
        lane_busy[lane] = false
        lane_released.emit()
        last_error = "無法送出連線要求 (%s)" % error
        return {}
    var response = await http.request_completed
    lane_busy[lane] = false
    lane_released.emit()
    if response[0] != HTTPRequest.RESULT_SUCCESS or response[1] < 200 or response[1] >= 300:
        if response[0]==HTTPRequest.RESULT_TIMEOUT:
            last_error="等待戰鬥服務回應逾時"
            last_reason="timeout"
        else:
            var raw=response[3].get_string_from_utf8()
            var rejection=JSON.parse_string(raw) if raw.begins_with("{") else null
            var reason=str(rejection.get("reason","")) if rejection is Dictionary else ""
            var detail=str(rejection.get("detail","")) if rejection is Dictionary else ""
            last_reason=reason
            var localized=reason_text(reason)
            if localized==reason and not detail.is_empty() and reason!="unknown-command": localized=detail    # the authority's own one-line hint
            last_error=localized if localized!=reason else "連線失敗（HTTP %s，結果 %s）%s" % [response[1], response[0], raw.left(180)]
        return {}
    var parsed = JSON.parse_string(response[3].get_string_from_utf8())
    if not parsed is Dictionary:
        last_error = "伺服器回傳格式錯誤"
        return {}
    last_error = ""
    last_reason = ""
    return parsed

func operation_id() -> String:
    return Crypto.new().generate_random_bytes(16).hex_encode()
