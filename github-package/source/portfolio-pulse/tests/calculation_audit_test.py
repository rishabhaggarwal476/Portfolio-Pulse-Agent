#!/usr/bin/env python3
"""Independent audit of the NeuroLens demonstration. Three separate routes: the engine, verify_calculations.py, and the arithmetic written out below from the MIS cells.
Usage: python calculation_audit_test.py DEMO_FOLDER [report.json] [Calculation_Audit_Report.xlsx]"""
import copy, json, random, re, subprocess, sys
from pathlib import Path
import openpyxl
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "scripts")]
import update_tracker as ut, calculate_metrics as cm, verify_calculations as vc
demo = Path(sys.argv[1]).resolve() / "Portfolio Intelligence"; RES = []


def t(name, f):
    try: d = f(); RES.append(dict(group="Calculation audit", test=name, result="Passed", detail=str(d or "")))
    except Exception as e: RES.append(dict(group="Calculation audit", test=name, result="Failed", detail=f"{type(e).__name__}: {str(e)[:900]}"))
    print(RES[-1]["result"], "|", name, "|", RES[-1]["detail"][:900])


def by_hand():
    """Every NeuroLens metric with its arithmetic written out. Reads only the original workbook."""
    ws = openpyxl.load_workbook(ROOT / "tests/sample_inputs/NeuroLens_MIS.xlsx", data_only=True).active; C = lambda r, i: ws.cell(r, i + 2).value; P = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]; DAYS = [31, 31, 30, 31, 30, 31]; out = []
    lab = {str(ws.cell(r, 1).value or "").lower(): r for r in range(1, ws.max_row + 1)}; row = lambda s: next(r for k, r in lab.items() if k.startswith(s)); rows = {k: row(v) for k, v in dict(rev="revenue", gm="gross margin", ox="operating expenses", rec="receivables", cash="cash balance", sites="paying", scr="screenings", top="largest").items()}
    text = " ".join(str(c.value) for r in ws.iter_rows(min_row=max(rows.values()) + 1) for c in r if c.value is not None); g0 = lambda w: next((float(x) for x in re.findall(w + r"\D{0,60}?(\d+(?:\.\d+)?)", text, re.I)), None); c0, r0 = g0("cash"), g0("receivables")
    for i, p in enumerate(P):
        R, G, O, D, K, S, N, T = (C(rows[k], i) for k in ("rev", "gm", "ox", "rec", "cash", "sites", "scr", "top")); N *= 1000; q = lambda k, n=1: C(rows[k], i - n) if i >= n else None; k0 = q("cash") if i else c0; d0 = q("rec") if i else r0; gp = lambda j: C(rows["rev"], j) * C(rows["gm"], j) / 100; op = lambda j: C(rows["ox"], j); X = {}
        X["gross_profit"] = (f"{R} × {G} ÷ 100", R * G / 100); X["gross_margin"] = (f"{gp(i):g} ÷ {R} × 100", gp(i) / R * 100); X["cogs_calc"] = (f"{R} − {gp(i):g}", R - gp(i)); X["ebitda"] = (f"{gp(i):g} − {O}", gp(i) - O); X["ebitda_margin"] = (f"({gp(i):g} − {O}) ÷ {R} × 100", (gp(i) - O) / R * 100); X["breakeven_revenue"] = (f"{O} ÷ {G} × 100", O / G * 100); X["opex_coverage"] = (f"{gp(i):g} ÷ {O} × 100", gp(i) / O * 100); X["opex_to_revenue"] = (f"{O} ÷ {R} × 100", O / R * 100); X["run_rate"] = (f"{R} × 12", R * 12)
        X["receivable_days"] = (f"{D} ÷ {R} × {DAYS[i]}", D / R * DAYS[i]); X["top_customer_revenue"] = (f"{R} × {T} ÷ 100", R * T / 100); X["revenue_ex_top"] = (f"{R} − {R * T / 100:g}", R * (100 - T) / 100); X["volume_per_site"] = (f"{N:g} ÷ {S}", N / S); X["revenue_per_site"] = (f"{R} ÷ {S}", R / S); X["gp_per_site"] = (f"{gp(i):g} ÷ {S}", gp(i) / S); X["revenue_per_volume"] = (f"{R} × 100,000 ÷ {N:g}", R * 1e5 / N); X["cogs_per_volume"] = (f"{R - gp(i):g} × 100,000 ÷ {N:g}", (R - gp(i)) * 1e5 / N); X["gp_per_volume"] = (f"{gp(i):g} × 100,000 ÷ {N:g}", gp(i) * 1e5 / N); X["opex_per_volume"] = (f"{O} × 100,000 ÷ {N:g}", O * 1e5 / N); X["ebitda_per_volume"] = (f"({gp(i):g} − {O}) × 100,000 ÷ {N:g}", (gp(i) - O) * 1e5 / N); X["available_cash"] = (f"{K} less no restricted cash", K)
        if k0 is not None:
            b = [(C(rows["cash"], j - 1) if j else c0) - C(rows["cash"], j) for j in range(i + 1)]; m = b[-3:]; X["net_burn"] = X["burn_ex_financing"] = X["operating_burn"] = (f"{k0:g} − {K}", k0 - K); X["avg_burn_3m"] = (f"({' + '.join(f'{x:g}' for x in m)}) ÷ {len(m)}", sum(m) / len(m)); X["runway"] = (f"{K} ÷ ({sum(m):g} ÷ {len(m)})", K / (sum(m) / len(m))); X["runway_latest"] = (f"{K} ÷ {k0 - K:g}", K / (k0 - K)); X["burn_to_revenue"] = (f"{k0 - K:g} ÷ {R}", (k0 - K) / R); X["burn_to_gp"] = (f"{k0 - K:g} ÷ {gp(i):g}", (k0 - K) / gp(i)); X["burn_per_volume"] = (f"{k0 - K:g} × 100,000 ÷ {N:g}", (k0 - K) * 1e5 / N)
            if i >= 3: w = sum(b[-4:-1]) / 3; X["burn_vs_avg"] = (f"({b[-1]:g} ÷ {w:.6g} − 1) × 100", (b[-1] / w - 1) * 100); X["burn_multiple"] = (f"{sum(m):g} ÷ (({R} − {q('rev', 3)}) × 12)", sum(m) / ((R - q("rev", 3)) * 12)) if R > q("rev", 3) else None
        if d0 is not None:
            col = d0 + R - D; X["collections"] = (f"{d0:g} + {R} − {D}", col); X["collection_rate"] = (f"{col:g} ÷ {R} × 100", col / R * 100); X["collection_efficiency"] = (f"{col:g} ÷ ({d0:g} + {R}) × 100", col / (d0 + R) * 100); X["ocf_est"] = X["fcf"] = (f"{gp(i) - O:g} − ({D} − {d0:g})", gp(i) - O - (D - d0))
            if k0 is not None: X["cash_bridge_gap"] = (f"−{k0 - K:g} − ({gp(i) - O - (D - d0):g})", -(k0 - K) - (gp(i) - O - (D - d0))); X["gross_burn"] = (f"{col:g} + {k0 - K:g}", col + k0 - K)
        if i:
            r1, o1, t1 = q("rev"), q("ox"), q("top"); X["revenue_growth"] = (f"({R} − {r1}) ÷ {r1} × 100", (R - r1) / r1 * 100); X["incremental_revenue"] = (f"{R} − {r1}", R - r1); X["opex_growth"] = (f"({O} − {o1}) ÷ {o1} × 100", (O - o1) / o1 * 100); X["incremental_opex"] = (f"{O} − {o1}", O - o1); X["incremental_gp"] = (f"{gp(i):g} − {gp(i - 1):g}", gp(i) - gp(i - 1)); X["gross_margin_change_bps"] = (f"({G} − {q('gm')}) × 100", (G - q("gm")) * 100); x1 = r1 * (100 - t1) / 100; X["revenue_ex_top_growth"] = (f"({R * (100 - T) / 100:g} ÷ {x1:g} − 1) × 100", (R * (100 - T) / 100 / x1 - 1) * 100); X["receivables_to_revenue_growth"] = (f"({D} ÷ {q('rec')} − {R} ÷ {r1}) × 100", (D / q("rec") - R / r1) * 100)
            if R > r1: X["top_share_of_growth"] = (f"({R * T / 100:g} − {r1 * t1 / 100:g}) ÷ {R - r1} × 100", (R * T - r1 * t1) / (R - r1)); X["incr_ebitda_margin"] = (f"({gp(i) - O:g} − ({gp(i - 1) - o1:g})) ÷ {R - r1} × 100", (gp(i) - O - gp(i - 1) + o1) / (R - r1) * 100); X["expense_elasticity"] = (f"{(O / o1 - 1) * 100:.6g} ÷ {(R / r1 - 1) * 100:.6g}", (O / o1 - 1) / (R / r1 - 1))
            if O > o1: X["incr_gp_per_opex"] = (f"{gp(i) - gp(i - 1):g} ÷ {O - o1}", (gp(i) - gp(i - 1)) / (O - o1))
            if S > q("sites"): X["incr_revenue_per_site"] = (f"{R - r1} ÷ {S - q('sites')}", (R - r1) / (S - q("sites")))
        if i >= 2: X["receivable_days_3m"] = (f"{D} ÷ ({R} + {q('rev')} + {q('rev', 2)}) × {sum(DAYS[i - 2:i + 1])}", D / (R + q("rev") + q("rev", 2)) * sum(DAYS[i - 2:i + 1]))
        if i >= 3: r3 = q("rev", 3); X["revenue_cmgr3"] = (f"(({R} ÷ {r3}) ^ (1/3) − 1) × 100", ((R / r3) ** (1 / 3) - 1) * 100); X["gross_margin_3m_bps"] = (f"({G} − {q('gm', 3)}) × 100", (G - q("gm", 3)) * 100); X["incr_gp_per_opex_3m"] = (f"({gp(i):g} − {gp(i - 3):g}) ÷ ({O} − {q('ox', 3)})", (gp(i) - gp(i - 3)) / (O - q("ox", 3)))
        out += [dict(id=m, period=p, how=v[0], value=v[1]) for m, v in X.items() if v]
    return out


s = ut.Store.load(demo / "Portfolio Tracker/Portfolio_Tracker.xlsx"); c = s.t["companies"][0]; R = {}; H = []
def hand():
    from core import metric_name
    e = cm.engine(s, c); got = {(r["metric_id"], r["period"]): r["value"] for r in s.t["metrics"] if r["kind"] == "Calculated" and r["is_current"] in (True, "TRUE")}; hs = by_hand(); seen = {(h["id"], h["period"]) for h in hs}
    for h in hs: v = got.get((h["id"], h["period"])); h.update(metric=metric_name(h["id"], c, e.defs), engine=v, status="Verified" if v is not None and abs(v - h["value"]) <= 1e-6 * max(1, abs(v)) else "Difference")
    H.extend(hs); bad = [h for h in hs if h["status"] != "Verified"]; assert not bad, bad[:4]; left = sorted({m for m, p in got if (m, p) not in seen}); return f"{len(hs)} results for {len({h['id'] for h in hs})} metrics match. Not written out by hand: {', '.join(left) or 'none'}" + (f" ({sum((m, p) not in seen for m, p in got)} results)" if left else "")
t("Arithmetic written out from the MIS cells matches the engine", hand)
def second():
    R.update(vc.audit(s, c, demo)); k = {a: vc.tally(R[a]) for a in ("metrics", "scenarios", "targets", "quarter", "reports", "edge")}; bad = [x for a in k for x in R[a] if x["status"] == "Difference"]; assert not bad, bad[:3]; assert R["excel_file"]; return "; ".join(f"{a}: {v['Verified']} verified" + (f", {v['Not tested']} not tested" if v["Not tested"] else "") for a, v in k.items())
t("Second calculation matches dashboard, scenarios, alerts, quarter, Excel, Word and PDF", second)
def page():
    r = json.loads(subprocess.run(["node", "-e", "const C=require(process.argv[1]),s=JSON.parse(require('fs').readFileSync(process.argv[2])),o={};for(const c of s.companies){const k=C.check(Object.fromEntries(c.inputs.map(i=>[i,c.values[i]])),c.defs,s.config.scales[c.company.scale]);for(const m in c.defs)if(c.defs[m].formula)for(const p of c.periods)o[m+'|'+p]=[c.values[m]?.[p]??null,k.value(m,p),k.status(m,p,c.values[m]?.[p]??null)]}console.log(JSON.stringify(o))", str(ROOT / "assets/verify.js"), str(demo / "Portfolio Dashboard/dashboard_snapshot.json")], capture_output=True, text=True, check=True).stdout); py = {(x["id"] + "|" + x["period"]): x.get("independent") for x in R["metrics"]}; assert not [k for k, v in r.items() if v[2] == "Difference"]; n = 0
    for k, (a, b, _) in r.items(): assert (b is None) == (py.get(k) is None) and (b is None or abs(b - py[k]) < 1e-9 * max(1, abs(b))), (k, b, py.get(k)); n += b is not None
    return f"The page's own check and the Python check agree on {n} results"
t("The check built into the page agrees with the Python check", page)
def printed():
    e = cm.engine(s, c); chk = vc.Check(e.inputs, vc.rules_of(e.defs), e.cu); n = 0
    for m in e.defs:
        for p in cm.periods(s, c["company_id"]):
            r = e.val(m, p)
            if r is None: continue
            x = vc.plain(vc.Reader(chk.rule(m, p)).level(), str, lambda v: repr(float(v)), p, chk).replace("−", "-").replace("×", "*").replace("÷", "/").replace("^", "**"); x = re.sub(r"(average|sum) of \(", lambda k: "AVG(" if k[1] == "average" else "SUM(", x); v = eval(x, {"AVG": lambda *a: sum(a) / len(a), "SUM": lambda *a: sum(a)}); assert abs(v - r) <= 1e-9 * max(1, abs(r)), (m, p, x, v, r); n += 1
    return f"{n} calculations, evaluated exactly as they are shown to the reader, give the displayed result"
t("The arithmetic shown in the calculation panel is itself correct", printed)
def planted():
    rnd = random.Random(7); ms = [r for r in s.t["metrics"] if r["kind"] == "Calculated" and r["is_current"] in (True, "TRUE")]; hit = 0
    for r in rnd.sample(ms, 25): v = r["value"]; r["value"] = v * 1.0001 + 1e-4; hit += vc.tally(vc.audit(s, c)["metrics"])["Difference"] == 1; r["value"] = v
    rv = s.one("reviews", review_id=f"{c['company_id']}|2026-12|current"); keep = rv["content"]; base = json.loads(keep)
    def leaves(o, path=()):
        for k, v in (o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else []):
            if k in ("changed", "retro", "generated_at"): continue
            if isinstance(v, str): yield path + (k,), v
            else: yield from leaves(v, path + (k,))
    L = [(p, o, m) for p, o in leaves(base) for m in vc.NUM.finditer(o)]; th = 0; pick = rnd.sample(L, 25)
    for p, o, m in pick:
        d = copy.deepcopy(base); q = d
        for k in p[:-1]: q = q[k]
        a, b = m.span(2); q[p[-1]] = o[:a] + str(int(float(m[2].replace(",", ""))) + 1) + o[b:]; rv["content"] = json.dumps(d, ensure_ascii=False); th += vc.audit(s, c)["reports"][0]["status"] == "Difference"
    rv["content"] = keep; assert (hit, th) == (25, 25), (hit, th); return "25 of 25 altered results (by one part in ten thousand) and 25 of 25 altered numbers in the report text were caught"
t("The audit catches planted errors", planted)
if len(sys.argv) > 3: t("Calculation Audit Report written", lambda: (vc.workbook(R, sys.argv[3], True, H), f"{len(openpyxl.load_workbook(sys.argv[3]).sheetnames)} sheets")[1])
if len(sys.argv) > 2: Path(sys.argv[2]).write_text(json.dumps(RES, ensure_ascii=False, indent=1))
print(sum(r["result"] == "Passed" for r in RES), "of", len(RES), "passed"); sys.exit(any(r["result"] != "Passed" for r in RES))
