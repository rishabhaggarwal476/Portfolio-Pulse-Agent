#!/usr/bin/env python3
"""New formulas: creation by menus and in words, duplicate and similar checks, validation, past months, later uploads, companies, priority, alerts, audit, and Claude's own route.
The page database is a stand-in. Needs Playwright. Usage: python new_formula_test.py [report.json]"""
import ast, base64, contextlib, functools, http.server, io, json, re, subprocess, sys, tempfile, threading
from pathlib import Path
import openpyxl
from docx import Document
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import run, build_snapshot as bs, update_tracker as ut, verify_calculations as vc, calculate_metrics as cm, custom_metrics as xm
T = Path(tempfile.mkdtemp()); IN = ROOT / "tests/sample_inputs"; RES, ERR = [], []; web = T / "web"; quiet = lambda *a: contextlib.redirect_stdout(io.StringIO())
with quiet(): run.main(["dashboard", "--out", str(web)])
MOCK = ast.literal_eval(re.search(r'MOCK = (""".*?""")', (ROOT / "tests/page_workflow_test.py").read_text(encoding="utf-8"), re.S).group(1))


def t(group, name, f):
    try: d = f(); RES.append(dict(group=group, test=name, result="Passed", detail=str(d or "")))
    except Exception as e:
        RES.append(dict(group=group, test=name, result="Failed", detail=f"{type(e).__name__}: {str(e)[:600]}")); "--trace" in sys.argv and __import__("traceback").print_exc()
        if g: g.screenshot(path=f"/tmp/nf{len(RES)}.png"); g.evaluate("document.querySelector('#dlg').open && document.querySelector('#dlg').close()")
        if "--stop" in sys.argv: print(RES[-1]); sys.exit(1)
    print(RES[-1]["result"], "|", name, "|", RES[-1]["detail"][:500])


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(web))); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{srv.server_port}/index.html"
N_ = "New formulas"; g = None
with sync_playwright() as pw:
    b = pw.chromium.launch(); cx = b.new_context(viewport=dict(width=1440, height=900), reduced_motion="reduce"); cx.add_init_script(MOCK); g = cx.new_page(); g.set_default_timeout(8000); g.on("pageerror", lambda e: ERR.append(str(e))); g.goto(URL); g.wait_for_selector("text=Explore Demo"); g.wait_for_timeout(500)
    txt = lambda s="main": g.inner_text(s); click = g.click; ev = g.evaluate; idle = lambda: g.wait_for_function("document.querySelector('footer').innerText.includes('All changes saved')"); nav = lambda v: click(f"nav [data-go={v}]"); shut = lambda: ev("document.querySelector('#dlg').open && document.querySelector('#dlg').close()"); demo = lambda: (shut(), click("#sw [data-a=demo]"), g.wait_for_selector("#ctx .mode"), g.wait_for_timeout(400)); live = lambda: (shut(), click("#sw [data-a=leaveDemo]"), g.wait_for_selector("#ctx .livet"), g.wait_for_timeout(400)); pan = lambda: txt("#din")
    def co(): nav("companies"); click("main tr.k [data-co] >> nth=0"); g.wait_for_selector(".kp")
    def calc(m, p="2026-12"): shut(); nav("formulas"); click("[data-a=fxclear]") if g.locator("[data-a=fxclear]").count() else None; g.select_option("[data-fxf=per]", p); g.fill("#fxq", m); g.wait_for_timeout(150); click(f".lib tbody [data-pn*='|{m}|{p}'] .lk"); return pan()
    def dl(sel): n = ev("saved.length"); click(sel); g.wait_for_function(f"saved.length>{n}"); nm, z = ev("saved.at(-1)"); f = T / f"d{n}" / nm; f.parent.mkdir(exist_ok=True); f.write_bytes(base64.b64decode(z)); return f
    def save(why, who="PM-A"): g.fill("#fxw", why); g.select_option("#fxu", who) if g.locator("select#fxu").count() else g.fill("#fxu", "R. Analyst"); click("[data-a=fxsave]"); g.wait_for_selector("#dlg.side", timeout=15000); idle(); g.wait_for_timeout(200)

    CH = lambda: ev("[...document.querySelectorAll('#fxr tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    def new(name="", f=None, unit=None, custom=None):
        shut(); nav("formulas"); click("#main [data-a=newfx]"); g.fill("#nfn", name)
        if f is not None: ev("document.querySelector('#fxt').closest('details').open=true"); g.fill("#fxt", f)
        if unit: g.select_option("#nfu_", unit)
        if custom: g.fill("#nfcu", custom)
        g.wait_for_timeout(420)
    def keep(who="PM-A"): g.select_option("#fxu", who) if g.locator("select#fxu").count() else g.fill("#fxu", "R. Analyst"); click("[data-a=nfsave]"); g.wait_for_selector("#dlg.side", timeout=20000); idle(); g.wait_for_timeout(200)
    off = lambda: g.is_disabled("[data-a=nfsave]"); SAMEQ = lambda n: f"This formula already exists under {n}. Would you like to view or use the existing formula?"
    BURN, SITES, REV, CASH = [45, 46, 52, 58, 66, 73], [2, 3, 4, 5, 8, 10], [18, 21, 25, 24, 33, 41], [575, 529, 477, 419, 353, 280]; INP = {r[0].split(" (")[0].split(",")[0].lower(): r[1:7] for r in openpyxl.load_workbook(IN / "NeuroLens_MIS.xlsx").active.iter_rows(min_row=4, values_only=True) if r[0]}

    def builder():
        demo(); nav("formulas"); assert txt("#main [data-a=newfx]") == "+ Add New Formula" and "p" in g.get_attribute("#main [data-a=newfx]", "class").split(); new("Cash burn per site"); g.fill("#nfd_", "Monthly cash burn for each paying site"); assert off()
        g.select_option("#fxm", "burn_ex_financing"); click("[data-fxa=m]"); click("[data-fxa='/']"); g.select_option("#fxm", "sites"); click("[data-fxa=m]"); g.select_option("#nfu_", "money"); g.select_option("#nfdir", "down"); g.wait_for_timeout(420); s = txt("#fxr"); assert "Cash burn before financing ÷ " in s, s; sites = next(v for k, v in INP.items() if "site" in k); CS = [620] + CASH; burn = [CS[i] - CS[i + 1] for i in range(6)]; want = [None if b_ is None else b_ / n for b_, n in zip(burn, sites)]; got = [r[1] for r in CH()]; assert len(got) == 6 and all(("No result" in x or w is None) if w is None else f"{w + 1e-9:.1f}".rstrip("0").rstrip(".") in x for x, w in zip(got, want)), (got, want)
        keep(); s = pan(); assert "Cash burn per site" in s and "Version 1" in s and "created" in s.lower() and "Verified" in s and "Portfolio Manager A" in s, s[:1200]; nx = calc("c_cash_burn_per_site", "2026-09"); assert f"{52 / sites[2]:.1f}".rstrip("0").rstrip(".") in nx and "Verified" in nx, nx[:300]; return f"Built from menus; preview matched separate arithmetic for {sum(w is not None for w in want)} months ({got[-1]} in December); saved as version 1 with past months filled in and verified"
    t(N_, "Create a formula with the no-code builder", builder)

    SAY = {"EBITDA divided by operating sites": "ebitda/sites", "6-month average of cash burn": "avg(burn_ex_financing,6)", "gross profit as a percentage of revenue": "gross_profit/revenue*100", "receivables as a percentage of revenue": "receivables/revenue*100", "ratio of receivables to revenue": "receivables/revenue", "cash balance divided by 6-month average cash burn": "cash/avg(burn_ex_financing,6)", "sum of revenue, opex and receivables divided by employees": "(revenue+opex+receivables)/employees", "growth in revenue": "growth(revenue,1)", "change in receivables": "(receivables-prev(receivables,1))", "3 month total of revenue": "sum(revenue,3)", "revenue last month": "prev(revenue,1)", "receivables 3 months ago": "prev(receivables,3)", "revenue (last twelve months) divided by employees": "revenue_ltm/employees", "10% of revenue": "(10/100)*revenue", "(revenue - opex) / revenue in percent": "(revenue-opex)/revenue*100", "Cost per site = operating expenses per operating site": "opex/sites"}
    def words():
        new()
        for q, f in SAY.items(): g.fill("#nfs", q); click("[data-a=nfsay]"); assert g.input_value("#fxt") == f and "Read as" in txt("#nfm"), (q, g.input_value("#fxt"), txt("#nfm"))
        assert g.input_value("#nfn") == "Cost per site"; g.fill("#nfs", "revenue plus collections divided by employees"); click("[data-a=nfsay]"); assert "Add brackets" in txt("#nfm"); was = g.input_value("#fxt")
        for q, w in (("revenue weighted by happiness", "weighted"), ("revenue divided by", "complete formula"), ("the usual thing", "could not place")): g.fill("#nfs", q); click("[data-a=nfsay]"); s = txt("#nfm"); assert w in s and g.input_value("#fxt") == was and "ask Claude" in s, (q, s)
        shut(); return f"{len(SAY)} descriptions became the expected formula, with the reading shown back. Three unclear ones were refused with the words at fault, and nothing was guessed"
    t(N_, "Create a formula from a description in words", words)

    TWIN = {"gross_profit/revenue*100": "Gross margin", "100*gross_profit/revenue": "Gross margin", "gross_profit/(revenue/100)": "Gross margin", "(revenue-cogs_calc)/revenue*100": "Gross margin", "(1-cogs_calc/revenue)*100": "Gross margin", "revenue*12": "Annualised revenue run rate", "4*(revenue+revenue+revenue)": "Annualised revenue run rate", "growth(revenue,1)": "Revenue growth (MoM)", "(revenue-prev(revenue,1))/prev(revenue,1)*100": "Revenue growth (MoM)", "gross_profit-opex": "EBITDA (estimated operating result)", "burn_ex_financing/sites": "Cash burn per site", "revenue": "Revenue"}
    def twins():
        new("Another name")
        ev("document.querySelector('#fxt').closest('details').open=true")
        for f, n in TWIN.items(): g.fill("#fxt", f); g.wait_for_timeout(420); s = txt("#fxr"); assert SAMEQ(n) in s and off(), (f, n, s[:400])
        g.fill("#fxt", "gross_profit/revenue*100"); g.fill("#nfd_", "My note"); g.wait_for_timeout(420); click("#fxr [data-nfv]"); s = pan(); assert "Gross margin" in s and "Formula" in s; click("[data-pb]"); assert g.input_value("#nfn") == "Another name" and g.input_value("#nfd_") == "My note" and g.input_value("#fxt") == "gross_profit/revenue*100"; g.wait_for_timeout(300); n0 = ev("document.querySelectorAll('.lib tbody tr').length"); click("#fxr [data-nfu]"); assert "Gross margin" in pan() and "Another name" not in txt(); shut(); return f"{len(TWIN)} rewrites found under other names, including reordered, bracketed and nested ones. Saving is blocked. View existing returns to the draft; Use existing opens it and saves nothing"
    t(N_, "Duplicates are found by the maths, not the text", twins)

    def near():
        new("Opex cover", "gross_profit/opex"); s = txt("#fxr"); assert "Similar formulas" in s and "another scale" in s and "Gross profit cover of opex" in s and off(), s[:400]; g.check("#nfok"); assert not off(); g.fill("#fxt", "revenue/gross_profit"); g.wait_for_timeout(420); assert "upside down" in txt("#fxr") and off(), "The tick must not carry over"; new("Gross margins", "revenue/sites-opex/sites"); assert "very similar name" in txt("#fxr"); new("Operating cost per screening", "opex/volume"); r = txt("#fxr"); shut(); return "Same measure on another scale, upside-down ratio and a near-identical name are shown for review, and saving waits for a tick"
    t(N_, "Similar formulas need a look first", near)

    BAD = (("nonsense/revenue", "Unknown metric", "x"), ("revenue/recurring_revenue", "is not available", "x"), ("revenue+receivable_days", "Units do not match", "money"), ("revenue/sites", "Wrong unit", "days"), ("revenue/(cash-cash)", "divides by zero", "x"), ("revenue/", "incomplete", "x"), ("c_new_/revenue", "", "x"), ("alert(1)", "not an approved function", "x"), ("revenue;cash", "Unexpected", "x"), ("12/3", "does not use any metric", "count"))
    def faults():
        for f, w, u in BAD: new("Faulty", f, u); s = txt("#fxr"); assert w in s and off(), (f, w, s[:300])
        new("Gross margin", "opex/volume"); g.select_option("#fxu", "PM-A"); g.locator("#nfok").check() if g.locator("#nfok").count() else 0; assert "is already used" in txt("#fxr") and off(); new("", "opex/volume"); g.select_option("#fxu", "PM-A"); g.locator("#nfok").check() if g.locator("#nfok").count() else 0; click("[data-a=nfsave]"); assert "Give the formula a name" in txt("#fxe"); shut(); calc("ebitda"); click("#din [data-fx]"); ev("document.querySelector('#fxt').closest('details').open=true"); g.fill("#fxt", "ebitda_margin*revenue/100"); assert "Circular" in txt("#fxr") and g.is_disabled("[data-a=fxsave]"); shut(); return f"{len(BAD)} faulty formulas refused with a plain reason: missing inputs, wrong units, circular use, zero divisor and code. A used name and an empty name are refused too"
    t(N_, "Faulty formulas are refused before saving", faults)

    def units():
        new("Burn share", "burn_ex_financing/cash", "pct"); assert "looks like a share" in txt("#fxr"); click("[data-nfx=pct]"); g.wait_for_timeout(200); assert g.input_value("#fxt") == "burn_ex_financing/cash*100" and "26.1%" in CH()[-1][1], CH()[-1]; new("Opex a screening", "opex/volume", "unit_money"); assert "not whole currency" in txt("#fxr"); click("[data-nfx=cu]"); g.wait_for_timeout(200); vol = next(v for k, v in INP.items() if "screen" in k)[-1] * 1000; w = 71 * 1e5 / vol; assert f"{w:,.0f}" in CH()[-1][1], (w, CH()[-1]); out = [CH()[-1][1]]
        new("Screenings to staff site ratio", "volume/sites/days(1)", "custom", "screenings per site-day"); s = CH()[-1][1]; assert "screenings per site-day" in s, s; out.append(s); g.select_option("#nfdir", "up"); g.locator("#nfok").check() if g.locator("#nfok").count() else 0; keep(); assert s in pan() and "Verified" in pan(), pan()[:400]; nav_ = shut(); nav("formulas"); g.fill("#fxq", "staff site ratio"); g.wait_for_timeout(150); assert "screenings per site-day" in txt(".lib"); return f"Percentage and whole-currency conversions offered and applied; custom unit shown everywhere: {out[1]}"
    t(N_, "Units: percentage, whole currency and custom", units)

    def flows():
        new("Burn to cash", "burn_ex_financing/cash*100", "pct"); g.select_option("#nfdir", "down"); ev("document.querySelector('#nfx').open=true"); g.check("#nfp"); g.select_option("#nfl", "Critical"); g.check("#nfa"); g.select_option("#nfop", ">"); g.fill("#fxw", "Agreed at review"); g.select_option("#fxu", "PM-A"); g.locator("#nfok").check() if g.locator("#nfok").count() else 0; click("[data-a=nfsave]"); assert "warning or a critical" in txt("#fxe"); g.fill("#nfw", "15"); g.fill("#nfk", "25"); keep(); shut(); co(); s = txt(); assert "26.1%" in txt(".kpi:has-text('Burn to cash')"), s[:900]; click(".tabs [data-tab='Targets & Alerts']"); s = txt(); assert "Burn to cash" in s; click(".tabs [data-tab='All Metrics']"); g.fill("#mq", "burn to cash"); g.wait_for_timeout(150); assert "26.1%" in txt(); click("#bell"); assert "Burn to cash" in txt("#dlg"), txt("#dlg")[:500]; shut(); nav("reports"); d = Document(dl("[data-doc='NEUROLENS|2026-12'] >> nth=0")); w = "\n".join([p.text for p in d.paragraphs] + [c.text for tb in d.tables for r in tb.rows for c in r.cells]); assert "Burn to cash" in w and "26.1%" in w; x = openpyxl.load_workbook(dl("[data-calc='NEUROLENS|2026-12'] >> nth=0")); assert any(r[0] == "c_burn_to_cash" for r in x["Calculations"].iter_rows(values_only=True)); return "On the company page, in All Metrics, Targets & Alerts, the alert list, the Word review and the calculation workbook"
    t(N_, "Priority KPI, alert, dashboard and reports", flows)

    def audit():
        nav("audit"); r = ev("[...document.querySelectorAll('.au tr.k')].map(r=>[...r.cells].map(c=>c.innerText.trim()))"); e = [x for x in r if x[4].startswith("Formula created")]; assert len(e) == 3 and not any(x[4].startswith("KPI formula") for x in r), r[:6]; click(".au tr.k:has-text('Burn to cash'):has-text('Formula created') button >> nth=0"); s = txt(".au"); assert all(w in s for w in ("Agreed at review", "Portfolio Manager A", "26.1%", "Unit", "Company")), s[:1500]; shut(); calc("c_burn_to_cash"); click("#din [data-fx]"); ev("document.querySelector('#fxt').closest('details').open=true"); g.fill("#fxt", "avg(burn_ex_financing,3)/cash*100"); g.fill("#fxw", "Smoother"); g.select_option("#fxu", "PM-A"); click("[data-a=fxsave]"); g.wait_for_selector("#dlg.side", timeout=15000); idle(); g.wait_for_timeout(200); s = pan(); assert "Version 2" in s and "Version 1" in s and "23.5%" in s, s[-900:]; click("#din [data-fx$='|1']"); g.fill("#fxw", "Back"); g.select_option("#fxu", "PM-A"); click("[data-a=fxsave]"); g.wait_for_selector("#dlg.side", timeout=15000); idle(); g.wait_for_timeout(200); s = pan(); assert "Version 3, restored" in s and "26.1%" in s, s[-900:]; shut(); return "Created, edited to version 2 (23.5%), and version 1 restored as version 3 (26.1%), each with an audit event, reason and person"
    t(N_, "Version history and Audit Trail", audit)

    def month():
        shut(); click("#ctx [data-a=verify]"); click("[data-vgo=january]"); click("[data-a=january]"); g.wait_for_selector("[data-a=process]"); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); shut(); s = calc("c_burn_to_cash", "2027-01"); w = (280 - 222.7) / 222.7 * 100; assert f"{w:.1f}%" in s and "Verified" in s and "Version 3" in s, (w, s[:500]); s = calc("c_cash_burn_per_site", "2027-01"); assert "No result" not in s[:200] and "Verified" in s; g.reload(); g.wait_for_timeout(1500); demo(); s = calc("c_burn_to_cash", "2027-01"); assert f"{w:.1f}%" in s, s[:300]; s = calc("c_burn_to_cash", "2026-12"); assert "26.1%" in s; shut(); click("#ctx [data-a=askReset]"); click("[data-a=resetNow]"); g.wait_for_timeout(1300); return f"January filled in by itself: {w:.1f}%, matching separate arithmetic. December unchanged, and all of it still there after a reload"
    t(N_, "Formulas persist through the next MIS and a reload", month)

    BASE = {}
    def many():
        live(); nav("overview"); ev("localStorage.setItem('mti-started','1')")
        for n in ("Alphaco", "Betaco", "Gammaco"):
            click("header [data-a=addco]"); g.fill("#a_name", n); click("[data-a=saveco]"); g.wait_for_selector("text=Ready for the first MIS"); idle(); w = openpyxl.load_workbook(IN / "NeuroLens_MIS.xlsx"); a = w.active; a["A1"] = n + ": monthly MIS, ₹ lakh"; a["G8"] = 280 if n == "Alphaco" else 300
            if n == "Gammaco": [a.delete_rows(r[0].row) for r in reversed(list(a.iter_rows(min_row=4))) if r[0].value and "site" in str(r[0].value).lower()]
            p = T / f"{n}.xlsx"; w.save(p); click("#main [data-a=uploadco]")
            with g.expect_file_chooser() as c: click("[data-pick]")
            c.value.set_files(str(p)); g.wait_for_selector("[data-a=process]"); g.select_option("[data-u^=company]", label=n); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); shut(); idle()
        new("Burn per site", "burn_ex_financing/sites", "money"); g.select_option("#nfsc", "all"); g.wait_for_timeout(300); s = txt("#fxr"); assert len(CH()[-1]) == 4 and "Gammaco will be skipped" in s, s; g.fill("#fxw", "House measure"); g.fill("#fxu", "R. Analyst"); click("[data-a=nfsave]"); g.wait_for_selector("text=Gammaco:", timeout=20000); idle(); shut(); s1 = calc_co("ALPHACO", "c_burn_per_site"); s2 = calc_co("BETACO", "c_burn_per_site"); assert "8.1" in s1 and "5.9" in s2, (s1[:200], s2[:200])
        new("Opex share of cash", "opex/cash*100", "pct"); g.select_option("#nfsc", "some"); [g.uncheck(f"[data-nfc={k}]") if g.is_checked(f"[data-nfc={k}]") else 0 for k in ("BETACO", "GAMMACO")]; g.check("[data-nfc=ALPHACO]"); g.wait_for_timeout(300); g.locator("#nfok").check() if g.locator("#nfok").count() else 0; keep(); shut()
        calc_co("ALPHACO", "c_opex_share_of_cash"); click("#din [data-nfm]"); assert g.input_value("#nfn") == "Opex share of cash" and g.is_checked("[data-nfc=BETACO]") and g.is_checked("[data-nfc=GAMMACO]") and not g.is_checked("[data-nfc=ALPHACO]"); g.wait_for_timeout(300); g.locator("#nfok").check() if g.locator("#nfok").count() else 0; keep(); shut(); g.reload(); g.wait_for_selector("#ctx .livet"); g.wait_for_timeout(900)
        for k, w in (("ALPHACO", 71 / 280), ("BETACO", 71 / 300), ("GAMMACO", 71 / 300)): s = calc_co(k, "c_opex_share_of_cash"); assert f"{w * 100:.1f}%" in s and "Verified" in s and "R. Analyst" in s, (k, s[:300])
        shut(); nav("audit"); r = ev("[...document.querySelectorAll('.au tr.k')].map(r=>[...r.cells].map(c=>c.innerText.trim()))"); e = [x[2] for x in r if x[4].startswith("Formula created")]; assert sorted(e) == ["Alphaco", "Alphaco", "Betaco", "Betaco", "Gammaco"], e; nav("reports"); BASE["trk"] = dl("[data-a=fullTracker]"); s = ut.Store.load(BASE["trk"]); assert len(s.t["formulas"]) == 5 and {x["scope"] for x in s.t["formulas"]} == {"Portfolio", "Company", "Selected companies"}, {x["scope"] for x in s.t["formulas"]}; demo(); nav("formulas"); g.fill("#fxq", "opex share of cash"); g.wait_for_timeout(150); assert "c_opex_share" not in (ev("document.querySelector('.lib').innerHTML")); live(); return "Entire portfolio (one company skipped, with the reason), one company, then extended to two more. Kept after a reload and in the tracker. The demo did not change"
    def calc_co(k, m): shut(); nav("formulas"); click("[data-a=fxclear]") if g.locator("[data-a=fxclear]").count() else None; g.fill("#fxq", m); g.wait_for_timeout(150); click(f".lib tbody [data-pn*='{k}|{m}|'] .lk"); return pan()
    t(N_, "Live Portfolio: one, several or all companies", many)

    def claude():
        out = T / "cl"; doc = T / "m.json"; doc.write_text(json.dumps(dict(company_id="GAMMACO", metrics=[dict(name="Margin by another name", formula="(revenue-cogs_calc)/revenue*100", unit="pct"), dict(name="Opex cover", formula="gross_profit/opex", unit="x"), dict(name="Mixed", formula="revenue+receivable_days", unit="money"), dict(name="Net cash to opex", formula="cash/avg(opex,3)", unit="x", description="Months of cost held", reviewed=True, priority="High", alert=dict(op="<", warning=6, critical=4), reason="Asked in chat", companies="all")]))); o = io.StringIO()
        with contextlib.redirect_stdout(o): run.main(["apply", str(doc), "--tracker", str(BASE["trk"]), "--out", str(out), "--by", "Claude for R. Analyst"])
        j = json.loads(o.getvalue())["applied"]; no = {x["name"]: x["why"] for x in j["metrics_not_added"]}; assert "This formula already exists under Gross margin" in no["Margin by another name"] and "Similar formulas" in no["Opex cover"] and "Units do not match" in no["Mixed"], no; assert len(j["metrics_added"]) == 3 and len(j["metrics_added"][0]["history"]) == 6, j; tr = out / "Portfolio Intelligence/Portfolio Tracker/Portfolio_Tracker.xlsx"; s = ut.Store.load(tr); c = s.one("companies", company_id="ALPHACO"); r = vc.audit(s, c, out / "Portfolio Intelligence"); k = {a: vc.tally(r[a]) for a in ("metrics", "scenarios", "targets", "quarter", "reports", "edge")}; assert not any(v["Difference"] for v in k.values()), [x for a in k for x in r[a] if x["status"] == "Difference"][:4]; assert sum(e["event"] == "Formula created" and "Claude" in e["user"] for e in s.t["audit"]) == 3; m = next(m for m in s.t["metrics"] if m["company_id"] == "ALPHACO" and m["metric_id"] == "c_net_cash_to_opex" and m["period"] == "2026-12" and m["is_current"]); assert abs(m["value"] - 280 / ((63 + 66 + 71) / 3)) < 1e-9, m["value"]; return f"Duplicate, similar and faulty formulas were stopped; one was added to all three companies with priority and alert. {sum(v['Verified'] for v in k.values())} figures verified, reports included"
    t(N_, "Claude's own route has the same checks", claude)

    def parity():
        d = T / "p"; 
        with quiet(): run.main(["blank", "--sample-managers", "--out", str(d / "b")]); run.main(["review", str(IN / "NeuroLens_MIS.xlsx"), "--tracker", str(d / "b/Portfolio_Tracker_Blank.xlsx"), "--out", str(d)])
        tr = d / "Portfolio Intelligence/Portfolio Tracker/Portfolio_Tracker.xlsx"; st = ut.Store.load(tr); snap = bs.snapshot(st); c = st.t["companies"][0]; e = cm.engine(st, c); FS = [*TWIN, *SAY.values(), "gross_profit/opex", "revenue/gross_profit", "avg(revenue,3)-revenue", "pos(revenue-opex)/opex", "available_cash/avg(burn_ex_financing,6)", "receivables*30/revenue", "volume/sites/days(1)", "top_customer_pct*revenue", "first(credit_sales,revenue)/receivables"]; FS = [f for f in FS if f != "burn_ex_financing/sites"]; py = [xm.same_formula(st, c, f, e.inputs, name="Gross margins") for f in FS]
        V = [dict(name="Burn to cash", formula="burn_ex_financing/cash*100", unit="pct", direction="down", description="Share of cash used in the month", reviewed=True, priority="Critical", alert=dict(op=">", warning=15, critical=25), reason="Agreed"), dict(name="Site days", formula="volume/sites/days(1)", unit="custom:per site-day", reviewed=True)]
        for v in V: xm.add_metric(st, c, dict(v), "Tester", cm.engine(st, c).inputs, cm.periods(st, c["company_id"]))
        run.recompute_all(st, c) if hasattr(run, "recompute_all") else None; js = ev("""async ([snap,FS,V])=>{const W=MTW(snap.config.full),s=new W.Store();W.graft(s,'_shared',await W.unpack(snap.state.shared));for(const [c,z] of Object.entries(snap.state.companies))W.graft(s,c,await W.unpack(z));const c=s.t.companies[0],same=FS.map(f=>W.sameFormula(s,c,f,null,'Gross margins'));for(const v of V)W.addMetric(s,c,v,'Tester');return {same,t:s.t}}""", [snap, FS, V]); drop = ("changed_at", "created_at", "updated_at", "rev", "updated_by"); cl = lambda xs: [{k: v for k, v in x.items() if k not in drop and v not in (None, "")} for x in xs]
        assert json.dumps(py, sort_keys=True) == json.dumps(js["same"], sort_keys=True), next((f, a, z) for f, a, z in zip(FS, py, js["same"]) if a != z)
        for tb in ("definitions", "formulas", "priorities", "rules"): a, z = cl(st.t[tb]), cl(js["t"][tb]); assert json.dumps(a, sort_keys=True) == json.dumps(z, sort_keys=True), next(((p, q) for p, q in zip(a, z) if p != q), (len(a), len(z)))
        return f"{len(FS)} duplicate checks and every saved row identical in the page and in Claude's scripts"
    t(N_, "The page and Claude's scripts agree", parity)

    def guide():
        demo(); nav("guide"); ev("document.querySelectorAll('main details').forEach(d=>d.open=true)"); s = txt(); assert "Add your own formula" in s and "What is checked before a formula is saved" in s; click("main [data-gg=newfx] >> nth=0"); out = []
        for q, u, w in (("EBITDA divided by operating sites", "money", "-₹5.7 lakh"), ("cash balance divided by 3-month average operating expenses", "months", f"{280 / ((63 + 66 + 71) / 3):.1f} months")): g.fill("#nfs", q); click("[data-a=nfsay]"); g.select_option("#nfu_", u); g.wait_for_timeout(420); assert w in CH()[-1][1], (q, CH()[-1], w); out.append(w)
        g.fill("#nfs", "(gross profit - opex) / revenue in percent"); click("[data-a=nfsay]"); g.wait_for_timeout(420); assert SAMEQ("EBITDA margin") in txt("#fxr"), txt("#fxr")[:300]; shut(); return "The three worked examples in the Guide give what it says: " + ", ".join(out) + ", and a duplicate of EBITDA margin"
    t(N_, "The Guide's examples work as written", guide)

    def phone():
        g.set_viewport_size(dict(width=380, height=780)); new("Phone", "opex/volume"); w = ev("[document.documentElement.scrollWidth, document.querySelector('#dlg').scrollWidth, document.querySelector('#dlg').clientWidth]"); g.screenshot(path="/tmp/nfphone.png"); assert w[0] <= 381 and w[1] <= w[2] + 1, w; bad = ev("[...document.querySelectorAll('#dlg input,#dlg select')].filter(e=>e.offsetParent&&!e.labels?.length&&!e.getAttribute('aria-label')).map(e=>e.id)"); assert not bad, bad; shut(); g.set_viewport_size(dict(width=1440, height=900)); return "Fits a 380 px screen, and every field has a label"
    t(N_, "Phone width and labels", phone)

    def report():
        shut(); live(); nav("formulas"); w = openpyxl.load_workbook(dl("[data-a=calcaudit]")); rows = list(w["Metrics"].iter_rows(min_row=2, values_only=True)); st = [r[10] for r in rows]; mine = [r for r in rows if any(str(x).startswith("Burn per site") for x in r)]; assert "Difference" not in st and mine and st.count("Verified") > 250, st.count("Verified"); assert not ERR, ERR[:3]; return f"{st.count('Verified')} results verified, new formulas included, and no page errors"
    t(N_, "New formulas are in the Calculation Audit Report", report)
