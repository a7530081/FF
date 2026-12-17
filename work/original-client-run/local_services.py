"""Opt-in service preset for the project. Only process-local options are set."""
from __future__ import annotations

SELECTOR = "OF_LOCAL_SERVICES"
SYSTEMS = tuple("OF_" + name for name in """
SERVICE_INDEX DUTY DUTY_DIFFICULTY DUTY_ITEM_SYNC EXPANSION_DUTIES SCENES_NEW QUEST_VARS
QUEST_ALLOW_HANDOVER QUEST_REPORT_TRADE QUEST_ITEM_RECEIPTS CLASS_CHANGE SOUL_CRYSTALS DOH DOH_INTRO DOH_FIELD
CRAFT GATHER REPAIR HOUSING ESTATE SAUCER
SAUCER_GAMES SAUCER_CARDS ADAPT_MAIL ADAPT_MAIL_STORE STORE E27_MARKET
TRIBE TREASURE_HUNT E27_CHOCOBO_COMPANION E27_HUNTS E27_LEVES E27_GC
COLLECTIONS E27_EMOTES E27_ACHIEVEMENTS E27_RETAINERS E27_GLAMOUR E27_WEATHER_TIME
E27_FISHING E27_FATES E27_BLUE_MAGE APPEARANCE CHAPTERS FLIGHT_PROGRESS
DUTY_HP_REFERENCE DUTY_HP_ESTIMATES DUTY_HP_HISTORICAL
DUTY_CAST_TRIAL DUTY_COMPANION_DODGE COPPERBELL_ARENA MOB_SKILLS FIELD_ACTION_RANGE
""".split())


def resolve(env):
    """Validate the entire profile before changing any flag. No external input file is read."""
    mode = env.get(SELECTOR)
    if mode in (None, "", "0"):
        return {}
    if mode != "systems":
        raise ValueError("Unknown OF_LOCAL_SERVICES")
    for key in SYSTEMS:
        if env.get(key) not in (None, "", "1"):
            raise ValueError("Conflicting local option " + key)
    return dict.fromkeys(SYSTEMS, "1")


def apply(env):
    env.update(resolve(env))
