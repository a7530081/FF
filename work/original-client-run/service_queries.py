"""Read-only diagnostics for the local rules host. No game packets or direct I/O."""
import itertools
import os
import threading
import time
from typing import NamedTuple


class _Query(NamedTuple):
    request: str
    op: str
    result: str
    flags: tuple


_DIFFICULTY = _Query("duty-difficulty", "list", "duty-difficulty-result", ("OF_DUTY", "OF_DUTY_DIFFICULTY"))
_ROUTES = {
    "index": _Query("service-index", "status", "service-result", ()),
    # These are projections of the host index. Never send a per-activity sync
    # merely to see if its handler is attached: some syncs issue a ticket.
    "activities": _Query("service-index", "status", "service-result", ()),
    "jobs": _Query("service-index", "status", "service-result", ()),
    "progress": _Query("service-index", "progress", "service-result", ()),
    "estate": _Query("estate-op", "status", "estate-result", ("OF_HOUSING", "OF_ESTATE")),
    "saucer": _Query("saucer-op", "mgp-sync", "saucer-result", ("OF_SAUCER",)),
    "artisan": _Query("artisan-op", "actions", "artisan-result", ("OF_DOH",)),
    "company": _Query("company-op", "status", "company-result", ("OF_E27_GC",)),
    "weather": _Query("weather-op", "status", "weather-result", ("OF_E27_WEATHER_TIME",)),
    "flight": _Query("flight-op", "status", "flight-result", ("OF_FLIGHT_PROGRESS",)),
    "retainer": _Query("retainer-op", "status", "retainer-result", ("OF_E27_RETAINERS",)),
    "fishing": _Query("fishing-op", "sync", "fishing-result", ("OF_E27_FISHING",)),
    "fates": _Query("fates-op", "status", "fates-result", ("OF_E27_FATES",)),
    "chapters": _Query("chapters-op", "status", "chapters-result", ("OF_CHAPTERS",)),
    "appearance": _Query("appearance-op", "status", "appearance-result", ("OF_APPEARANCE",)),
    "blue-book": _Query("blue-book-op", "status", "blue-book-result", ("OF_E27_BLUE_MAGE",)),
    "expansions": _Query("duty-op", "expansion-list", "duty-result", ("OF_DUTY", "OF_EXPANSION_DUTIES")),
    "duties": _DIFFICULTY,
    "extreme": _DIFFICULTY,
    "savage": _DIFFICULTY,
    "ultimate": _DIFFICULTY,
}
_MODULES = ("duty", "difficultyChecks", "expansionDutyChecks", "inventory", "classChange", "soulChange",
            "artisanDelivery", "travel", "housing", "estate", "saucer", "crafting", "gathering", "repair",
            "mail", "store", "market", "tribes", "treasure", "companion")
_ACTIVITIES = ("achievement", "appearance", "blue-book", "cards", "chapters", "collection", "company",
               "cosmetics", "fates", "fishing", "flight", "hunts", "leves", "retainer", "saucer-games", "weather")
_PROGRESS = ("achievements", "titles", "pendingRewards", "emotes", "songs", "leves", "cards",
             "questsCompleted", "questsActive", "jobs")
_RESULTS = frozenset(q.result for q in _ROUTES.values())
_TIMEOUT = 10.0
_LOCK = threading.Lock()
_SERIAL = itertools.count()
# The ordinary allocator restarts on reconnect. Keep its low word, plus an
# independent serial in a query-only range exactly representable as JSON numbers.
_BASE = 1 << 52


def _enabled(q):
    return os.getenv("OF_SERVICE_INDEX") == "1" and all(os.getenv(flag) == "1" for flag in q.flags)


def _request(topic, ctx):
    query = _ROUTES[topic]
    msg = dict(type=query.request, op=query.op, ctx=ctx)
    if query is _DIFFICULTY:
        msg["limit"] = 1
        if topic != "duties":
            msg["difficulty"] = topic
    return msg


def _ready(front, link, player):
    return (type(player) is str and bool(player) and link is not None
            and front.link is link and front.rules_player == player
            and getattr(link, "conn", front) is front and not getattr(link, "closed", False)
            and getattr(front, "in_world", True) and not getattr(front, "zoning", False))


def cancel(front):
    """Cancel only this front's queries. No effect on other in-flight operations."""
    with _LOCK:
        getattr(front, "__dict__", {}).pop("_service_queries_pending", None)


def _pending(front):
    pending = front.__dict__.setdefault("_service_queries_pending", {})
    now = time.monotonic()
    for ctx, (topic, link, player, when) in tuple(pending.items()):
        if not (0 <= now - when < _TIMEOUT and _enabled(_ROUTES[topic]) and _ready(front, link, player)):
            del pending[ctx]
    return pending


def on_chat(front, text):
    """Consume only the services command. Never forward arbitrary text, fields or user ids."""
    if type(text) is not str or os.getenv("OF_SERVICE_INDEX") != "1":
        return False
    words = text.strip().lstrip("!/").lower().split(maxsplit=2)
    if not words or words[0] != "services":
        return False
    topic = words[1] if len(words) > 1 else "index"
    if len(words) > 2 or len(text) > 64 or not text.isascii() or not text.isprintable() or topic not in _ROUTES:
        front.L("SERVICES invalid query")
        return True
    link, player = getattr(front, "link", None), getattr(front, "rules_player", None)
    if not _enabled(_ROUTES[topic]) or not _ready(front, link, player):
        front.L("SERVICES %s unavailable" % topic)
        return True

    ctx = None
    try:
        with _LOCK:
            pending = _pending(front)
            # At most one outstanding query per topic. No timer thread or unbounded queue.
            if not any(p[0] == topic for p in pending.values()):
                raw = front.inv_alloc.next()
                if type(raw) is not int or not 0 <= raw < 1 << 32:
                    raise ValueError("Invalid allocator")
                ctx = _BASE | ((next(_SERIAL) & 0xfffff) << 32) | raw
                pending[ctx] = (topic, link, player, time.monotonic())
        if ctx is None:
            front.L("SERVICES %s pending" % topic)
        else:
            link.send(**_request(topic, ctx))
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        if ctx is not None:
            with _LOCK:
                front.__dict__.get("_service_queries_pending", {}).pop(ctx, None)
        front.L("SERVICES %s unavailable" % topic)
    return True


def _summary(topic, msg):
    """Only bounded numbers or array sizes. Never format host strings, identities or balances."""
    if type(msg.get("accepted")) is not bool:
        return "invalid reply"
    if not msg["accepted"]:
        return "accepted=0"
    fields = ["accepted=1"]

    def number(name, value):
        if type(value) is int and 0 <= value <= 1_000_000:
            fields.append("%s=%d" % (name, value))

    def count(name, value):
        if type(value) is list:
            number(name, len(value))

    if topic == "index" and type(msg.get("attached")) is dict:
        obj = msg["attached"]
        number("quests", obj.get("questDefinitions"))
        number("duties", obj.get("dutyDefinitions"))
        number("artisan_classes", obj.get("artisanClasses"))
        count("activities", obj.get("activities"))
        if type(obj.get("quests")) is bool:
            number("quest_service", int(obj["quests"]))
        for flag in _MODULES:
            if type(obj.get(flag)) is bool:
                number(flag, int(obj[flag]))
    elif topic == "activities" and type(msg.get("attached")) is dict:
        routes = msg["attached"].get("activities")
        # Missing or malformed data must not be mistaken for an empty registry.
        if (type(routes) is list and len(routes) <= 256
                and all(type(r) is str and 3 < len(r) <= 64 and r.endswith("-op") for r in routes)
                and len(set(routes)) == len(routes)):
            loaded = set(routes)
            for name in _ACTIVITIES:
                number(name, int(name + "-op" in loaded))
    elif topic == "jobs" and type(msg.get("attached")) is dict:
        obj = msg["attached"]
        count("registered", obj.get("registeredJobs"))
        count("review_only", obj.get("reviewedJobs"))
        number("artisan_classes", obj.get("artisanClasses"))
        for flag in ("classChange", "soulChange"):
            if type(obj.get(flag)) is bool:
                number(flag, int(obj[flag]))
    elif topic == "progress" and type(msg.get("progress")) is dict:
        for key in _PROGRESS:
            number(key, msg["progress"].get(key))
    elif _ROUTES[topic] is _DIFFICULTY:
        number("reference_rows", msg.get("total"))
    elif topic == "chapters":
        number("indexed", msg.get("total"))
        number("registered", msg.get("registered"))
        number("checkable", msg.get("checkable"))
    elif topic == "expansions":
        count("reference_rows", msg.get("availability"))
    elif topic == "artisan":
        count("actions", msg.get("actions"))
    elif topic == "retainer":
        number("candidates", msg.get("candidateCount"))
    elif topic == "weather" and type(msg.get("data")) is dict:
        number("weather", msg["data"].get("weatherId"))
    elif topic == "flight" and type(msg.get("applicable")) is bool:
        number("applicable", int(msg["applicable"]))
        number("territory", msg.get("territory"))
        if msg["applicable"]:
            # A missing field count is unknown, never zero. No point IDs,
            # coordinates or other inspection details belong in a status line.
            for key in ("requiredQuests", "verifiedQuests", "requiredField", "verifiedField"):
                number(key, msg.get(key))
            if type(msg.get("evidenceComplete")) is bool:
                number("evidenceComplete", int(msg["evidenceComplete"]))
    elif topic == "fishing" and type(msg.get("data")) is dict:
        count("sites", msg["data"].get("localSites"))
        count("hints", msg["data"].get("questHints"))
    return " ".join(fields)


def on_result(front, m):
    """Consume reserved replies even when stale. Leave normal activity responses untouched."""
    if type(m) is not dict:
        return False
    kind = m.get("type")
    if kind in ("entered", "zone"):
        cancel(front)
        return False
    ctx = m.get("ctx")
    reserved = type(ctx) is int and _BASE <= ctx < 2 * _BASE
    if not reserved or type(kind) is not str or kind not in _RESULTS:
        # A lost reply should not retain an actor or link until the next command.
        if getattr(front, "__dict__", {}).get("_service_queries_pending"):
            with _LOCK:
                pending = _pending(front)
                # The active query owns its id, even when the wrong handler
                # replied. Do not let a misrouted reply reach a raw logger.
                return reserved and ctx in pending
        return False
    with _LOCK:
        pending = _pending(front)
        if ctx not in pending:
            return True
        topic = pending[ctx][0]
        route = _ROUTES[topic]
        if kind != route.result or m.get("op") != route.op:
            return True
        del pending[ctx]
    front.L("SERVICES %s %s" % (topic, _summary(topic, m)))
    return True
