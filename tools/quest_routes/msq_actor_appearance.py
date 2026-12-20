"""Attach exact TC equipment/customization after a hunt provider has been verified."""
from copy import deepcopy
from functools import lru_cache
from threading import Lock

# These aliases were verified before inline looks were added. Preserve their
# original serialization and let the existing client path keep resolving them.
_ALIASES = frozenset((4377, 4378, 4379, 7553))
_LOOKS = {}
_LOCK = Lock()


@lru_cache(maxsize=1)
def _identities():
    from msq_batch import ROOT, require
    from msq_hunt import _bindings

    # Provider evidence is already cached. In particular, no native sheet
    # needs to be opened to classify a type-3 monster or an old alias.
    identities = {}
    for quest in _bindings(ROOT).values():
        for row in quest["enemies"].values():
            base, proof = row["bNpcBaseId"], row["identityEvidence"]
            key = proof["modelType"], proof["modelCharaId"], proof["scale"]
            require(proof["bnpcBaseRow"] == base and identities.setdefault(base, key) == key,
                    f"inconsistent MSQ enemy binding: {base}")
    return identities


def _read(ids):
    import ambient_expansion as a
    from msq_batch import require

    if not _LOOKS:
        a.check_headers()
    bases = a.tc.read(a.EXD, "BNpcBase", rows=ids)
    require(set(bases) == ids, "missing TC hunt base")
    looks = a.appearances(bases)
    require(set(looks) == ids, "missing TC hunt appearance")
    for base, data in looks.items():
        row = bases[base]
        require((data["modelType"], data["modelChara"], data["scale"]) == _identities()[base]
                and data["modelChara"] == row["Column5"] and data["scale"] == row["Column4"]
                and data.get("npcEquip", 0) == row["Column7"] and data.get("bnpcCustomize", 0) == row["Column6"]
                and (not row["Column7"] or len(data["gear"]) == 10 and "main" in data and "off" in data)
                and (not row["Column6"] or len(data["customize26"]) == 26),
                f"TC hunt appearance mismatch: {base}")
    return looks


def project(stage):
    """Return a stage with native looks. Neither the source nor cached arrays are modified."""
    if stage.get("op") != "kill":
        return stage
    from msq_batch import require
    from msq_landing import _digest

    targets = {}
    for index, site in enumerate(stage["sites"]):
        base, enemy = site["actor"], site["enemy"]
        require(type(base) is int and base in _identities(), f"unknown MSQ enemy base: {base}")
        kind, model, scale = _identities()[base]
        human = kind == 1 and model == 0
        require(type(enemy.get("model")) is int and enemy["model"] == model
                and type(enemy.get("scale")) in (int, float) and 0 < enemy["scale"] == scale
                and enemy.get("human", False) is human, f"MSQ enemy prototype mismatch: {base}")
        if base not in _ALIASES and (kind == 1 or kind == 2 and model > 0):
            targets[index] = base
        else:
            require("appearance" not in enemy, f"unexpected MSQ appearance: {base}")
    if not targets:
        return stage
    # A stage can repeat a base at several locations or share it with another
    # stage. Batch only unseen bases; never cache a partially verified group.
    with _LOCK:
        missing = set(targets.values()).difference(_LOOKS)
        if missing:
            _LOOKS.update(_read(missing))
        result = deepcopy(stage)
        for index, base in targets.items():
            enemy = result["sites"][index]["enemy"]
            native = _LOOKS[base]
            require("appearance" not in enemy or _digest(enemy["appearance"]) == _digest(native),
                    f"replaced MSQ appearance: {base}")
            enemy["appearance"] = deepcopy(native)
    return result
