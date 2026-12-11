"""Lua 5.1 bytecode reader for the FFXIV client quest scene scripts (game_script/**/*.luab).

Pure parser plus a static register tracker. Nothing is ever executed.
Only the Python standard library is used.

Layers
  parse(data)            -> Proto tree (header, constants, instructions, nested prototypes, debug info)
  disassemble(proto)     -> list of text lines (debugging)
  analyse(proto)         -> structured listing: ordered calls with resolved arguments, branches as blocks
"""
from __future__ import annotations
import struct, sys, json

OPNAMES = ["MOVE", "LOADK", "LOADBOOL", "LOADNIL", "GETUPVAL", "GETGLOBAL", "GETTABLE", "SETGLOBAL",
           "SETUPVAL", "SETTABLE", "NEWTABLE", "SELF", "ADD", "SUB", "MUL", "DIV", "MOD", "POW", "UNM",
           "NOT", "LEN", "CONCAT", "JMP", "EQ", "LT", "LE", "TEST", "TESTSET", "CALL", "TAILCALL",
           "RETURN", "FORLOOP", "FORPREP", "TFORLOOP", "SETLIST", "CLOSE", "CLOSURE", "VARARG"]
# iABC=0 iABx=1 iAsBx=2
OPMODE = {"LOADK": 1, "GETGLOBAL": 1, "SETGLOBAL": 1, "CLOSURE": 1, "JMP": 2, "FORLOOP": 2, "FORPREP": 2}
RK_BIT = 256


class LuaError(Exception):
    pass


class Proto:
    __slots__ = ("source", "line", "lastline", "nups", "nparams", "is_vararg", "maxstack", "code",
                 "consts", "protos", "lineinfo", "locvars", "upvalnames", "path", "index")

    def __init__(self):
        self.path = ""


class Reader:
    def __init__(self, b):
        self.b, self.p = b, 0
        self.size_t = 4
        self.int_sz = 4

    def take(self, n):
        if self.p + n > len(self.b):
            raise LuaError("truncated at %d" % self.p)
        v = self.b[self.p:self.p + n]
        self.p += n
        return v

    def u8(self):
        return self.take(1)[0]

    def int(self):
        return int.from_bytes(self.take(self.int_sz), "little")

    def sizet(self):
        return int.from_bytes(self.take(self.size_t), "little")

    def num(self):
        return struct.unpack("<d", self.take(8))[0]

    def string(self):
        n = self.sizet()
        if n == 0:
            return None
        s = self.take(n)
        return s[:-1].decode("utf-8", "replace") if s.endswith(b"\0") else s.decode("utf-8", "replace")


def _func(r: Reader, path="0"):
    f = Proto()
    f.path = path
    f.source = r.string()
    f.line = r.int()
    f.lastline = r.int()
    f.nups = r.u8()
    f.nparams = r.u8()
    f.is_vararg = r.u8()
    f.maxstack = r.u8()
    n = r.int()
    f.code = [int.from_bytes(r.take(4), "little") for _ in range(n)]
    n = r.int()
    consts = []
    for _ in range(n):
        t = r.u8()
        if t == 0:
            consts.append(None)
        elif t == 1:
            consts.append(bool(r.u8()))
        elif t == 3:
            v = r.num()
            consts.append(int(v) if v == int(v) and abs(v) < 2 ** 53 else v)
        elif t == 4:
            consts.append(r.string())
        else:
            raise LuaError("bad constant type %d" % t)
    f.consts = consts
    n = r.int()
    f.protos = [_func(r, "%s.%d" % (path, i)) for i in range(n)]
    n = r.int()
    f.lineinfo = [r.int() for _ in range(n)]
    n = r.int()
    f.locvars = [(r.string(), r.int(), r.int()) for _ in range(n)]
    n = r.int()
    f.upvalnames = [r.string() for _ in range(n)]
    return f


def parse(data: bytes) -> Proto:
    if data[:5] != b"\x1bLua\x51":
        raise LuaError("not Lua 5.1 bytecode")
    r = Reader(data)
    r.p = 5
    fmt, little, isz, szt, insz, numsz, integral = [r.u8() for _ in range(7)]
    if (fmt, little, insz, numsz, integral) != (0, 1, 4, 8, 0):
        raise LuaError("unsupported header %r" % ((fmt, little, isz, szt, insz, numsz, integral),))
    r.int_sz, r.size_t = isz, szt
    f = _func(r)
    if r.p != len(data):
        raise LuaError("trailing %d bytes" % (len(data) - r.p))
    return f


def decode_ins(i):
    op = i & 0x3F
    a = (i >> 6) & 0xFF
    if op >= len(OPNAMES):
        return None
    name = OPNAMES[op]
    mode = OPMODE.get(name, 0)
    if mode == 0:
        return name, a, (i >> 23) & 0x1FF, (i >> 14) & 0x1FF
    bx = (i >> 14) & 0x3FFFF
    if mode == 1:
        return name, a, bx, 0
    return name, a, bx - 131071, 0


def iter_protos(f):
    yield f
    for p in f.protos:
        yield from iter_protos(p)


def disassemble(f: Proto):
    out = []
    for pc, i in enumerate(f.code):
        d = decode_ins(i)
        if d is None:
            out.append("%4d ??? %08x" % (pc, i))
            continue
        name, a, b, c = d
        extra = ""
        if name in ("LOADK", "GETGLOBAL", "SETGLOBAL"):
            extra = "; " + repr(f.consts[b])
        elif name in ("GETTABLE", "SELF", "SETTABLE", "EQ", "LT", "LE", "ADD", "SUB", "MUL", "DIV", "MOD", "POW"):
            def rk(x):
                return ("K:%r" % (f.consts[x - 256],)) if x >= 256 else "R%d" % x
            extra = "; %s %s" % (rk(b), rk(c))
        out.append("%4d %-9s %d %d %d %s" % (pc, name, a, b, c, extra))
    return out


if __name__ == "__main__":
    d = open(sys.argv[1], "rb").read()
    p = parse(d)

    def dump(f, ind=""):
        print("%sFUNC %s lines %d-%d ups %d params %d stack %d code %d consts %d" % (
            ind, f.path, f.line, f.lastline, f.nups, f.nparams, f.maxstack, len(f.code), len(f.consts)))
        print(ind + " locals:", [(n, s, e) for n, s, e in f.locvars][:20], "upv:", f.upvalnames)
        for l in disassemble(f):
            print(ind + "  " + l)
        for c in f.protos:
            dump(c, ind + "    ")
    dump(p)


# ---------------------------------------------------------------------------------------------
# Static analysis: symbolic register tracking and structured control flow. Never executes anything.
# Values are small tuples:
#   ('k', v)            constant (None/bool/number/str)
#   ('param', i)        function parameter
#   ('upval', i)        upvalue (bound to the capturing value when known)
#   ('global', name)
#   ('def', name)       field read from parameter 0 (the quest object) with an ALL_CAPS key: a script define
#   ('field', base, key)
#   ('method', recv, name)   result of SELF, only consumed by the next CALL
#   ('call', id, recv, name_or_func, args)  call result (recv None for plain function calls)
#   ('ret', callvalue, i)    i-th extra result
#   ('bin', op, a, b) ('un', op, a) ('concat', [values])
#   ('table', dict)  ('closure', path) ('vararg',) ('unk', why)
# ---------------------------------------------------------------------------------------------
import re

DEF_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
GETTER_RE = re.compile(r"^(Get|Is|Has|Can|Check|Find|Count)")
COND_OPS = ("EQ", "LT", "LE", "TEST", "TESTSET")
ARITH = {"ADD": "+", "SUB": "-", "MUL": "*", "DIV": "/", "MOD": "%", "POW": "^"}
PARAM_ROLE = {0: "quest", 1: "player", 2: "target"}


def render(v, depth=0):
    if depth > 12:
        return "..."
    t = v[0]
    if t == "k":
        x = v[1]
        return "nil" if x is None else ("true" if x is True else "false" if x is False else json.dumps(x, ensure_ascii=False))
    if t == "param":
        return "p%d" % v[1]
    if t == "upval":
        return "up%d" % v[1]
    if t == "global":
        return v[1]
    if t == "def":
        return v[1]
    if t == "field":
        k = v[2]
        if k[0] == "k" and isinstance(k[1], str) and re.match(r"^[A-Za-z_]\w*$", k[1]):
            return "%s.%s" % (render(v[1], depth + 1), k[1])
        return "%s[%s]" % (render(v[1], depth + 1), render(k, depth + 1))
    if t == "method":
        return "%s:%s" % (render(v[1], depth + 1), v[2])
    if t == "call":
        _, cid, recv, name, args = v
        a = ", ".join(render(x, depth + 1) for x in args)
        if recv is None:
            return "%s(%s)" % (render(name, depth + 1) if isinstance(name, tuple) else name, a)
        if GETTER_RE.match(name):
            return "%s:%s(%s)" % (render(recv, depth + 1), name, a)
        return "ret#%d" % cid
    if t == "ret":
        return "%s[%d]" % (render(v[1], depth + 1), v[2])
    if t == "bin":
        return "(%s %s %s)" % (render(v[2], depth + 1), v[1], render(v[3], depth + 1))
    if t == "un":
        return "%s%s" % (v[1], render(v[2], depth + 1))
    if t == "concat":
        return " .. ".join(render(x, depth + 1) for x in v[1])
    if t == "table":
        return "{%s}" % ", ".join("%s=%s" % (k, render(x, depth + 1)) for k, x in list(v[1].items())[:8])
    if t == "closure":
        return "function<%s>" % v[1]
    if t == "vararg":
        return "..."
    if t == "phi":
        return "(%s ? %s : %s)" % (v[1], render(v[2], depth + 1), render(v[3], depth + 1))
    return "?%s" % (v[1] if len(v) > 1 else "")


def to_json(v):
    """Argument value as a JSON-friendly structure."""
    t = v[0]
    if t == "k":
        return v[1]
    if t == "def":
        return {"define": v[1]}
    if t == "param":
        return {"param": v[1]}
    if t == "unk":
        return {"unresolved": v[1]}
    if t == "call" and v[2] is not None and not GETTER_RE.match(v[3]):
        return {"result": v[1]}
    if t == "phi":
        return {"select": {"if": v[1], "then": to_json(v[2]), "else": to_json(v[3])}}
    return {"expr": render(v)}


def is_resolved(v):
    """Argument counted as resolved: constant, define, parameter, global name, or an expression made only of those."""
    t = v[0]
    if t in ("k", "def", "param", "global", "upval"):
        return True
    if t == "unk" or t == "vararg":
        return False
    if t == "field":
        return is_resolved(v[1]) and is_resolved(v[2])
    if t in ("call",):
        return True  # a call result referenced by id is a known dataflow edge
    if t == "bin":
        return is_resolved(v[2]) and is_resolved(v[3])
    if t == "un":
        return is_resolved(v[2])
    if t == "concat":
        return all(is_resolved(x) for x in v[1])
    if t == "table":
        return all(is_resolved(x) for x in v[1].values())
    if t == "closure":
        return True
    if t == "phi":
        return is_resolved(v[2]) and is_resolved(v[3])
    return False


class Ctx:
    def __init__(self, proto, upvals=None):
        self.f = proto
        self.upvals = upvals or {}
        self.nextid = 0
        self.visited = set()
        self.defs = []        # (table value, key, closure path)
        self.closures = {}    # path -> captured values
        self.opcount = {}
        self.top = None
        self.unknown_ops = 0
        self.stats = {"args": 0, "args_resolved": 0, "calls": 0, "conds": 0, "conds_complex": 0}


def rk(ctx, regs, x):
    if x >= RK_BIT:
        return ("k", ctx.f.consts[x - RK_BIT])
    return regs.get(x, ("unk", "R%d" % x))


def _neg(e):
    return ("not", e)


def e_str(e):
    t = e[0]
    if t == "T":
        return "true"
    if t == "F":
        return "false"
    if t == "atom":
        return e[1]
    if t == "not":
        inner = e[1]
        if inner[0] == "atom":
            return "not " + inner[1] if not inner[1].startswith("(") else "not " + inner[1]
        return "not (%s)" % e_str(inner)
    if t == "and":
        return " and ".join(e_str(x) if x[0] != "or" else "(%s)" % e_str(x) for x in e[1])
    if t == "or":
        return " or ".join(e_str(x) for x in e[1])
    return "?"


def _and(a, b):
    if a[0] == "F" or b[0] == "F":
        return ("F",)
    if a[0] == "T":
        return b
    if b[0] == "T":
        return a
    return ("and", (a[1] if a[0] == "and" else [a]) + (b[1] if b[0] == "and" else [b]))


def _or(a, b):
    if a[0] == "T" or b[0] == "T":
        return ("T",)
    if a[0] == "F":
        return b
    if b[0] == "F":
        return a
    return ("or", (a[1] if a[0] == "or" else [a]) + (b[1] if b[0] == "or" else [b]))


def _not(a):
    if a[0] == "T":
        return ("F",)
    if a[0] == "F":
        return ("T",)
    if a[0] == "not":
        return a[1]
    return ("not", a)


def fall_atom(ctx, regs, pc):
    """Expression under which the conditional pair at pc does NOT take its jump (the body side)."""
    name, a, b, c = decode_ins(ctx.f.code[pc])
    if name in ("EQ", "LT", "LE"):
        op = {"EQ": "==", "LT": "<", "LE": "<="}[name]
        l, r = rk(ctx, regs, b), rk(ctx, regs, c)
        text = "%s %s %s" % (render(l), op, render(r))
        # jump when (cmp == A): body when cmp != A
        return ("atom", text) if a == 0 else _not(("atom", text))
    if name == "TEST":
        t = render(regs.get(a, ("unk", "R%d" % a)))
        # jump when isfalse(ra) != C : body when truthiness == (C==0)
        return ("atom", t) if c == 0 else _not(("atom", t))
    t = render(regs.get(b, ("unk", "R%d" % b)))  # TESTSET
    return ("atom", t) if c == 0 else _not(("atom", t))


def jmp_target(code, j):
    d = decode_ins(code[j])
    return j + 1 + d[2]


def is_pair(code, pc):
    if pc + 1 >= len(code):
        return False
    d = decode_ins(code[pc])
    d2 = decode_ins(code[pc + 1])
    return d is not None and d2 is not None and d[0] in COND_OPS and d2[0] == "JMP"


def run_block(ctx, regs, start, end):
    """Symbolically run code[start:end]; return an ordered list of structured steps."""
    f, code = ctx.f, ctx.f.code
    steps = []
    pc = start
    while pc < end:
        ctx.visited.add(pc)
        d = decode_ins(code[pc])
        if d is None:
            ctx.unknown_ops += 1
            pc += 1
            continue
        name, a, b, c = d
        if name in COND_OPS and is_pair(code, pc):
            pc = do_cond(ctx, regs, pc, end, steps)
            continue
        if name == "MOVE":
            regs[a] = regs.get(b, ("unk", "R%d" % b))
        elif name == "LOADK":
            regs[a] = ("k", f.consts[b])
        elif name == "LOADBOOL":
            regs[a] = ("k", bool(b))
            if c:
                ctx.visited.add(pc + 1)
                pc += 1
        elif name == "LOADNIL":
            for r in range(a, b + 1):
                regs[r] = ("k", None)
        elif name == "GETUPVAL":
            regs[a] = ctx.upvals.get(b, ("upval", b))
        elif name == "GETGLOBAL":
            regs[a] = ("global", f.consts[b])
        elif name == "SETUPVAL":
            steps.append({"op": "setupval", "index": b, "value": render(regs.get(a, ("unk", "R%d" % a)))})
        elif name == "SETGLOBAL":
            steps.append({"op": "setglobal", "name": f.consts[b], "value": render(regs.get(a, ("unk", "R%d" % a)))})
        elif name == "GETTABLE":
            base, key = regs.get(b, ("unk", "R%d" % b)), rk(ctx, regs, c)
            if key[0] == "k" and isinstance(key[1], str) and DEF_RE.match(key[1]) and base == ("param", 0):
                regs[a] = ("def", key[1])
            elif base[0] == "table" and key[0] == "k" and key[1] in base[1]:
                regs[a] = base[1][key[1]]
            else:
                regs[a] = ("field", base, key)
        elif name == "SELF":
            recv = regs.get(b, ("unk", "R%d" % b))
            key = rk(ctx, regs, c)
            regs[a + 1] = recv
            regs[a] = ("method", recv, key[1] if key[0] == "k" else render(key))
        elif name == "SETTABLE":
            base, key, val = regs.get(a, ("unk", "R%d" % a)), rk(ctx, regs, b), rk(ctx, regs, c)
            if base[0] == "table":
                base[1][key[1] if key[0] == "k" else render(key)] = val
            elif val[0] == "closure" and key[0] == "k":
                ctx.defs.append((render(base), key[1], val[1]))
            else:
                steps.append({"op": "settable", "table": render(base), "key": render(key), "value": render(val)})
        elif name == "NEWTABLE":
            regs[a] = ("table", {})
        elif name == "SETLIST":
            t = regs.get(a)
            n = b if b else 0
            if t and t[0] == "table":
                base = (c - 1) * 50 if c else 0
                for i in range(1, n + 1):
                    t[1][base + i] = regs.get(a + i, ("unk", "R%d" % (a + i)))
        elif name in ARITH:
            regs[a] = ("bin", ARITH[name], rk(ctx, regs, b), rk(ctx, regs, c))
        elif name in ("UNM", "NOT", "LEN"):
            regs[a] = ("un", {"UNM": "-", "NOT": "not ", "LEN": "#"}[name], regs.get(b, ("unk", "R%d" % b)))
        elif name == "CONCAT":
            regs[a] = ("concat", [regs.get(x, ("unk", "R%d" % x)) for x in range(b, c + 1)])
        elif name == "JMP":
            tgt = pc + 1 + b
            if tgt > pc + 1 and tgt < len(code) and decode_ins(code[tgt])[0] == "TFORLOOP":
                pc = do_tfor(ctx, regs, pc, tgt, steps)
                continue
            if tgt != end:  # a forward jump to the end of the enclosing block is structural, not a step
                steps.append({"op": "jmp", "target": tgt, "dir": "back" if tgt <= pc else "forward"})
        elif name == "CLOSURE":
            child = f.protos[b]
            caps = []
            for k in range(child.nups):
                ctx.visited.add(pc + 1 + k)
                pd = decode_ins(code[pc + 1 + k])
                if pd and pd[0] == "MOVE":
                    caps.append(regs.get(pd[2], ("unk", "R%d" % pd[2])))
                elif pd and pd[0] == "GETUPVAL":
                    caps.append(ctx.upvals.get(pd[2], ("upval", pd[2])))
                else:
                    caps.append(("unk", "capture"))
            ctx.closures[child.path] = caps
            regs[a] = ("closure", child.path)
            pc += child.nups
        elif name in ("CALL", "TAILCALL"):
            pc = do_call(ctx, regs, pc, steps, tail=(name == "TAILCALL"))
            continue
        elif name == "RETURN":
            vals = []
            if b == 0:
                top = ctx.top if ctx.top is not None else a
                vals = [regs.get(x, ("unk", "R%d" % x)) for x in range(a, top + 1)]
            else:
                vals = [regs.get(x, ("unk", "R%d" % x)) for x in range(a, a + b - 1)]
            steps.append({"op": "return", "values": [to_json(v) for v in vals]})
        elif name == "FORPREP":
            pc = do_for(ctx, regs, pc, steps)
            continue
        elif name == "VARARG":
            for r in range(a, a + (b - 1 if b else 1)):
                regs[r] = ("vararg",)
            ctx.top = a
        elif name in ("CLOSE", "FORLOOP", "TFORLOOP"):
            pass
        else:
            ctx.unknown_ops += 1
        pc += 1
    return steps


def do_call(ctx, regs, pc, steps, tail=False):
    code = ctx.f.code
    name, a, b, c = decode_ins(code[pc])
    fn = regs.get(a, ("unk", "R%d" % a))
    if b == 0:
        top = ctx.top if ctx.top is not None else a
        argregs = list(range(a + 1, top + 1))
    else:
        argregs = list(range(a + 1, a + b))
    argv = [regs.get(x, ("unk", "R%d" % x)) for x in argregs]
    cid = ctx.nextid
    ctx.nextid += 1
    if fn[0] == "method":
        recv, mname = fn[1], fn[2]
        argv = argv[1:]  # first is the self copy
        callv = ("call", cid, recv, mname, argv)
        step = {"op": "call", "id": cid, "recv": to_json(recv), "recvText": render(recv), "method": mname,
                "args": [to_json(x) for x in argv], "argsText": [render(x) for x in argv]}
        getter = GETTER_RE.match(mname) is not None
    else:
        callv = ("call", cid, None, fn if fn[0] != "global" else fn[1], argv)
        step = {"op": "call", "id": cid, "recv": None, "recvText": None,
                "method": fn[1] if fn[0] == "global" else render(fn), "args": [to_json(x) for x in argv],
                "argsText": [render(x) for x in argv], "plain": True}
        getter = False
    ctx.stats["calls"] += 1
    for x in argv:
        ctx.stats["args"] += 1
        ctx.stats["args_resolved"] += 1 if is_resolved(x) else 0
    if c == 1:
        steps.append(step)
    else:
        if c >= 2:
            for i in range(c - 1):
                regs[a + i] = callv if i == 0 else ("ret", callv, i)
            step["results"] = c - 1
        else:
            regs[a] = callv
            ctx.top = a
            step["results"] = "multi"
        if not getter:
            steps.append(step)
    if c == 1:
        for r in range(a, a + 1):
            regs[r] = ("unk", "spent")
    if tail:
        steps.append({"op": "return", "values": ["<tailcall>"]})
    return pc + 1


def try_value_shortcircuit(ctx, regs, pc, end):
    """TEST/TESTSET + JMP that guards pure value code writing the tested register is `a or b` / `a and b`
    used as a value (e.g. `(Q0 accepted or Q1 accepted) == false`). Returns the pc after the expression or None."""
    code = ctx.f.code
    d = decode_ins(code[pc])
    if d[0] not in ("TEST", "TESTSET"):
        return None
    tgt = jmp_target(code, pc + 1)
    if not (pc + 2 < tgt <= end):
        return None
    reg = d[1]
    srcreg = d[1] if d[0] == "TEST" else d[2]
    scratch = dict(regs)
    saved = dict(ctx.stats)
    sub = run_block(ctx, scratch, pc + 2, tgt)
    if sub or scratch.get(reg) is regs.get(reg):
        ctx.stats = saved
        return None
    left = regs.get(srcreg, ("unk", "R%d" % srcreg))
    # TEST/TESTSET C=1: jump (keep left) when left is truthy -> `or`; C=0: jump when falsy -> `and`
    op = "or" if d[3] == 1 else "and"
    regs[reg] = ("bin", op, left, scratch[reg])
    ctx.visited.add(pc)
    ctx.visited.add(pc + 1)
    return tgt


def do_cond(ctx, regs, pc, end, steps):
    f, code = ctx.f, ctx.f.code
    v = try_value_shortcircuit(ctx, regs, pc, end)
    if v is not None:
        return v
    ctx.stats["conds"] += 1
    # contiguous run of conditional pairs
    run = []
    q = pc
    while q < end and is_pair(code, q):
        run.append((q, jmp_target(code, q + 1)))
        q += 2
    run_end = q
    # cut the chain where a pair's far target differs from the first far target (nested if with its own end)
    far = None
    cut = len(run)
    for i, (p, t) in enumerate(run):
        if t > run_end:
            if far is None:
                far = t
            elif t != far:
                cut = i
                break
    run = run[:cut]
    body = run[-1][0] + 2
    end_t = far if far is not None else None
    if end_t is None:
        # all targets fall inside the run: take the largest as the end
        end_t = max(t for _, t in run)
    # expression: reach BODY from the first pair
    atoms = {p: fall_atom(ctx, regs, p) for p, _ in run}
    tmap = dict(run)
    memo = {}

    def E(p):
        if p == body:
            return ("T",)
        if p not in tmap:
            return ("F",)
        if p in memo:
            return memo[p]
        t = tmap[p]
        nxt = p + 2
        tt = ("T",) if t == body else (E(t) if t in tmap and t > p else ("F",))
        r = _or(_and(atoms[p], E(nxt)), _and(_not(atoms[p]), tt))
        memo[p] = r
        return r
    cond = E(pc)
    simple = len(run) == 1
    if not simple:
        ctx.stats["conds_complex"] += 1
    for p, _ in run:
        ctx.visited.add(p)
        ctx.visited.add(p + 1)
    # for TESTSET / value materialisation patterns the written register becomes unknown
    d0 = decode_ins(code[pc])
    if d0[0] == "TESTSET":
        regs[d0[1]] = ("unk", "testset")
    # body extent
    last = end_t - 1
    kind = "if"
    then_end, else_rng = end_t, None
    if end_t <= pc:
        # backward conditional jump: repeat-until tail; record and move on
        steps.append({"op": "until_jump_back", "cond": e_str(cond), "target": end_t})
        return run[-1][0] + 2
    if last > body - 1 and last < len(code):
        dl = decode_ins(code[last])
        if dl and dl[0] == "JMP":
            tgt = jmp_target(code, last)
            if tgt <= pc:
                kind = "while"
                then_end = last
            elif tgt > end_t:
                else_rng = (end_t, tgt)
                then_end = last
                ctx.visited.add(last)
    snap = dict(regs)
    then_regs = dict(snap)
    then_steps = run_block(ctx, then_regs, body, min(then_end, end))
    node = {"op": kind, "cond": e_str(cond), "then": then_steps}
    after = then_end
    written = set(r for r in then_regs if then_regs[r] is not snap.get(r))
    if kind == "while":
        after = end_t
        ctx.visited.add(last)
    if else_rng:
        else_regs = dict(snap)
        else_steps = run_block(ctx, else_regs, else_rng[0], min(else_rng[1], end))
        node["else"] = else_steps
        written |= set(r for r in else_regs if else_regs[r] is not snap.get(r))
        after = else_rng[1]
    elif kind == "if":
        after = end_t
    for r in written:
        if kind == "if":
            tv = then_regs.get(r, ("unk", "branch-merge"))
            ev = (else_regs if else_rng else snap).get(r, ("unk", "branch-merge"))
            regs[r] = ("phi", e_str(cond), tv, ev) if tv != ev else tv
        else:
            regs[r] = ("unk", "branch-merge")
    steps.append(node)
    return after


def do_for(ctx, regs, pc, steps):
    code = ctx.f.code
    name, a, b, c = decode_ins(code[pc])
    loop = pc + 1 + b
    ctx.visited.add(loop)
    snap = dict(regs)
    inner = dict(snap)
    for r in (a, a + 1, a + 2, a + 3):
        inner[r] = ("unk", "loop-var")
    body = run_block(ctx, inner, pc + 1, loop)
    steps.append({"op": "for", "init": [render(regs.get(a + i, ("unk", "R"))) for i in range(3)], "body": body})
    for r in inner:
        if inner[r] is not snap.get(r):
            regs[r] = ("unk", "loop-merge")
    return loop + 1


def do_tfor(ctx, regs, pc, tfor_pc, steps):
    code = ctx.f.code
    name, a, b, c = decode_ins(code[tfor_pc])
    ctx.visited.add(tfor_pc)
    snap = dict(regs)
    inner = dict(snap)
    for r in range(a, a + 3 + c + 1):
        inner[r] = ("unk", "loop-var")
    body = run_block(ctx, inner, pc + 1, tfor_pc)
    steps.append({"op": "foreach", "iter": render(regs.get(a, ("unk", "R"))), "body": body})
    for r in inner:
        if inner[r] is not snap.get(r):
            regs[r] = ("unk", "loop-merge")
    nxt = tfor_pc + 1
    if nxt < len(code) and decode_ins(code[nxt])[0] == "JMP":
        ctx.visited.add(nxt)
        nxt += 1
    return nxt


def analyse_proto(f, upvals=None):
    ctx = Ctx(f, upvals)
    regs = {i: ("param", i) for i in range(f.nparams)}
    steps = run_block(ctx, regs, 0, len(f.code))
    return ctx, steps


def analyse(root: Proto):
    """Analyse every prototype. Returns dict: functions [{path,name,nparams,steps,...}], stats."""
    funcs = {}
    order = []
    names = {}
    agg = {"instructions": 0, "visited": 0, "unknown_ops": 0, "calls": 0, "args": 0, "args_resolved": 0,
           "conds": 0, "conds_complex": 0}
    opcount = {}
    captured = {}

    def walk(f):
        ctx, steps = analyse_proto(f, {i: v for i, v in enumerate(captured.get(f.path, []))})
        for tbl, key, path in ctx.defs:
            names[path] = key
        for path, caps in ctx.closures.items():
            captured[path] = caps
        funcs[f.path] = (f, steps)
        order.append(f.path)
        agg["instructions"] += len(f.code)
        agg["visited"] += len([p for p in ctx.visited if p < len(f.code)])
        agg["unknown_ops"] += ctx.unknown_ops
        for k in ("calls", "args", "args_resolved", "conds", "conds_complex"):
            agg[k] += ctx.stats[k]
        for ins in f.code:
            dd = decode_ins(ins)
            if dd:
                opcount[dd[0]] = opcount.get(dd[0], 0) + 1
        for p in f.protos:
            walk(p)

    walk(root)
    out = []
    for path in order:
        f, steps = funcs[path]
        out.append({"path": path, "name": names.get(path), "params": f.nparams, "lines": [f.line, f.lastline],
                    "steps": steps})
    return {"functions": out, "stats": agg, "opcodes": opcount}
