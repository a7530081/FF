"""SeString evaluator for TC Action/Trait description text.

Ported from work/job_audit_2026-12-04/sestr.py and extended:
- every macro and expression opcode consumes its operands correctly;
- unknown macros, opcodes and player parameters are reported, never silently
  treated as zero, so callers can lower the parse confidence;
- the job (player parameter 68) and level (player parameter 72) are the only
  inputs; other parameters are reported as `unknownParameter`.

Encoding reference: SeString payload layout as used by Lumina/SaintCoinach
(0x02 <type> <len-expr> <payload> 0x03). Only behaviour observed in the
installed TC sheets is evaluated; see census() for the observed inventory.
"""
from __future__ import annotations

from collections import Counter

PARAM_JOB = 68
PARAM_LEVEL = 72

MACRO_NAMES = {
    0x06: "SetResetTime", 0x07: "SetTime", 0x08: "If", 0x09: "Switch", 0x0A: "PcName",
    0x0B: "IfPcGender", 0x0C: "IfPcName", 0x0D: "Josa", 0x0E: "Josaro", 0x0F: "IfSelf",
    0x10: "NewLine", 0x11: "Wait", 0x12: "Icon", 0x13: "Color", 0x14: "EdgeColor",
    0x15: "ShadowColor", 0x16: "SoftHyphen", 0x17: "Key", 0x18: "Scale", 0x19: "Bold",
    0x1A: "Italic", 0x1B: "Edge", 0x1C: "Shadow", 0x1D: "NonBreakingSpace", 0x1E: "Icon2",
    0x1F: "Hyphen", 0x20: "Num", 0x21: "Hex", 0x22: "Kilo", 0x23: "Byte", 0x24: "Sec",
    0x25: "Time", 0x26: "Float", 0x27: "Link", 0x28: "Sheet", 0x29: "String", 0x2A: "Caps",
    0x2B: "Head", 0x2C: "Split", 0x2D: "HeadAll", 0x2E: "Fixed", 0x2F: "Lower",
    0x30: "JaNoun", 0x31: "EnNoun", 0x32: "DeNoun", 0x33: "FrNoun", 0x34: "ChNoun",
    0x40: "LowerHead", 0x48: "ColorType", 0x49: "EdgeColorType", 0x50: "Digit",
    0x51: "Ordinal", 0x60: "Sound", 0x61: "LevelPos",
}
# Macros that only change presentation; their payload is ignored safely.
STYLE_MACROS = {0x12, 0x13, 0x14, 0x15, 0x18, 0x19, 0x1A, 0x1B, 0x1C, 0x1E, 0x48, 0x49, 0x60, 0x27}


class Evaluation:
    def __init__(self):
        self.issues: Counter = Counter()
        self.params: set[int] = set()
        self.thresholds: set[tuple[int, int]] = set()  # (param, compared constant)


def _read_expr(b: bytes, i: int, env: dict, ev: Evaluation):
    t = b[i]
    i += 1
    if 0x01 <= t <= 0xCF:
        return t - 1, i
    if 0xF0 <= t <= 0xFE:
        m = t + 1
        value = 0
        for bit in (8, 4, 2, 1):
            value <<= 8
            if m & bit:
                value |= b[i]
                i += 1
        return value, i
    if t == 0xFF:
        n, i = _read_expr(b, i, env, ev)
        return ("s", bytes(b[i:i + n])), i + n
    if 0xE0 <= t <= 0xE5:
        left, i = _read_expr(b, i, env, ev)
        right, i = _read_expr(b, i, env, ev)
        if isinstance(left, tuple) or isinstance(right, tuple):
            ev.issues["string-comparison"] += 1
            return 0, i
        return int({0xE0: left >= right, 0xE1: left > right, 0xE2: left <= right,
                    0xE3: left < right, 0xE4: left == right, 0xE5: left != right}[t]), i
    if t in (0xE8, 0xE9, 0xEA, 0xEB):
        key, i = _read_expr(b, i, env, ev)
        if t == 0xE9 and isinstance(key, int):
            ev.params.add(key)
            if key in env:
                return env[key], i
            ev.issues[f"unknownPlayerParameter:{key}"] += 1
            return 0, i
        ev.issues[f"unsupportedParameterKind:0x{t:02X}:{key}"] += 1
        return 0, i
    if 0xD8 <= t <= 0xDF:
        ev.issues[f"timePlaceholder:0x{t:02X}"] += 1
        return 0, i
    if t == 0xEC:
        ev.issues["stackColor"] += 1
        return 0, i
    ev.issues[f"unknownExpression:0x{t:02X}"] += 1
    return 0, i


def _record_thresholds(payload: bytes, ev: Evaluation):
    """Record (param, constant) pairs compared in an If condition."""
    if len(payload) >= 4 and 0xE0 <= payload[0] <= 0xE5 and payload[1] == 0xE9:
        try:
            key, j = _read_expr(payload, 2, {}, Evaluation())
            const, _ = _read_expr(payload, j, {}, Evaluation())
            if isinstance(key, int) and isinstance(const, int):
                ev.thresholds.add((key, const))
        except IndexError:
            pass


def evaluate(b: bytes, env: dict, ev: Evaluation | None = None) -> str:
    ev = ev if ev is not None else Evaluation()
    out = []
    i, n = 0, len(b)
    while i < n:
        if b[i] != 0x02:
            j = i
            while j < n and b[j] != 0x02:
                j += 1
            out.append(b[i:j].decode("utf-8", errors="replace"))
            i = j
            continue
        typ = b[i + 1]
        length, j = _read_expr(b, i + 2, env, ev)
        payload = b[j:j + length]
        i = j + length + 1  # skip 0x03 terminator
        if typ == 0x08:
            _record_thresholds(payload, ev)
            try:
                cond, p = _read_expr(payload, 0, env, ev)
                then, p = _read_expr(payload, p, env, ev)
                other, p = _read_expr(payload, p, env, ev) if p < len(payload) else (("s", b""), p)
            except IndexError:
                ev.issues["truncatedIf"] += 1
                continue
            chosen = then if (cond if isinstance(cond, int) else 0) else other
            out.append(evaluate(chosen[1], env, ev) if isinstance(chosen, tuple) else str(chosen))
        elif typ == 0x09:
            try:
                sel, p = _read_expr(payload, 0, env, ev)
                cases = []
                while p < len(payload):
                    case, p = _read_expr(payload, p, env, ev)
                    cases.append(case)
            except IndexError:
                ev.issues["truncatedSwitch"] += 1
                continue
            if isinstance(sel, int) and 1 <= sel <= len(cases):
                c = cases[sel - 1]
                out.append(evaluate(c[1], env, ev) if isinstance(c, tuple) else str(c))
            else:
                ev.issues["switchOutOfRange"] += 1
        elif typ == 0x10:
            out.append("\n")
        elif typ in (0x16, 0x1F):
            out.append("-" if typ == 0x1F else "")
        elif typ == 0x1D:
            out.append(" ")
        elif typ in (0x20, 0x50):
            try:
                value, _ = _read_expr(payload, 0, env, ev)
                out.append(str(value) if isinstance(value, int) else evaluate(value[1], env, ev))
            except IndexError:
                ev.issues["truncatedNum"] += 1
        elif typ in STYLE_MACROS:
            pass
        else:
            ev.issues[f"unhandledMacro:{MACRO_NAMES.get(typ, hex(typ))}"] += 1
    return "".join(out)


def text(raw_hex: str, job: int, level: int, ev: Evaluation | None = None) -> str:
    return evaluate(bytes.fromhex(raw_hex), {PARAM_JOB: job, PARAM_LEVEL: level}, ev).replace("　", " ")


def census(raw: bytes, counter: Counter, params: Counter):
    """Inventory macro types and player parameters in raw SeString bytes (all branches)."""
    i, n = 0, len(raw)
    while i < n:
        if raw[i] != 0x02:
            i += 1
            continue
        typ = raw[i + 1]
        ev = Evaluation()
        try:
            length, j = _read_expr(raw, i + 2, {}, ev)
        except IndexError:
            counter["truncated"] += 1
            return
        payload = raw[j:j + length]
        counter[MACRO_NAMES.get(typ, hex(typ))] += 1
        # walk payload expressions, recursing into string expressions
        p = 0
        while p < len(payload):
            e = Evaluation()
            try:
                value, p2 = _read_expr(payload, p, {}, e)
            except IndexError:
                counter["truncatedPayload"] += 1
                break
            for key in e.params:
                params[key] += 1
            for issue in e.issues:
                if not issue.startswith("unknownPlayerParameter"):
                    counter["expr:" + issue] += 1
            if isinstance(value, tuple):
                census(value[1], counter, params)
            if p2 <= p:
                break
            p = p2
        i = j + length + 1
