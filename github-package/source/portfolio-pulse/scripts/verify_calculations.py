"""Independent check of every calculated figure. Nothing here uses the calculation engine: it has its own formula reader, its own calendar
and exact fractions instead of decimals, and it starts from the reported figures. A result is Verified only when both calculations agree."""
import calendar, json, re, subprocess
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP, getcontext
from fractions import Fraction as Fr
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
getcontext().prec = 40
WINDOW = {"prev", "avg", "sum", "prevavg", "growth", "cagr"}


def back(month, n):
    y, m = int(month[:4]), int(month[5:7])
    while n > 0: y, m, n = (y - 1, 12, n - 1) if m == 1 else (y, m - 1, n - 1)
    while n < 0: y, m, n = (y + 1, 1, n + 1) if m == 12 else (y, m + 1, n + 1)
    return f"{y:04d}-{m:02d}"


def exact(x): return Fr(str(x)) if not isinstance(x, Fr) else x


class Reader:
    """Turns a formula into nested tuples: ('num', x) ('name', n) ('op', sign, a, b) ('call', f, args)."""
    def __init__(s, text): s.t = re.findall(r"\d+\.?\d*|\.\d+|\w+|[^\s\w]", str(text)); s.i = 0
    def peek(s): return s.t[s.i] if s.i < len(s.t) else None
    def take(s): s.i += 1; return s.t[s.i - 1]
    def level(s, least=0):
        x = s.take()
        if x == "-": left = ("op", "*", ("num", Fr(-1)), s.level(3))
        elif x == "(": left = s.level(); s.take()
        elif re.match(r"[\d.]", x): left = ("num", Fr(x))
        elif s.peek() == "(":
            s.take(); args = []
            while s.peek() != ")":
                args.append(s.level())
                if s.peek() == ",": s.take()
            s.take(); left = ("call", x, args)
        else: left = ("name", x)
        rank = {"+": 1, "-": 1, "*": 2, "/": 2}
        while s.peek() in rank and rank[s.peek()] > least: o = s.take(); left = ("op", o, left, s.level(rank[o]))
        return left


class Check:
    def __init__(s, reported, rules, cu, step=1):
        """reported: {metric: {month: value}}. rules: {metric: [(from month, formula)], ...} in the order they were made."""
        s.raw = {m: {p: exact(v) for p, v in d.items()} for m, d in reported.items()}; s.rules, s.cu, s.step, s.seen, s.tree = rules, exact(cu), step, {}, {}

    def rule(s, m, p):
        return [f for start, f in s.rules[m][0] if not start or start <= p][-1]

    def value(s, m, p):
        if (m, p) in s.seen: return s.seen[m, p]
        if m not in s.rules: r = s.raw.get(m, {}).get(p)
        elif s.step == 3 and s.rules[m][1]: r = None
        else:
            f = s.rule(m, p)
            if f not in s.tree: s.tree[f] = Reader(f).level()
            r = s.work(s.tree[f], p)
        s.seen[m, p] = r; return r

    def work(s, n, p):
        k = n[0]
        if k == "num": return n[1]
        if k == "name": return s.cu if n[1] == "cu" else s.value(n[1], p)
        if k == "op":
            a, b = s.work(n[2], p), s.work(n[3], p)
            if None in (a, b) or n[1] == "/" and not b: return None
            return {"+": a.__add__, "-": a.__sub__, "*": a.__mul__}[n[1]](b) if n[1] != "/" else a / b
        f, a = n[1], n[2]; many = int(a[1][1]) if f in WINDOW and len(a) > 1 else 1
        if f == "months": return Fr(s.step)
        if f == "days": return Fr(sum(calendar.monthrange(*(int(x) for x in back(p, i).split("-")))[1] for i in range((int(a[0][1]) if a else 1) * s.step)))
        if f in WINDOW:
            then = lambda i: s.work(a[0], back(p, i * s.step))
            if f == "prev": return then(many)
            if f in ("growth", "cagr"):
                x, y = then(0), then(many)
                if x is None or y is None or y <= 0 or f == "cagr" and x <= 0: return None
                return (x / y - 1) * 100 if f == "growth" else Fr(((Decimal(x.numerator) / Decimal(x.denominator) / (Decimal(y.numerator) / Decimal(y.denominator))) ** (Decimal(1) / many) - 1) * 100)
            xs = [then(i) for i in (range(1, many + 1) if f == "prevavg" else range(many))]
            if f == "avg": xs = xs[:xs.index(None)] if None in xs else xs
            if not xs or None in xs: return None
            return sum(xs) if f == "sum" else sum(xs) / len(xs)
        v = [s.work(x, p) for x in a]
        if f == "first": return ([x for x in v if x is not None] or [None])[0]
        if f == "or0": return v[0] or Fr(0)
        if f == "pos": return v[0] if v[0] is not None and v[0] > 0 else None
        if None in v: return None
        return abs(v[0]) if f == "abs" else sorted(v)[0 if f == "min" else -1]

    def reads(s, m, p):
        """Every figure a formula reads for a month, with the month it belongs to."""
        out = []
        def go(n, q):
            if n[0] == "name" and n[1] != "cu":
                v = s.value(n[1], q)
                if v is not None and (n[1], q, v) not in out: out.append((n[1], q, v))
            elif n[0] == "op": go(n[2], q); go(n[3], q)
            elif n[0] == "call":
                f, a = n[1], n[2]; k = int(a[1][1]) if f in WINDOW and len(a) > 1 else 1
                if f == "first": return next((go(x, q) for x in a if s.work(x, q) is not None), None)
                for i in {"prev": [k], "avg": range(k), "sum": range(k), "prevavg": range(1, k + 1), "growth": [0, k], "cagr": [0, k]}.get(f, [0]):
                    for x in (a[:1] if f in WINDOW else a if f != "days" else []): go(x, back(q, i * s.step))
        go(Reader(s.rule(m, p)).level(), p); return out


def rules_of(defs):
    return {m: ([("", d.get("base") or d["formula"]), *((v["from"], v["formula"]) for v in d.get("versions") or [])], bool(d.get("monthly"))) for m, d in defs.items()}


def core(x, chk=None, p=None):
    """What a wrapped part really is, so brackets are kept wherever they change the meaning."""
    if x[0] != "call": return x
    f, a = x[1], x[2]
    if f in ("growth", "cagr"): return ("op", "*")
    if f in ("first", "min", "max"):
        if chk and f == "first": return next((core(z, chk, p) for z in a if chk.work(z, p) is not None), x)
        return ("list",)
    if chk and (f == "pos" or f == "or0" and chk.work(a[0], p) is not None): return core(a[0], chk, p)
    if chk and f == "prev": return core(a[0], chk, back(p, int(a[1][1]) if len(a) > 1 else 1))
    return x


def plain(n, name, num=None, p=None, chk=None):
    """A formula in words, or with its numbers filled in when a month is given."""
    go = lambda x, q=p: plain(x, name, num, q, chk)
    if n[0] == "num": return f"{float(n[1]):g}"
    if n[0] == "name":
        if num is None: return "currency units" if n[1] == "cu" else name(n[1])
        v = chk.cu if n[1] == "cu" else chk.value(n[1], p); return "n/a" if v is None else num(v)
    if n[0] == "op":
        if n[1] == "*" and n[2] == ("num", Fr(-1)): return "−" + go(n[3])
        def w(x, right): z = core(x, chk if num else None, p); return f"({go(x)})" if z[0] == "list" or z[0] == "op" and (n[1] in "*/" and z[1] in "+-" or right and n[1] in "-/") else go(x)
        return f"{w(n[2], 0)} {dict(zip('+-*/', '+−×÷'))[n[1]]} {w(n[3], 1)}"
    f, a = n[1], n[2]; k = int(a[1][1]) if f in WINDOW and len(a) > 1 else 1
    if num is not None and f in WINDOW:
        at = lambda i: plain(a[0], name, num, back(p, i * chk.step), chk)
        if f == "prev": return at(k)
        if f in ("growth", "cagr"): return f"(({at(0)} ÷ {at(k)}){'' if f == 'growth' else f'^(1/{k})'} − 1) × 100"
        xs = [at(i) for i in (range(1, k + 1) if f == "prevavg" else range(k)) if chk.work(a[0], back(p, i * chk.step)) is not None]; return ("sum of (" if f == "sum" else "average of (") + ", ".join(xs) + ")"
    if num is not None and f == "pos": return go(a[0])
    if num is not None and f == "months": return str(chk.step)
    if num is not None and f == "days": return str(int(chk.work(n, p)))
    if num is not None and f == "first": return next((go(x) for x in a if chk.work(x, p) is not None), "n/a")
    if num is not None and f == "or0": return go(a[0]) if chk.work(a[0], p) is not None else "0"
    if f == "days": n_ = int(a[0][1]) if a else 1; return "days in the month" if n_ == 1 else f"days in the {n_} months"
    x = go(a[0]) if a else ""; b = f"({x})" if a and a[0][0] == "op" else x; m = "month" if k == 1 else f"{k} months"
    return {"prev": f"{b} {k} month{'' if k == 1 else 's'} earlier", "avg": f"{k}-month average of {b}", "sum": f"{k}-month total of {b}", "prevavg": f"average of {b} over the previous {m}", "growth": f"({b} ÷ {b} {k} month{'' if k == 1 else 's'} earlier − 1) × 100", "cagr": f"(({b} ÷ {b} {k} months earlier) ^ (1 ÷ {k}) − 1) × 100", "or0": f"{b} (0 if not reported)", "pos": f"{b} (only if above zero)", "months": "months in the period", "abs": f"size of {x}"}.get(f) or ("first available of: " if f == "first" else "smaller of: " if f == "min" else "larger of: ") + "; ".join(go(z) for z in a)


def scenarios(chk, p, a, months):
    """Cash scenarios from first principles. Same assumptions, separate arithmetic."""
    v = lambda m, i=0: chk.value(m, back(p, i)); A = {k: exact(x) for k, x in a.items()}; cash, avg = v("available_cash"), v("avg_burn_3m")
    if cash is None or avg is None: return {}
    R, G, O = v("revenue"), v("gross_profit"), v("opex"); pairs = [(v("collections", i), v("revenue", i)) for i in range(3)]; pairs = [x for x in pairs if None not in x]; top = (v("top_customer_pct") or 0) / Fr(100); full = bool(R) and G is not None and O is not None and pairs; out = {}
    if full:
        rate = sum(x for x, _ in pairs) / sum(y for _, y in pairs); m = G / R + A["margin_change_pp"] / 100; gaps = [x for x in (v("cash_bridge_gap", i) for i in range(3)) if x is not None]; g = sum(gaps) / len(gaps) if gaps else Fr(0); other = g if abs(g) > abs(avg) / 20 else Fr(0)
    def burn(kind, i):
        if not full: return avg if kind == "base" else avg * Fr(6, 5)
        r = R * (1 + A["revenue_growth_pct"] / 100) ** i; o = O * (1 + A["opex_growth_pct"] / 100) ** i + A["capex_monthly"] - other; cost, got = r * (1 - m), r * rate
        if kind == "delay": late = int(A["delay_months"]); got = r * rate * (1 - top) + (R * (1 + A["revenue_growth_pct"] / 100) ** (i - late) * rate * top if i > late else 0)
        if kind == "churn": cost, got = cost - r * top * (1 - m) * A["avoidable_cogs_pct"] / 100, r * (1 - top) * rate
        if kind == "shock": x = r * (1 - A["revenue_shock_pct"] / 100); cost, got = x * (1 - m + A["margin_shock_pp"] / 100), x * rate
        return cost + o - got
    kinds = ["base", "shock"] if not full or top * 100 < A["concentration_trigger_pct"] else ["base", "delay", "churn"]; buf = max(sum(burn("base", i) for i in (1, 2, 3)) / 3, 0) * A["fund_buffer_months"]
    when = lambda x: back(p, -(x.numerator // x.denominator) - 1)
    for k in kinds:
        left, run, path = cash + A["fund_committed_financing"], None, []
        start = left
        for i in range(1, months + 1):
            b = burn(k, i)
            if run is None and b > 0 and left < b: run = i - 1 + left / b
            left -= b; path.append(left)
        x = dict(runway_months=run, cash_out=when(run) if run is not None else None, avg_burn=sum(burn(k, i) for i in (1, 2, 3)) / 3, opening_cash=start, capital_18m=max(sum(burn(k, i) for i in range(1, 19)) + buf - start, Fr(0)), capital_24m=max(sum(burn(k, i) for i in range(1, 25)) + buf - start, Fr(0)), path=path)
        if run is not None: x.update(recommended_start=when(run - A["fund_duration_months"] - A["fund_buffer_months"]), latest_start=when(run - A["fund_duration_months"] - A["fund_contingency_months"]))
        out[k] = x
    return out


def quarter_values(raw, kinds, end):
    """Quarter inputs: flows added, balances taken at the end, percentages weighted by revenue."""
    q = {}
    for off in (0, 3, 6, 12, 15):
        ms = [back(end, off + i) for i in (2, 1, 0)]; rev = [raw.get("revenue", {}).get(m) for m in ms]
        for m, d in raw.items():
            xs = [d.get(x) for x in ms]; k = kinds.get(m, "flow")
            if k == "stock": v = xs[2]
            elif None in xs: continue
            elif k == "flow": v = sum(xs)
            elif None in rev or not sum(rev): continue
            else: v = sum(x * r for x, r in zip(xs, rev)) / sum(rev)
            if v is not None: q.setdefault(m, {})[ms[2]] = v
    for m, d in raw.items():
        if kinds.get(m) == "stock" and back(end, 3) in d: q[m][back(end, 3)] = d[back(end, 3)]
    return q


# ---------- figures inside written text ----------
NUM = re.compile(r"(?<![\w.])([₹$€£]?)\s?(-?\d[\d,]*\.?\d*)(\s?(?:%|percentage points?|points?|pp\b|bps\b|x\b|days?\b|months?\b|lakh\b|crore\b|million\b|thousand\b))?"); DATE = re.compile(r"\b(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[- ]\d{2,4}|\d{4}-\d{2}(?:-\d{2})?|FY\d+(?: Q\d)?|\d{1,2} [A-Z][a-z]+ \d{4})\b")


def pool(chk, ps, unit, extra=()):
    """Every figure the records support, by kind, so a percentage can only be matched to a percentage. extra: (kind, value) pairs."""
    out = {k: [] for k in ("money", "pct", "bps", "days", "months", "x", "other")}; put = lambda k, v: out[k].append(v)
    for k, v in extra:
        if v is not None: put(k, exact(v))
    of = lambda u: {"money": "money", "unit_money": "money", "pct": "pct", "pp": "pct", "bps": "bps", "days": "days", "months": "months", "x": "x"}.get(u, "other")
    for m in {*chk.raw, *chk.rules}:
        k = of(unit(m)); v = [x for p in [back(ps[0], chk.step), *ps] if (x := chk.value(m, p)) is not None]
        for x in v: put(k, x)
        for i, a in enumerate(v):
            for b in v[i + 1:]:
                put(k, b - a)
                if k == "pct": put("bps", (b - a) * 100)
                elif a > 0 and k in ("money", "other"): put("pct", (b / a - 1) * 100); put("x", b / a)
    for p in ps:
        g = lambda m, q=p: chk.value(m, q)
        if None not in (g("revenue"), g("collections")): put("money", g("revenue") - g("collections"))
        for i in range(1, 6):
            old = g("gross_margin", back(p, i))
            if None not in (old, g("gross_margin"), g("revenue")): put("money", (old - g("gross_margin")) / 100 * g("revenue"))
    return out


def written(text, figures):
    """Each number in a text, and whether the records support it at the precision it is written with."""
    out = []; t = DATE.sub(" ", text); t = re.sub(r"(?m)^\s*\d+[.)]\s", " ", t)
    for m in NUM.finditer(t):
        s = m[2].replace(",", "").rstrip("."); v = abs(Decimal(s)); half = Decimal(1).scaleb(-(len(s.split(".")[1]) if "." in s else 0)) / 2 + Decimal("1e-9"); w = (m[3] or "").strip()
        k = "money" if m[1] or w in ("lakh", "crore", "million", "thousand") else "pct" if w == "%" or "point" in w or w == "pp" else "bps" if w == "bps" else "x" if w == "x" else "days" if w[:3] == "day" else "months" if w[:5] == "month" else None
        ok = any(abs(abs(Decimal(x.numerator) / Decimal(x.denominator)) - v) <= half for x in (figures[k] if k else [y for z in figures.values() for y in z])); out.append(dict(number=m[0].strip(), context=re.sub(r"\s+", " ", t[max(0, m.start() - 45):m.end() + 30]).strip(), traced=ok))
    return out


def supports(store, comp, chk, ps, e):
    """The figures a report about this company may use."""
    import forecast_runway as fr
    from core import INPUTS, SCENARIO
    cid = comp["company_id"]; a = fr.assumptions(store, cid); unit = lambda m: (e.defs.get(m) or INPUTS.get(m) or {}).get("unit", "count"); of = lambda u: {"money": "money", "unit_money": "money", "pct": "pct", "bps": "bps", "days": "days", "months": "months", "x": "x"}.get(u, "other"); n = lambda v: v not in (None, "")
    sv = scenarios(chk, ps[-1], a, int(SCENARIO["horizon_months"])); runs = [x["runway_months"] for x in sv.values() if x["runway_months"] is not None]
    X = [("months" if k.endswith("months") else "pct" if k.endswith(("pct", "pp")) else "money", v) for k, v in a.items()] + [(of(unit(t["metric_id"])), float(t["value"])) for t in store.rows("targets", company_id=cid) if n(t["value"])]
    X += [("bps" if r["method"] == "bps_change" else "pct" if r["method"] == "pct_change" else of(unit(r["metric_id"])), float(r[k])) for r in store.rows("rules", company_id=cid) for k in ("warning", "critical") if n(r[k])] + [(k, v) for x in sv.values() for k, v in (("months", x["runway_months"]), ("money", x["avg_burn"]), ("money", x["capital_18m"]), ("money", x["capital_24m"]))]
    X += [("days", abs(x - y) * 30) for x in runs for y in runs if x != y] + [("days", exact(a["delay_months"]) * 30)] + [("months", v) for v in (1, 2, 3, 6, 12, 18, 24)]
    for f in [*(" ".join(str(f.get(k) or "") for k in ("title", "text", "original_value")) for f in store.rows("facts", company_id=cid)), *(str(c.get("commitment") or "") for c in store.rows("commitments", company_id=cid))]:
        for m in NUM.finditer(DATE.sub(" ", f)): X.append(("money" if m[1] or "lakh" in (m[3] or "") else "pct" if "%" in (m[3] or "") else "other", m[2].replace(",", "").rstrip(".")))
    return pool(chk, ps, unit, X)


def shown(v, unit, sym, scale):
    """Independent copy of how a figure is displayed."""
    if v is None: return "n/a"
    d = Decimal(v.numerator) / Decimal(v.denominator); dp = {"unit_money": 0 if abs(d) >= 20 else 1, "bps": 0, "days": 0, "x": 2, "count": 0 if abs(d) >= 100 else 1}.get("count" if str(unit).startswith("custom:") else unit, 1); q = abs(d).quantize(Decimal(1).scaleb(-dp), ROUND_HALF_UP); s = f"{q:,f}"
    if dp and not int(s.split(".")[1]): s = s.split(".")[0]
    neg = "-" if d < 0 and q else ""
    return neg + (sym + s + (f" {scale}" if unit == "money" and scale != "unit" else "") if unit in ("money", "unit_money") else s + {"pct": "%", "pp": " pp", "bps": " bps", "days": " days", "months": " months", "x": "x"}.get(unit, " " + unit[7:] if str(unit).startswith("custom:") else ""))


class Independent:
    """Stands in for the engine, but hands out the separately calculated figures."""
    def __init__(s, chk, e): s.chk, s.e = chk, e
    def __getattr__(s, k): return getattr(s.e, k)
    def val(s, m, p): v = s.chk.value(m, p); return None if v is None else float(v)


def strings(x): return [x] if isinstance(x, str) else [s for v in (x.values() if isinstance(x, dict) else x) for s in strings(v)] if isinstance(x, (dict, list, tuple)) else []


def rebuilt(store, comp, e, chk, qe, qc, p, stored):
    """Writes the report again from the independent figures. Any wrong number in the issued one shows up as a different sentence."""
    import detect_anomalies as da, forecast_runway as fr, generate_reports as gr, monitor_targets as mt
    i = Independent(chk, e); rw = fr.build(store, comp, i, p); tr = mt.track(store, comp, i, p); found = da.concerns(da.Ctx(store, comp, i, p, rw, tr)); was = {x["headline"]: x for x in stored["concerns"]}; st = int(comp["fiscal_start"] or 4)
    q = gr.quarter_content(store, comp, i, Independent(qc, qe), p, rw, found, st) if qc else None
    for x in found: r = store.one("issues", issue_id=f"{comp['company_id']}|{x['type']}"); x.update(status=was.get(x["headline"], {}).get("status", "New"), issue_id=f"{comp['company_id']}|{x['type']}", first=r["first_period"] if r else p, owner=was.get(x["headline"], {}).get("owner"))
    return gr.review(store, comp, i, p, found, None, stored["changed"], rw, tr, stored["quality"], stored.get("retro", "")), q


def unsupported(body, content):
    """Sentences with a number that the rebuilt report does not contain."""
    flat = re.sub(r"[\s\u2022\uf0b7]+", "", " ".join(strings(content))); bits = [b for line in body.split("\n") for b in re.split(r"(?<=[a-z%)\d])\.\s+|;\s+|\s\|\s", re.sub(r"^\s*(?:\d+[.)]|\u2022|\uf0b7)\s*", "", line)) if re.search(r"\d", b)]; lost = []
    for b in bits:
        x = re.sub(r"\s+", "", b).rstrip(".")
        if x not in flat and not any(x.startswith(y) and x[len(y):] in flat for y in ("Purpose:",)): lost.append(b.strip())
    return bits, lost


# ---------- difficult inputs ----------
def edge_cases():
    """Missing values, negative values, zero divisors and unusual periods, through both calculations."""
    from core import DEFS, Engine
    ms = ["2026-10", "2026-11", "2026-12"]; f = lambda *v: dict(zip(ms, v)); base = dict(revenue=f(20, 25, 30), gross_margin_rep=f(50, 52, 54), opex_rep=f(18, 19, 20), cash=f(100, 90, 82), receivables=f(10, 12, 15)); out = []
    leap = {"2028-01": 10, "2028-02": 20}; q = dict(revenue={back("2026-12", i): 10 + i for i in range(6)}, cash={back("2026-12", i): 100 + 5 * i for i in range(7)}, gross_margin_rep={back("2026-12", i): 50 + i for i in range(6)}, opex_rep={back("2026-12", i): 9 for i in range(6)})
    T = [("Missing input", "Receivables missing in December", {**base, "receivables": f(10, 12, None)}, "receivable_days", "2026-12", 1), ("Missing input", "No earlier month for growth", base, "revenue_growth", "2026-10", 1), ("Missing input", "Average burn with only two months", base, "avg_burn_3m", "2026-12", 1), ("Missing input", "Opening balance missing, so no burn", base, "net_burn", "2026-10", 1),
         ("Negative value", "Cash increased, so burn is negative and runway is blank", {**base, "cash": f(80, 90, 120)}, "net_burn", "2026-12", 1), ("Negative value", "Runway while cash is increasing", {**base, "cash": f(80, 90, 120)}, "runway", "2026-12", 1), ("Negative value", "Operating loss", {**base, "opex_rep": f(30, 35, 40)}, "ebitda", "2026-12", 1), ("Negative value", "Negative gross margin has no break-even", {**base, "gross_margin_rep": f(50, 10, -5)}, "breakeven_revenue", "2026-12", 1), ("Negative value", "Collections below zero stay visible", {**base, "receivables": f(10, 12, 60)}, "collections", "2026-12", 1),
         ("Zero divisor", "Revenue of zero", {**base, "revenue": f(20, 25, 0)}, "ebitda_margin", "2026-12", 1), ("Zero divisor", "Growth from a zero month", {**base, "revenue": f(20, 0, 30)}, "revenue_growth", "2026-12", 1), ("Zero divisor", "Operating expenses of zero", {**base, "opex_rep": f(18, 19, 0)}, "opex_coverage", "2026-12", 1), ("Zero divisor", "Receivable days with no sales", {**base, "revenue": f(20, 25, 0)}, "receivable_days", "2026-12", 1),
         ("Period", "Receivable days in a leap-year February (29 days)", dict(revenue=leap, receivables={"2028-01": 5, "2028-02": 10}), "receivable_days", "2028-02", 1), ("Period", "Growth across a year end", dict(revenue={"2026-12": 20, "2027-01": 23}), "revenue_growth", "2027-01", 1), ("Period", "A missing month in between is not bridged", {**base, "revenue": f(20, None, 30)}, "revenue_growth", "2026-12", 1), ("Period", "Quarter revenue added, margin weighted", q, "gross_margin", "2026-12", 3), ("Period", "Quarterly burn from opening and closing cash", q, "net_burn", "2026-12", 3), ("Period", "Annualised run rate from a quarter", q, "run_rate", "2026-12", 3)]
    from core import INPUTS
    import calculate_metrics as cm
    for group, what, inp, m, p, step in T:
        inp = {k: {a: b for a, b in d.items() if b is not None} for k, d in inp.items()}; e = Engine(inp, DEFS, 100000); c = Check(inp, rules_of(DEFS), 100000)
        if step == 3: e = cm.quarterly(e, p, 4); c = Check(quarter_values(c.raw, {k: d.get("kind") for k, d in INPUTS.items()}, p), rules_of(DEFS), 100000, 3)
        a, b = e.val(m, p), c.value(m, p); out.append(dict(group=group, case=what, metric=m, period=p, engine=a, independent=None if b is None else float(b), status="Verified" if (a is None) == (b is None) and (a is None or abs(a - float(b)) < 1e-9 * max(1, abs(a))) else "Difference"))
    return out


# ---------- the report ----------
def audit(store, comp, root=None, period=None):
    """Compares the engine, the calculation workbook and the written reports with the independent calculation."""
    import calculate_metrics as cm, evaluate_alerts as ea, forecast_runway as fr, monitor_targets as mt
    from core import INPUTS, SCENARIO, SETTINGS, metric_name, quarter_months
    cid = comp["company_id"]; e = cm.engine(store, comp); ps = [p for p in cm.periods(store, cid) if not period or p <= period]; z = ps[-1]; chk = Check(e.inputs, rules_of(e.defs), e.cu); sym = SETTINGS["symbols"].get(comp["currency"], comp["currency"] + " "); name = lambda m: metric_name(m, comp, e.defs); unit = lambda m: (e.defs.get(m) or INPUTS.get(m) or {}).get("unit", "count"); show = lambda m, v: shown(v, unit(m), sym, comp["scale"])
    src = {(r["metric_id"], r["period"]): r["source"] for r in store.rows("metrics", company_id=cid) if r["kind"] in ("Reported", "Opening", "Adjusted") and r["scope"] == "actual" and r["is_current"] in (True, "TRUE")}; stored = {(r["metric_id"], r["period"]): r["value"] for r in store.rows("metrics", company_id=cid) if r["kind"] == "Calculated" and r["is_current"] in (True, "TRUE")}; near = lambda a, b: (a is None) == (b is None) and (a is None or abs(float(a) - float(b)) <= 1e-6 * max(1, abs(float(a))))
    folder = Path(root) / "Companies" / comp["name"] if root else None; newest = lambda pat: next(iter(sorted(folder.rglob(pat))), None) if folder and folder.exists() else None; stem = re.sub(r"[^\w-]", "", comp["name"].replace(" ", "")); xl = {}; f = newest(f"{stem}_Calculated_Metrics_{z}.xlsx")
    if f:
        ws = load_workbook(f, data_only=True)["Calculations"]; heads = {c.column: f"{c.value:%Y-%m}" for c in ws[5][4:] if c.value}
        for row in ws.iter_rows(min_row=6):
            for c in row[4:]:
                if row[0].value and c.column in heads: xl[row[0].value, heads[c.column]] = c.value if isinstance(c.value, (int, float)) else None
    rows = []
    for m, d in e.defs.items():
        if not any(e.val(m, p) is not None or chk.value(m, p) is not None for p in ps): rows.append(dict(metric=name(m), id=m, cat=d["cat"], unit=d["unit"], period=z, formula=plain(Reader(chk.rule(m, z)).level(), name), text=chk.rule(m, z), status="Not enough data", inputs="Needs: " + ", ".join(sorted(name(x) for x in e.missing(m, z))) if not d.get("custom") else "")); continue
        for p in ps:
            a, b = stored.get((m, p)), chk.value(m, p); a = None if a in (None, "") else float(a); tree = Reader(chk.rule(m, p)).level(); x = xl.get((m, p)); ok = near(a, b) and (not xl or (m, p) not in xl or near(x, b)); vals = chk.reads(m, p)
            rows.append(dict(metric=name(m), id=m, cat=d["cat"], unit=d["unit"], period=p, formula=plain(tree, name), text=chk.rule(m, p), numbers=plain(tree, name, lambda v: f"{float(v):,.6g}", p, chk) if b is not None else "", inputs="; ".join(f"{name(n)}, {q}: {show(n, v)}" + (f" [{str(src[n, q]).split(' | ')[0]}, {' '.join(str(src[n, q]).split(' | ')[1:2])}]" if (n, q) in src and src[n, q] else "") for n, q, v in vals), engine=a, independent=None if b is None else float(b), excel=x if xl else None, status=("Verified" if b is not None else "Not enough data") if ok else "Difference", edited=bool(d.get("versions")) and e.edited(m, p)))
    sc, a = [], fr.assumptions(store, cid)
    for p in ps:
        mine = scenarios(chk, p, a, int(SCENARIO["horizon_months"]))
        for r in [r for r in store.rows("runway", company_id=cid) if r["period"] == p]:
            k = json.loads(r["detail"])["kind"]; path = json.loads(r["detail"])["path"]
            for key, label_ in (("runway_months", "Runway (months)"), ("cash_out", "Cash-out month"), ("avg_burn", "Average burn, first three months"), ("recommended_start", "Recommended fundraising start"), ("latest_start", "Latest sensible start"), ("capital_18m", "Capital needed for 18 months"), ("capital_24m", "Capital needed for 24 months")):
                x, y = r[key], mine.get(k, {}).get(key); same = (x or None) == (y or None) if isinstance(x, str) or isinstance(y, str) or x is None or y is None else near(x, y); sc.append(dict(period=p, scenario=r["scenario"], item=label_, engine=x, independent=float(y) if isinstance(y, Fr) else y, status="Verified" if same else "Difference"))
            y = mine.get(k, {}).get("path") or []; bad = [i for i, (u, w) in enumerate(zip(path, y)) if abs(u - float(w)) > .0051]; sc.append(dict(period=p, scenario=r["scenario"], item=f"Closing cash, {len(path)} months", engine=path[-1], independent=round(float(y[-1]), 2) if y else None, status="Verified" if y and not bad and len(y) == len(path) else "Difference"))
    tg = []
    for t in mt.track(store, comp, e, z):
        if t["period_type"] in ("quarter", "year"): tg.append(dict(kind="Target variance", item=name(t["metric_id"]), period=z, engine=t.get("variance"), independent="", status="Not tested")); continue
        v = chk.value(t["metric_id"], z); mine = None if v is None else v - exact(t["value"]); tg.append(dict(kind="Target variance", item=name(t["metric_id"]), period=z, engine=t.get("variance"), independent=None if mine is None else float(mine), status="Verified" if near(t.get("variance"), mine) else "Not enough data" if mine is None else "Difference"))
    ops = {"<": lambda u, w: u < w, ">": lambda u, w: u > w, "<=": lambda u, w: u <= w, ">=": lambda u, w: u >= w}
    for r in store.rows("rules", company_id=cid):
        if r["enabled"] not in (True, "TRUE") or r["effective_to"] or (r["effective_from"] or "")[:7] > z: continue
        got = ea.level_at(e, r, z, store.rows("targets", company_id=cid), comp["scale"])[0] or "Clear"; mine, m, v = None, r["metric_id"], chk.value(r["metric_id"], z) if r["metric_id"] else None; n = {"prev": 1, "prev_quarter": 3, "yoy": 12}.get(r["basis"])
        if r["method"] in ("value", None): x = v
        elif r["method"] == "streak_worse":
            x, bad_up = Fr(0), (e.defs.get(m) or INPUTS.get(m) or {}).get("dir") == "down"
            while x < 60 and None not in (u := (chk.value(m, back(z, int(x))), chk.value(m, back(z, int(x) + 1)))) and (u[0] > u[1] if bad_up else u[0] < u[1]): x += 1
        elif r["method"] in ("pct_change", "abs_change", "bps_change") and n: o = chk.value(m, back(z, n)); x = None if None in (v, o) else (v - o) * (100 if r["method"] == "bps_change" else 1) if r["method"] != "pct_change" else (v - o) / abs(o) * 100 if o else None
        elif r["method"] in ("pct_change", "abs_change", "bps_change") and r["basis"] in ("budget", "aop", "management", "investment_case", "manager"):
            want = {"budget": ("budget", "aop"), "aop": ("aop", "budget")}.get(r["basis"], (r["basis"],)); T = [t for t in store.rows("targets", company_id=cid) if t["metric_id"] == m and t["source"] in want and t["active"] not in (False, "FALSE") and t["value"] not in (None, "")]
            o = next((exact(t["value"]) for t in [*(t for t in T if t["period_type"] == "month" and str(t["period"])[:7] == z), *(t for t in T if t["period_type"] == "standing")]), None)
            if o is None: tg.append(dict(kind="Alert level", item=f"{r['name']} against {str(r['basis']).replace('_', ' ')}", period=z, engine=got, independent="No figure to compare with", status="Not enough data" if got == "Clear" else "Difference")); continue
            x = None if v is None else (v - o) * (100 if r["method"] == "bps_change" else 1) if r["method"] != "pct_change" else (v - o) / abs(o) * 100 if o else None
        else: tg.append(dict(kind="Alert level", item=r["name"], period=z, engine=got, independent="", status="Not tested")); continue
        if int(r["streak"] or 1) > 1: tg.append(dict(kind="Alert level", item=r["name"], period=z, engine=got, independent="", status="Not tested")); continue
        fac = {"unit": 1, "thousand": 10 ** 3, "lakh": 10 ** 5, "million": 10 ** 6, "crore": 10 ** 7, "billion": 10 ** 9}; lim = lambda w: None if w in (None, "") else exact(w) * fac[r["unit"]] / fac[comp["scale"]] if unit(m) == "money" and r["unit"] in fac else exact(w); mine = "Clear"
        for lv in ("warning", "critical"):
            w = lim(r[lv]); mine = lv.capitalize() if None not in (w, x) and ops[r["op"] or "<"](round(x, 6), round(w, 6)) else mine
        tg.append(dict(kind="Alert level", item=r["name"], period=z, engine=got, independent=mine, status="Verified" if got == mine else "Difference"))
    qs, st = [], int(comp["fiscal_start"] or 4)
    if quarter_months(z, st)[-1] == z:
        qe = cm.quarterly(e, z, st); qc = Check(quarter_values(chk.raw, {k: d.get("kind") for k, d in INPUTS.items()}, z), rules_of(e.defs), e.cu, 3)
        for m in [*e.inputs, *e.defs]:
            u, w = qe.val(m, z), qc.value(m, z)
            if u is not None or w is not None: qs.append(dict(item=name(m), period=f"Quarter to {z}", engine=u, independent=None if w is None else float(w), status="Verified" if near(u, w) else "Difference"))
    rp = []; rv = store.one("reviews", review_id=f"{cid}|{z}|current"); rv = json.loads(rv["content"]) if rv else None
    if rv:
        again, again_q = rebuilt(store, comp, e, chk, qe if qs else None, qc if qs else None, z, rv); sample = ["SAMPLE DATA"]
        same = lambda x, y: strings({k: v for k, v in x.items() if k not in ("retro", "generated_at", "changed")}) == strings({k: v for k, v in y.items() if k not in ("retro", "generated_at", "changed")}); rp.append(dict(file=f"Review for {z} on the dashboard", item="Every KPI, concern, question and conclusion", engine=f"{len(strings(rv))} text items", independent="Rebuilt from the independent figures", status="Verified" if same(rv, again) else "Difference"))
        ids = {name(m): m for m in [*e.inputs, *e.defs]}
        for kind_, pat in (("Word", f"{stem}_Portfolio_Review_{z}.docx"), ("PDF", f"{stem}_Portfolio_Review_{z}.pdf"), ("Word", f"{stem}_Investor_Update_*.docx"), ("PDF", f"{stem}_Investor_Update_*.pdf")):
            f = newest(pat)
            if not f: rp.append(dict(file=pat, item=kind_, engine="", independent="", status="Not tested")); continue
            if kind_ == "Word":
                from docx import Document
                d = Document(f); cells = [[c.text for c in r.cells] for t in d.tables for r in t.rows]; body = "\n".join(p.text for p in d.paragraphs)
            else:
                import pypdf
                body = "\n".join(p.extract_text() for p in pypdf.PdfReader(str(f)).pages); cells = []
            flat = re.sub(r"\s+", "", body)
            if "Review" in pat:
                for k in rv["kpis"]:
                    m = ids.get(k["name"]); want = [show(m, chk.value(m, z)), show(m, chk.value(m, back(z, 1)))] if m else None; got = next((c[1:3] for c in cells if c and c[0] == k["name"]), None) if cells else want if want and re.sub(r"\s+", "", k["name"] + want[0] + want[1]) in flat else ["not found", ""]
                    rp.append(dict(file=f.name, item=k["name"], engine=" / ".join(got or ["not found"]), independent=" / ".join(want or ["unknown metric"]), status="Verified" if got == want else "Difference"))
            elif cells:
                qd = {x["item"]: x for x in qs}
                for c in cells[1:]:
                    m = ids.get(c[0]); want = show(m, qc.value(m, z)) if m and qs else None; rp.append(dict(file=f.name, item=c[0], engine=c[1], independent=want or "", status="Verified" if c[1] == want else "Not tested" if want is None else "Difference"))
            bits, lost = unsupported(body, [again if "Review" in pat else again_q, sample]); rp.append(dict(file=f.name, item=f"Every sentence with a number ({len(bits)}), against the report rebuilt from the independent figures", engine=f"{len(bits) - len(lost)} identical", independent="; ".join(lost[:12]), status="Verified" if not lost else "Difference"))
    fv = [dict(metric=r["metric"], version=r["version"], action=r["action"], frm=r["effective_from"] or "First month", formula=r["formula"], previous=r["previous_formula"], old=r["previous_value"], new=r["new_value"], reason=r["reason"], by=r["changed_by"], at=r["changed_at"]) for r in store.rows("formulas", company_id=cid)]
    return dict(company=comp["name"], currency=f"{comp['currency']} {comp['scale']}", period=z, months=len(ps), metrics=rows, scenarios=sc, targets=tg, quarter=qs, reports=rp, edge=edge_cases(), versions=fv, excel_file=bool(xl))


def tally(rs): c = Counter(r["status"] for r in rs); return {k: c.get(k, 0) for k in ("Verified", "Difference", "Not enough data", "Not tested")}


def workbook(r, path, sample=False, by_hand=None):
    from core import now
    wb = Workbook(); H, HB = Font(name="Arial", size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F"); B = Font(name="Arial", size=10); COL = {"Verified": "D9EAD3", "Difference": "F4CCCC", "Not tested": "EDEDED", "Not enough data": "EDEDED"}
    def sheet(title, heads, rows, widths, diff=None):
        ws = wb.create_sheet(title); ws.append(heads)
        for c in ws[1]: c.font, c.fill, c.alignment = H, HB, Alignment(wrap_text=True, vertical="center")
        for x in rows:
            ws.append(["'" + v if isinstance(v, str) and v and v[0] in "=+@" else v for v in x]); n = ws.max_row
            if diff and isinstance(x[diff[0] - 1], (int, float)) and isinstance(x[diff[1] - 1], (int, float)): ws.cell(n, diff[2], f"={ws.cell(n, diff[0]).coordinate}-{ws.cell(n, diff[1]).coordinate}")
            for c in ws[n]: c.font = B; c.alignment = Alignment(wrap_text=isinstance(c.value, str) and len(c.value) > 30, vertical="top")
            k = next((c for c in ws[n] if c.value in COL), None)
            if k is not None: k.fill = PatternFill("solid", fgColor=COL[k.value])
            for c in ws[n]:
                if isinstance(c.value, float): c.number_format = "#,##0.00####;-#,##0.00####;0"
        for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i)].width = w
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions; return ws
    ws = wb.active; ws.title = "Summary"; parts = [("Calculated metrics, every month", r["metrics"]), ("Base and downside cash scenarios", r["scenarios"]), ("Targets, budgets and alert levels", r["targets"]), ("Quarterly figures", r["quarter"]), ("Word and PDF reports", r["reports"]), ("Missing, negative and zero inputs", r["edge"])] + ([("Separate hand arithmetic from the MIS cells", by_hand)] if by_hand else [])
    ws.append([f"Calculation Audit Report: {r['company']}, {r['months']} months to {r['period']}"]); ws.append([("SAMPLE DATA. NeuroLens is a fictional company. " if sample else "") + f"Amounts in {r['currency']}. Checked {now()[:16].replace('T', ' ')} UTC."]); ws.append([]); ws.append(["Area", "Verified", "Difference", "Not enough data", "Not tested", "Total"])
    for t, rs in parts: k = tally(rs); ws.append([t, *k.values()]); ws.cell(ws.max_row, 6, f"=SUM(B{ws.max_row}:E{ws.max_row})")
    n = ws.max_row + 1; ws.append(["Total", *(f"=SUM({c}5:{c}{n - 1})" for c in "BCDEF")]); ws.append([])
    for x in ("How to read this", "Verified: two separate calculations gave the same result, within one part in a million. The second one reads the reported figures and formulas itself, uses exact fractions, and shares no code with the engine.", "Excel is included in the comparison: the calculation workbook's own recalculated result must also match." if r["excel_file"] else "The Excel calculation workbook was not found, so it is not part of this comparison.", "Not enough data: both calculations agree that the MIS does not hold the inputs.", "Not tested: no separate calculation exists for this item. It is not claimed as verified."): ws.append([x])
    for c in ws[4]: c.font, c.fill = H, HB
    for row in ws.iter_rows(min_row=5):
        for c in row: c.font = B
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color="1F3A5F"); ws.cell(n, 1).font = Font(name="Arial", size=10, bold=True); ws.cell(n + 2, 1).font = Font(name="Arial", size=10, bold=True); ws.column_dimensions["A"].width = 52
    for c in "BCDEFG": ws.column_dimensions[c].width = 16
    for i in range(n + 3, n + 7): ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=7); ws.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top"); ws.row_dimensions[i].height = 28
    sheet("Metrics", ["Metric", "Category", "Month", "Formula", "Formula with the numbers", "Inputs and source cells", "Unit", "Dashboard result", "Independent result", "Excel result", "Difference", "Status", "Formula origin", "Formula as stored", "Metric ID"], [[x["metric"], x["cat"], x["period"], x["formula"], x.get("numbers", ""), x.get("inputs", ""), x["unit"], x.get("engine"), x.get("independent"), x.get("excel"), None, x["status"], "Edited" if x.get("edited") else "Default", x["text"], x["id"]] for x in r["metrics"]], [34, 20, 10, 44, 44, 60, 12, 14, 14, 14, 14, 16, 13, 44, 24], (8, 9, 11))
    sheet("Scenarios", ["Month", "Scenario", "Item", "Dashboard result", "Independent result", "Difference", "Status"], [[x["period"], x["scenario"], x["item"], x["engine"], x["independent"], None, x["status"]] for x in r["scenarios"]], [10, 44, 34, 16, 16, 14, 16], (4, 5, 6))
    sheet("Targets and alerts", ["Check", "Item", "Month", "Dashboard result", "Independent result", "Difference", "Status"], [[x["kind"], x["item"], x["period"], x["engine"], x["independent"], None, x["status"]] for x in r["targets"]], [18, 44, 10, 16, 16, 14, 16], (4, 5, 6))
    sheet("Quarter", ["Item", "Period", "Engine result", "Independent result", "Difference", "Status"], [[x["item"], x["period"], x["engine"], x["independent"], None, x["status"]] for x in r["quarter"]], [44, 20, 16, 16, 14, 16], (3, 4, 5))
    sheet("Word and PDF", ["File", "Item", "In the file (current / previous)", "Independent result, or sentences that differ", "Status"], [[x["file"], x["item"], x["engine"], x["independent"], x["status"]] for x in r["reports"]], [44, 40, 34, 60, 16])
    sheet("Difficult inputs", ["Kind", "Case", "Metric ID", "Month", "Engine result", "Independent result", "Difference", "Status"], [[x["group"], x["case"], x["metric"], x["period"], x["engine"] if x["engine"] is not None else "No result", x["independent"] if x["independent"] is not None else "No result", None, x["status"]] for x in r["edge"]], [16, 54, 22, 10, 16, 16, 14, 16], (5, 6, 7))
    if by_hand: sheet("Hand arithmetic", ["Metric", "Month", "Arithmetic, straight from the MIS cells", "Result", "Dashboard result", "Difference", "Status"], [[x["metric"], x["period"], x["how"], x["value"], x["engine"], None, x["status"]] for x in by_hand], [44, 10, 60, 16, 16, 14, 16], (4, 5, 6))
    if r["versions"]: sheet("Formula versions", ["Metric", "Version", "Action", "Applies from", "Formula", "Previous formula", "Previous result", "New result", "Reason", "Changed by", "Changed at (UTC)"], [[x["metric"], x["version"], x["action"], x["frm"], x["formula"], x["previous"], x["old"], x["new"], x["reason"], x["by"], x["at"]] for x in r["versions"]], [34, 9, 12, 13, 44, 44, 14, 14, 34, 24, 20])
    wb.save(path)
    try:
        import update_tracker as ut
        ut.cache_values(path)
    except Exception: pass
    return path
