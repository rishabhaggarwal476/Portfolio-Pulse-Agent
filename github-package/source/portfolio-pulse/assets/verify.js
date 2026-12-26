// Independent check of the page's figures. It shares no code with engine.js: its own formula reader, its own calendar, and exact fractions instead of decimals.
// It starts from the reported figures, so a result is Verified only when two separate calculations agree. tests/ compares it with verify_calculations.py.
const MTCheck = (() => {
  const gcd = (a, b) => { a = a < 0n ? -a : a; while (b) [a, b] = [b, a % b]; return a || 1n; }, F = (n, d = 1n) => { if (d < 0n) { n = -n; d = -d; } const g = gcd(n, d); return [n / g, d / g]; };
  const from = x => { let s = String(x), e = 0; const m = s.match(/^(-?[\d.]+)e([+-]?\d+)$/i); if (m) { s = m[1]; e = +m[2]; } const i = s.indexOf("."), k = (i < 0 ? 0 : s.length - i - 1) - e, n = BigInt(s.replace(".", "")); return k >= 0 ? F(n, 10n ** BigInt(k)) : F(n * 10n ** BigInt(-k)); };
  const add = (a, b) => F(a[0] * b[1] + b[0] * a[1], a[1] * b[1]), mul = (a, b) => F(a[0] * b[0], a[1] * b[1]), neg = a => [-a[0], a[1]], div = (a, b) => b[0] === 0n ? null : F(a[0] * b[1], a[1] * b[0]), int = n => F(BigInt(n)), less = (a, b) => a[0] * b[1] < b[0] * a[1];
  const num = a => { if (!a) return null; const s = a[0] < 0n ? -1 : 1; let n = a[0] < 0n ? -a[0] : a[0], q = n / a[1], r = n % a[1], out = q.toString() + "."; for (let i = 0; i < 24 && r; i++) { r *= 10n; out += r / a[1]; r %= a[1]; } return s * parseFloat(out); };
  const back = (p, n) => { const d = new Date(Date.UTC(+p.slice(0, 4), +p.slice(5) - 1 - n, 1)); return d.toISOString().slice(0, 7); }, W = ["prev", "avg", "sum", "prevavg", "growth", "cagr"];
  function read(text) {   // precedence climbing over a token list; gives nested arrays
    const t = String(text).match(/\d+\.?\d*|\.\d+|\w+|[^\s\w]/g) || []; let i = 0; const rank = { "+": 1, "-": 1, "*": 2, "/": 2 };
    const level = least => { let x = t[i++], left; if (x === "-") left = ["op", "*", ["num", int(-1)], level(3)]; else if (x === "(") { left = level(0); i++; } else if (/^[\d.]/.test(x)) left = ["num", from(x)]; else if (t[i] === "(") { i++; const a = []; while (t[i] !== ")") { a.push(level(0)); if (t[i] === ",") i++; } i++; left = ["call", x, a]; } else left = ["name", x]; while (rank[t[i]] > least) { const o = t[i++]; left = ["op", o, left, level(rank[o])]; } return left; };
    return level(0);
  }
  /** reported: {metric: {month: value}}; defs: the metric library, with any formula versions */
  function check(reported, defs, cu, feed) {   // feed(metric, month): supplies test numbers when two formulas are compared
    const seen = {}, trees = {}, raw = {}; for (const m in reported) { raw[m] = {}; for (const p in reported[m]) raw[m][p] = from(reported[m][p]); }
    const rule = (m, p) => [["", defs[m].base || defs[m].formula], ...(defs[m].versions || []).map(v => [v.from, v.formula])].filter(([a]) => !a || a <= p).at(-1)[1], tree = f => trees[f] ||= read(f);
    const value = (m, p) => { const k = m + p; if (k in seen) return seen[k]; if (!defs[m]?.formula) return seen[k] = feed ? (x => x === null ? null : int(x))(feed(m, p)) : raw[m]?.[p] || null; seen[k] = null; return seen[k] = work(tree(rule(m, p)), p); };
    const many = (f, a) => W.includes(f) && a.length > 1 ? Number(a[1][1][0]) : 1;
    function work(n, p) {
      if (n[0] === "num") return n[1]; if (n[0] === "name") return n[1] === "cu" ? from(cu) : value(n[1], p);
      if (n[0] === "op") { const a = work(n[2], p), b = work(n[3], p); if (!a || !b) return null; return n[1] === "+" ? add(a, b) : n[1] === "-" ? add(a, neg(b)) : n[1] === "*" ? mul(a, b) : div(a, b); }
      const f = n[1], a = n[2], k = many(f, a); if (f === "months") return int(1); if (f === "days") { let d = 0; for (let i = 0; i < (a.length ? Number(a[0][1][0]) : 1); i++) { const q = back(p, i); d += Math.round((Date.UTC(+q.slice(0, 4), +q.slice(5), 1) - Date.UTC(+q.slice(0, 4), +q.slice(5) - 1, 1)) / 864e5); } return int(d); }
      if (W.includes(f)) {
        const then = i => work(a[0], back(p, i)); if (f === "prev") return then(k); if (f === "growth" || f === "cagr") { const x = then(0), y = then(k); if (!x || !y || y[0] <= 0n || f === "cagr" && x[0] <= 0n) return null; return f === "growth" ? mul(add(div(x, y), int(-1)), int(100)) : from((Math.exp((Math.log(num(x)) - Math.log(num(y))) / k) - 1) * 100); }
        let xs = Array.from({ length: k }, (_, i) => then(i + (f === "prevavg"))); if (f === "avg" && xs.includes(null)) xs = xs.slice(0, xs.indexOf(null)); if (!xs.length || xs.includes(null)) return null; const s = xs.reduce(add); return f === "sum" ? s : div(s, int(xs.length));
      }
      const v = a.map(x => work(x, p)); if (f === "first") return v.find(Boolean) || null; if (f === "or0") return v[0] || int(0); if (f === "pos") return v[0] && v[0][0] > 0n ? v[0] : null; if (v.includes(null)) return null; if (f === "abs") return v[0][0] < 0n ? neg(v[0]) : v[0]; return v.reduce((x, y) => less(x, y) === (f === "min") ? x : y);
    }
    function reads(m, p) {   // every figure the formula reads, with its month
      const out = [], had = new Set(), go = (n, q) => { if (n[0] === "name") { const v = n[1] === "cu" ? null : value(n[1], q); if (v && !had.has(n[1] + q)) { had.add(n[1] + q); out.push([n[1], q, num(v)]); } } else if (n[0] === "op") { go(n[2], q); go(n[3], q); } else if (n[0] === "call") { const f = n[1], a = n[2], k = many(f, a); if (f === "first") { const x = a.find(x => work(x, q)); return x && go(x, q); } if (f === "days") return; const at = { prev: [k], growth: [0, k], cagr: [0, k], avg: [...Array(k).keys()], sum: [...Array(k).keys()], prevavg: [...Array(k).keys()].map(i => i + 1) }[f] || [0]; for (const i of at) for (const x of W.includes(f) ? a.slice(0, 1) : a) go(x, back(q, i)); } }; go(tree(rule(m, p)), p); return out;
    }
    /** The formula in words, or with its numbers filled in when a month is given. */
    function words(f, name, p, fmt, used) {   // used: the wording for one month, naming only the branch that applied
      // what a wrapped part really is, so brackets are kept wherever they change the meaning
      const core = (x, q) => { if (x[0] !== "call") return x; const [, f, a] = x; if (f === "growth" || f === "cagr") return ["op", "*"]; if (["first", "min", "max"].includes(f)) { if (q && f === "first") { const y = a.find(z => work(z, q)); return y ? core(y, q) : x; } return ["list"]; } if (q && (f === "pos" || f === "or0" && work(a[0], q)) || q && !used && f === "prev") return core(a[0], f === "prev" ? back(q, many(f, a)) : q); return x; };
      const say = (n, q) => {
        if (n[0] === "num") return String(num(n[1])); if (n[0] === "name") { if (!q || used) return n[1] === "cu" ? "currency units" : name(n[1]); const v = n[1] === "cu" ? from(cu) : value(n[1], q); return v ? fmt(num(v)) : "n/a"; }
        if (n[0] === "op") { if (n[1] === "*" && n[2][0] === "num" && n[2][1][0] === -1n) return "−" + say(n[3], q); const w = (x, r) => { const z = core(x, q), t = say(x, q); return z[0] === "op" && ("*/".includes(n[1]) && "+-".includes(z[1]) || r && "-/".includes(n[1])) || z[0] === "list" ? `(${t})` : t; }; return `${w(n[2])} ${{ "+": "+", "-": "−", "*": "×", "/": "÷" }[n[1]]} ${w(n[3], 1)}`; }
        const br = x => a[0]?.[0] === "op" ? `(${x})` : x, f = n[1], a = n[2], k = many(f, a), mo = k === 1 ? "month" : k + " months"; if (f === "months") return q && !used ? "1" : "months in the period"; if (f === "days") { const d = a.length ? Number(a[0][1][0]) : 1; return q && !used ? String(num(work(n, q))) : d === 1 ? "days in the month" : `days in the ${d} months`; }
        if (q && !used && W.includes(f)) { const at = i => say(a[0], back(q, i)); if (f === "prev") return at(k); if (f === "growth" || f === "cagr") return `((${at(0)} ÷ ${at(k)})${f === "growth" ? "" : `^(1/${k})`} − 1) × 100`; const xs = [...Array(k).keys()].map(i => i + (f === "prevavg")).filter(i => work(a[0], back(q, i))).map(at); return `${f === "sum" ? "sum" : "average"} of (${xs.join(", ")})`; }
        if (q && f === "first") { const x = a.find(x => work(x, q)); return x ? say(x, q) : "n/a"; } if (q && f === "or0") return work(a[0], q) ? say(a[0], q) : "0"; if (q && f === "pos") return say(a[0], q); const x = say(a[0], q);
        return { prev: `${br(x)} ${k} month${k === 1 ? "" : "s"} earlier`, avg: `${k}-month average of ${br(x)}`, sum: `${k}-month total of ${br(x)}`, prevavg: `average of ${br(x)} over the previous ${mo}`, growth: `(${br(x)} ÷ ${br(x)} ${k} month${k === 1 ? "" : "s"} earlier − 1) × 100`, cagr: `((${br(x)} ÷ ${br(x)} ${k} months earlier) ^ (1 ÷ ${k}) − 1) × 100`, or0: `${br(x)} (0 if not reported)`, pos: `${br(x)} (only if above zero)`, abs: `size of ${x}` }[f] || { first: "first available of: ", min: "smaller of: ", max: "larger of: " }[f] + a.map(z => say(z, q)).join("; ");
      }; return say(tree(f), p);
    }
    const near = (a, b) => { const x = a ?? null, y = b ?? null; return (x === null) === (y === null) && (x === null || Math.abs(x - y) <= 1.1e-6 * Math.max(1, Math.abs(x))); };
    return { expr: (f, p) => num(work(tree(f), p)), value: (m, p) => num(value(m, p)), status: (m, p, shown) => { let v; try { v = num(value(m, p)); } catch { return "Not checked"; } return !near(shown, v) ? "Difference" : v === null ? "Not enough data" : "Verified"; }, near, reads, words, rule };
  }
  /** Base and downside cash scenarios from the stored starting figures, with separate arithmetic. */
  function cash(s, a, H) {
    const X = Object.fromEntries(Object.entries({ ...s }).filter(([, v]) => typeof v === "number").map(([k, v]) => [k, from(v)])), A = Object.fromEntries(Object.entries(a).map(([k, v]) => [k, from(v)])), pct = x => div(x, int(100)), sub = (x, y) => add(x, neg(y)), one = int(1), pow = (x, n) => [x[0] ** BigInt(n), x[1] ** BigInt(n)], full = s.method !== "burn", out = {};
    const burn = (kind, i) => { if (!full) return kind === "base" ? X.avg_burn : mul(X.avg_burn, F(6n, 5n)); const g = add(one, pct(A.revenue_growth_pct)), r = mul(X.revenue, pow(g, i)), m = add(X.margin, pct(A.margin_change_pp)), o = sub(add(mul(X.opex, pow(add(one, pct(A.opex_growth_pct)), i)), A.capex_monthly), X.other || int(0)); let cost = mul(r, sub(one, m)), got = mul(r, X.rate); if (kind === "delay") { const late = Math.trunc(a.delay_months), old = i > late ? mul(mul(mul(X.revenue, pow(g, i - late)), X.rate), X.top) : int(0); got = add(mul(got, sub(one, X.top)), old); } if (kind === "churn") { cost = sub(cost, mul(mul(mul(r, X.top), sub(one, m)), pct(A.avoidable_cogs_pct))); got = mul(mul(r, sub(one, X.top)), X.rate); } if (kind === "shock") { const z = mul(r, sub(one, pct(A.revenue_shock_pct))); cost = mul(z, add(sub(one, m), pct(A.margin_shock_pp))); got = mul(z, X.rate); } return sub(add(cost, o), got); };
    for (const k of !full || s.top * 100 < a.concentration_trigger_pct ? ["base", "shock"] : ["base", "delay", "churn"]) { let left = add(X.cash, A.fund_committed_financing), run = null; const path = [left]; for (let i = 1; i <= H; i++) { const b = burn(k, i); if (run === null && b[0] > 0n && less(left, b)) run = num(add(int(i - 1), div(left, b))); left = sub(left, b); path.push(left); } out[k] = { runway: run, burn: num(div(add(add(burn(k, 1), burn(k, 2)), burn(k, 3)), int(3))), path: path.slice(1).map(num) }; } return out;
  }
  return { check, cash, back };
})();
if (typeof module !== "undefined") module.exports = MTCheck;
