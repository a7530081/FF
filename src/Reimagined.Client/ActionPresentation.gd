extends RefCounted

# Keys are Action rows. Stage names index verified visualCalls in each source library.
const CASTER = {"source":"release","phase":"release","anchor":"caster","sound":"release"}
const PROJECTILE = {"source":"release","phase":"release","anchor":"caster","sound":"release","flight":true}
const CONTACT = {"source":"release","phase":"impact","anchor":"enemy"}
const FIRE_CONTACT = {"voice":"fire.impact","source":"release","phase":"impact","anchor":"enemy","sound":"impact"}
const HIT = {"source":"hit","phase":"hit","anchor":"enemy","sound":"impact"}
const RECIPIENT = {"voice":"paean","source":"recipient","phase":"impact","anchor":"ally","sound":"impact"}
const QUIET_RELEASE = {"source":"release","phase":"release","anchor":"caster"}
const ENEMY_CHARGE = {"source":"charge","phase":"charge","anchor":"caster"}
const PARTY_HIT = {"source":"hit","phase":"hit","anchor":"ally","sound":"impact"}

const ACTIONS = {
    351: {"library":"sastasha","element":"charged_whisker","strict":true,
        "enemy-telegraph":[ENEMY_CHARGE],"enemy-attack-resolved":[CASTER],"enemy-hit":[PARTY_HIT]},
    555: {"library":"sastasha","element":"water_cannon","strict":true,
        "enemy-attack-resolved":[CASTER],"enemy-hit":[PARTY_HIT]},
    556: {"library":"sastasha","element":"hydroball","strict":true,
        "enemy-telegraph":[ENEMY_CHARGE],"enemy-attack-resolved":[CASTER]},
    9: {"library":"class-adapters","element":"fast_blade","strict":true,
        "cast-completed":[CASTER],"damage":[{"source":"release","phase":"impact","anchor":"enemy","sound":"impact"}],
        "enemy-attack-resolved":[CASTER],"enemy-hit":[{"source":"release","phase":"impact","anchor":"ally","sound":"impact"}]},
    25798: {"library":"class-adapters","element":"summon_carbuncle","strict":true,"charge":true,
        "cast-completed":[QUIET_RELEASE]},
    # "generic": the shared action library (NativeActionLibrary) presents this row when it holds it;
    # the typed binding below is the fallback while that library is absent.
    141: {"library":"fire","element":"fire","charge":true,"strict":true,"generic":true,
        "cast-completed":[PROJECTILE],"damage":[FIRE_CONTACT]},
    41: {"library":"overpower","element":"overpower","strict":true,
        "cast-completed":[CASTER],"damage":[HIT]},
    7422: {"library":"polyglot","element":"foul","charge":true,
        "cast-completed":[CASTER,CONTACT],"damage":[HIT]},
    16507: {"library":"polyglot","element":"xenoglossy","charge":true,
        "cast-completed":[CASTER,CONTACT]},
    114: {"library":"ballad","element":"mages_ballad","strict":true,"utility-used":[CASTER]},
    3561: {"library":"ballad","element":"wardens_paean","strict":true,"utility-used":[QUIET_RELEASE,RECIPIENT]}
}
