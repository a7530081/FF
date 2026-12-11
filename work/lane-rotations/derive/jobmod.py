"""Job-module interface for sim.Sim (v2).

A job module drives the gauges/states that the generic text model cannot (mudras, Aetherflow,
demi phases, forms, songs, manas, ...).  Each module lives in jobs/<name>.py, subclasses JobModule
and sets JOBS = ("ROG", "NIN") etc.  Every number in a module must cite the tooltip / trait / sheet
column it comes from (T1), or be labelled INF / T3 in a comment.

Engine contract (sim.py calls these; defaults reproduce the generic engine):
  init(st)                      once per run, before t=0 (set st.gauge keys, pets ...)
  on_new_mob(st)                solo chain: a new mob was pulled
  handles_status(name) -> bool  module owns this status name (requirement / grant / consumption)
  status_ok(st, name) -> bool   requirement check for an owned status
  text_ok(st, a, text) -> bool  a requirement the parser left as free text (default: never holds)
  handles_cost(a) -> bool       module charges a's sheet gauge cost itself (default False: engine
                                charges a.gauge_cost generically, see sim.costmap)
  usable(st, a) -> bool         extra usability gate
  mp_cost(st, a) -> int
  potency(st, a, p) -> float    per-target potency after combo/positional (before trait/buff mult)
  dot_mult(st, a) -> float
  cast(st, a, c) / recast(st, a, r)
  blocks_mp_regen(st) -> bool
  gauge(st, key) -> number|None value for condition atom gauge:KEY (None = use st.gauge)
  on_cast(st, a)                after the engine applied a (damage, grants, gauges, cooldown)
  replace(st, a) -> a2|None     button replacement: cast a2 instead of a (e.g. 忍術 -> 火遁之術)
  candidates(K, L) -> (gcd, ogcd) extra priority entries [{action_id, cond[], why[]}] from the text
Helpers available to modules:
  sim.schedule(st, t, potency, kind="pet", aoe=False, falloff=0)   delayed hit (pets, delayed
      ticks); damage uses the trait multiplier and the party-window multiplier at hit time, not
      the player's personal buffs unless kind == "player".
  sim.add_heal(st, potency) / sim.add_shield(st, potency) / sim.add_mitigation(st, pct, secs)
"""


class JobModule:
    JOBS = ()
    NAME = "job module"
    # action names whose text requirements / costs / pet involvement this module drives;
    # assemble.audit() stops reporting gaps for them.
    HANDLES = set()
    PET_DAMAGE = False
    SOURCES = []          # list of strings: "Action 2259 天之印 text", "Trait 220 ..." etc.

    def __init__(s, sim):
        s.sim = sim

    def init(s, st):
        pass

    def on_new_mob(s, st):
        pass

    def handles_status(s, nm):
        return False

    def status_ok(s, st, nm):
        return s.sim.has(st, nm)

    def text_ok(s, st, a, text):
        return False

    def handles_cost(s, a):
        return False

    def usable(s, st, a):
        return True

    def mp_cost(s, st, a):
        return a.mp

    def potency(s, st, a, p):
        return p

    def dot_mult(s, st, a):
        return 1.0

    def cast(s, st, a, c):
        return c

    def recast(s, st, a, r):
        return r

    def blocks_mp_regen(s, st):
        return False

    def gauge(s, st, k):
        return None

    def on_cast(s, st, a):
        pass

    def replace(s, st, a):
        return None

    @classmethod
    def candidates(cls, K, L):
        return [], []


_REG = None


def registry():
    """job -> module class, from jobs/*.py (plus the THM/BLM aspect module)."""
    global _REG
    if _REG is not None:
        return _REG
    import os, importlib, sys
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    _REG = {}
    from blm import BLM
    _REG["THM"] = BLM; _REG["BLM"] = BLM
    d = os.path.join(here, "jobs")
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".py") and not f.startswith("_"):
                m = importlib.import_module("jobs." + f[:-3])
                for v in vars(m).values():
                    if isinstance(v, type) and issubclass(v, JobModule) and v is not JobModule:
                        for j in v.JOBS:
                            _REG[j] = v
    return _REG


def module_for(job):
    return registry().get(job)
