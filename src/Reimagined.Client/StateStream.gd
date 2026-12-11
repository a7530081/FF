extends Node

# Authority snapshot stream: WS /api/stream?characterId=… with the session's Bearer header on the upgrade.
# Server → client text frames {"type":"state","state":{…same shape as GET /api/state…}} every 50 ms.
# The client must send nothing except "ping" (anything else closes the socket); commands stay on HTTP.
# Closing a stream releases the server-side lease, which removes the character from a field
# (FieldTravel.Leave). The stream is therefore never closed deliberately for the character still in use:
# a stalled socket is only reported unhealthy (HTTP polling takes over) and a new socket for the same
# character is opened before the old one is dropped, so the lease swap makes the old release a no-op.

signal state_received(state: Dictionary)

const BUFFER_BYTES := 1 << 23      # dungeon states are ~92 KB; Godot's default inbound buffer is 64 KiB
const HEALTHY_SECONDS := 0.6
const BACKOFF := [0.5, 1.0, 2.0, 4.0, 8.0]

var api                            # Authority.gd (base_url, token)
var character_id := ""
var peer: WebSocketPeer
var stale: Array = []              # superseded sockets kept until the replacement is open
var last_message := -1000.0
var opened_at := -1000.0
var attempt := 0
var retry_at := 0.0
var disabled := false
var messages := 0
var reconnects := 0
var last_close := ""

func configure(authority) -> void:
    api = authority
    disabled = "--no-stream" in OS.get_cmdline_user_args()

func _now() -> float:
    return Time.get_ticks_msec()/1000.0

func healthy() -> bool:
    return peer != null and peer.get_ready_state() == WebSocketPeer.STATE_OPEN and _now()-last_message <= HEALTHY_SECONDS

func follow(id: String) -> void:
    if id == character_id: return
    character_id = id
    attempt = 0
    retry_at = 0.0
    _open()

func _url() -> String:
    var base := str(api.base_url)
    base = ("wss://" + base.substr(8)) if base.begins_with("https://") else ("ws://" + base.trim_prefix("http://"))
    return base + "/api/stream?characterId=" + character_id.uri_encode()

func _open() -> void:
    if peer != null: stale.append(peer)
    peer = null
    if disabled or character_id.is_empty() or str(api.token).is_empty(): return
    var next := WebSocketPeer.new()
    next.inbound_buffer_size = BUFFER_BYTES
    next.handshake_headers = PackedStringArray(["Authorization: Bearer " + str(api.token)])
    if next.connect_to_url(_url()) != OK:
        _schedule_retry("connect-failed")
        return
    peer = next
    opened_at = _now()

func _schedule_retry(reason: String) -> void:
    last_close = reason
    retry_at = _now() + float(BACKOFF[mini(attempt, BACKOFF.size()-1)])
    attempt += 1

func _process(_delta: float) -> void:
    for old in stale.duplicate():
        old.poll()
        while old.get_available_packet_count() > 0: old.get_packet()
        var replaced := peer != null and peer.get_ready_state() == WebSocketPeer.STATE_OPEN
        if old.get_ready_state() == WebSocketPeer.STATE_CLOSED:
            stale.erase(old)
        elif replaced or old.get_ready_state() == WebSocketPeer.STATE_CONNECTING or peer == null:
            # The replacement already holds the lease (or there is none): closing is harmless now.
            old.close()
    if peer == null:
        if not disabled and not character_id.is_empty() and _now() >= retry_at and not str(api.token).is_empty():
            reconnects += 1
            _open()
        return
    peer.poll()
    match peer.get_ready_state():
        WebSocketPeer.STATE_OPEN:
            var newest: PackedByteArray
            var count := 0
            while peer.get_available_packet_count() > 0:
                newest = peer.get_packet()
                count += 1
            if count == 0: return
            attempt = 0
            last_message = _now()
            messages += count
            # Only the newest state matters; skipping older queued frames bounds the parse cost after a hitch.
            var parsed = JSON.parse_string(newest.get_string_from_utf8())
            if parsed is Dictionary and parsed.get("type") == "state" and parsed.get("state") is Dictionary:
                state_received.emit(parsed.state)
        WebSocketPeer.STATE_CLOSED:
            _schedule_retry("closed %d %s" % [peer.get_close_code(), peer.get_close_reason()])
            peer = null
        WebSocketPeer.STATE_CONNECTING:
            if _now()-opened_at > 5.0:
                stale.append(peer)
                peer = null
                _schedule_retry("connect-timeout")

func diagnostics() -> Dictionary:
    return {"healthy":healthy(),"messages":messages,"reconnects":reconnects,"lastClose":last_close,"disabled":disabled}
