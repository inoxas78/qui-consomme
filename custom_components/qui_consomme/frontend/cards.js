/* Qui Consomme cards. No external dependency. */
const COL = { water_heating: ["#257de0", "#338ced", "mdi:water-boiler"], heating: ["#f47230", "#e76624", "mdi:heat-pump"], cooling: ["#00b894", "#00a888", "mdi:fridge"], lighting: ["#f2a600", "#d28e05", "mdi:lightbulb"], cooking: ["#ee7fac", "#e24d8b", "mdi:stove"], laundry: ["#008a17", "#0aac23", "mdi:washing-machine"], multimedia: ["#6a4ce2", "#9887ef", "mdi:television"], car: ["#ec4647", "#eb6263", "mdi:car-electric"], standby: ["#6f7b88", "#8894a1", "mdi:power-sleep"], other: ["#b9bec4", "#565c63", "mdi:dots-horizontal"] };
const IDS = Object.keys(COL);
const TXT = {
  fr: { day: "Jour", week: "Semaine", month: "Mois", today: "Aujourd'hui", yesterday: "Hier", prev: "Période précédente", next: "Période suivante", none: "Aucune donnée pour cette période.", now: "En ce moment", hours: "Heure par heure", days: "Jour par jour", hint: "kWh, touchez une barre pour le détail", load: "Chargement…", miss: "Installez et configurez l'intégration Qui Consomme.", draws: "Appel par appel", intro: "Chaque gros appel de courant d'au moins 2 minutes. Votre réponse fait foi, corrige les totaux et entraîne l'algorithme.", todo: "À préciser", done: "Répondus", all: "Tous", guess: "Mon idée", you: "Vous", choose: "Choisir…", clear: "Effacer ma réponse", empty: "Rien à préciser.", right: "de bonnes réponses", ans: "réponses apprises", auto: "exemples appris seuls", sure: "sûr à", judged: "sur les {n} dernières, jugées avant d'apprendre",
    proof: { water: "reconnu à son remplissage d'eau", oven: "le four est chaud", kitchen: "quelqu'un en cuisine", climate: "les clims tournent, démarrage progressif", plug: "retard d'une prise mesurée" }, guessed: "d'après la forme de l'appel" },
  en: { day: "Day", week: "Week", month: "Month", today: "Today", yesterday: "Yesterday", prev: "Previous period", next: "Next period", none: "No data for this period.", now: "Right now", hours: "Hour by hour", days: "Day by day", hint: "kWh, touch a bar for details", load: "Loading…", miss: "Install and set up the Qui Consomme integration.", draws: "Draw by draw", intro: "Every big draw of at least 2 minutes. Your answer is final, corrects the totals and trains the algorithm.", todo: "To identify", done: "Answered", all: "All", guess: "My guess", you: "You", choose: "Choose…", clear: "Clear my answer", empty: "Nothing to identify.", right: "right guesses", ans: "answers learnt", auto: "examples learnt alone", sure: "sure at", judged: "over the last {n}, judged before learning",
    proof: { water: "recognised by its water filling", oven: "the oven is hot", kitchen: "someone in the kitchen", climate: "air conditioning running, smooth start", plug: "delay of a measured plug" }, guessed: "from the shape of the draw" },
};
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const BASE_CSS = `:host{display:block}ha-card{padding:20px;container-type:inline-size;font-variant-numeric:tabular-nums}button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;padding:0}button:focus-visible,select:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}.seg{display:inline-flex;flex-wrap:wrap;background:var(--secondary-background-color);border-radius:12px;padding:3px}.seg button{padding:7px 14px;border-radius:9px;color:var(--secondary-text-color);font-size:14px}.seg button[aria-pressed=true]{background:var(--card-background-color,#fff);color:var(--primary-text-color);font-weight:600;box-shadow:0 1px 3px rgba(0,0,0,.25)}.msg{padding:40px 0;text-align:center;color:var(--secondary-text-color)}.dot{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:8px}`;

class Base extends HTMLElement {
  setConfig(c) { this.c = c || {}; }
  getGridOptions() { return { columns: "full", min_columns: 6 }; }
  get t() { return TXT[(this._h?.locale?.language || "en").slice(0, 2)] || TXT.en; }
  get lang() { return this._h?.locale?.language || "en"; }
  num(x, n) { return x.toLocaleString(this.lang, { minimumFractionDigits: n, maximumFractionDigits: n }); }
  kwh(x) { return this.num(x, x < 10 ? 2 : 1) + " kWh"; }
  money(x) { try { return x.toLocaleString(this.lang, { style: "currency", currency: this.S?.attributes.currency || "EUR" }); } catch { return this.num(x, 2); } }
  col(id) { return (COL[id] || COL.other)[this.k ? 1 : 0]; }
  find(attr) {
    if (this.c.entity) return this._h.states[this.c.entity];
    if (!this._id || !this._h.states[this._id]) this._id = Object.keys(this._h.states).find((i) => i.startsWith("sensor.") && this._h.states[i].attributes.integration === "qui_consomme" && this._h.states[i].attributes[attr]);
    return this._h.states[this._id];
  }
}

class Usage extends Base {
  getCardSize() { return 12; }
  set hass(h) {
    const first = !this._h; this._h = h;
    const s = this.find("entities"), dark = !!h.themes?.darkMode;
    if (first) { this.attachShadow({ mode: "open" }); this.p = "day"; this.o = 0; this.shadowRoot.innerHTML = `<style>${BASE_CSS}.top{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}.nav{display:flex;align-items:center;gap:4px;font-weight:600}.nav span{min-width:140px;text-align:center}.nav button{width:40px;height:40px;border-radius:50%}.nav button[disabled]{opacity:.25;cursor:default}.main{display:grid;gap:24px;margin-top:16px;align-items:center}.do{position:relative;width:min(100%,300px);margin:0 auto}.do svg{display:block;width:100%}.do path{cursor:pointer}.c{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none;text-align:center}.c b{font-size:32px;line-height:1.15}.c small{color:var(--secondary-text-color);font-size:14px;max-width:150px}.r{display:grid;grid-template-columns:34px 1fr auto;gap:12px;align-items:center;width:100%;text-align:left;padding:8px 6px;border-radius:12px}.r:hover{background:var(--secondary-background-color)}.ic{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;color:#fff;--mdc-icon-size:20px}.bar{height:5px;border-radius:3px;background:var(--divider-color);margin-top:6px;overflow:hidden}.bar i{display:block;height:100%}.v{text-align:right;font-weight:600}.v small{display:block;font-weight:400;font-size:12px;color:var(--secondary-text-color)}h3{font-size:16px;font-weight:600;margin:24px 0 4px}.rd{font-size:13px;color:var(--secondary-text-color);min-height:20px}.ch{display:block;width:100%;height:170px;margin-top:8px}.ax{fill:var(--secondary-text-color);font-size:11px}.gr{stroke:var(--divider-color)}.live{display:flex;gap:2px;height:14px;border-radius:7px;overflow:hidden;margin:10px 0}.li{display:inline-block;font-size:13px;margin:0 16px 6px 0}@container (min-width:720px){.main{grid-template-columns:minmax(240px,330px) 1fr;gap:40px}}</style><ha-card><div id=a class=msg></div><div id=l></div></ha-card>`; }
    this.$ = (i) => this.shadowRoot.getElementById(i);
    if (!s) { this.$("a").textContent = this.t.miss; return; }
    const redraw = dark !== this.k; this.k = dark; const fresh = !this.S; this.S = s;
    if (fresh) { this.$("a").textContent = this.t.load; this.load(); } else if (redraw) this.draw();
    if (this._w !== s.attributes.watts) { this._w = s.attributes.watts; this.live(); }
  }
  connectedCallback() { this._t = setInterval(() => this._h && this.S && this.o === 0 && this.load(), 300000); }
  disconnectedCallback() { clearInterval(this._t); }
  range() {
    const a = new Date(); a.setHours(0, 0, 0, 0); let b;
    if (this.p === "day") { a.setDate(a.getDate() + this.o); b = new Date(a); b.setDate(b.getDate() + 1); }
    else if (this.p === "week") { a.setDate(a.getDate() - ((a.getDay() + 6) % 7) + 7 * this.o); b = new Date(a); b.setDate(b.getDate() + 7); }
    else { a.setDate(1); a.setMonth(a.getMonth() + this.o); b = new Date(a); b.setMonth(b.getMonth() + 1); }
    return [a, b];
  }
  title([a, b]) {
    const f = (d, o) => d.toLocaleDateString(this.lang, o);
    if (this.p === "day") return this.o === 0 ? this.t.today : this.o === -1 ? this.t.yesterday : f(a, { weekday: "short", day: "numeric", month: "long" });
    if (this.p === "month") return f(a, { month: "long", year: "numeric" });
    return f(a, { day: "numeric", month: "short" }) + " – " + f(new Date(b - 1), { day: "numeric", month: "short" });
  }
  async load() {
    const q = (this._q = (this._q || 0) + 1), r = this.range(), E = this.S.attributes.entities, ids = IDS.flatMap((i) => E[i] || []).filter(Boolean);
    const get = (s, e, period) => this._h.callWS({ type: "recorder/statistics_during_period", start_time: s.toISOString(), end_time: e.toISOString(), period, statistic_ids: ids, types: ["change"] });
    try {
      const S = await get(r[0], r[1], "hour");
      if (this.o === 0) {
        // the current hour only exists as five-minute statistics
        const h = new Date(); h.setMinutes(0, 0, 0);
        let end = 0; for (const k in S) for (const x of S[k]) end = Math.max(end, x.end);
        const M = await get(new Date(Math.max(r[0], end, h - 3600e3)), new Date(), "5minute");
        for (const k in M) S[k] = (S[k] || []).concat(M[k]);
      }
      if (q !== this._q) return;
      const n = this.p === "day" ? 24 : Math.round((r[1] - r[0]) / 864e5), D = { r, n };
      for (const i of IDS) {
        const z = (D[i] = { k: 0, e: 0, b: Array(n).fill(0) }), [en, co] = E[i] || [];
        for (const x of S[en] || []) {
          const t = new Date(x.start), c = Math.max(0, x.change || 0), d = new Date(t); d.setHours(0, 0, 0, 0);
          const j = this.p === "day" ? t.getHours() : Math.round((d - r[0]) / 864e5);
          if (j >= 0 && j < n) { z.b[j] += c; z.k += c; }
        }
        for (const x of S[co] || []) z.e += Math.max(0, x.change || 0);
      }
      this.D = D; this.err = null;
    } catch (e) { if (q !== this._q) return; this.err = e.message || "error"; }
    this.draw();
  }
  draw() {
    const a = this.$("a"), D = this.D, t = this.t, N = this.S.attributes.names; if (!D && !this.err) return;
    if (this.err) { a.className = "msg"; a.textContent = this.err; return; }
    a.className = "";
    const T = IDS.reduce((s, i) => s + D[i].k, 0), C = IDS.reduce((s, i) => s + D[i].e, 0);
    let h = `<div class=top><div class=seg>${["day", "week", "month"].map((p) => `<button data-p=${p} aria-pressed=${p === this.p}>${t[p]}</button>`).join("")}</div><div class=nav><button data-n=-1 aria-label="${t.prev}"><ha-icon icon="mdi:chevron-left"></ha-icon></button><span>${this.title(D.r)}</span><button data-n=1 aria-label="${t.next}"${this.o >= 0 ? " disabled" : ""}><ha-icon icon="mdi:chevron-right"></ha-icon></button></div></div>`;
    if (T < 0.001) h += `<div class=msg>${t.none}</div>`;
    else {
      const s = this.s && D[this.s].k > 0 ? this.s : null, pt = (r, x) => (150 + r * Math.sin(x)).toFixed(2) + " " + (150 - r * Math.cos(x)).toFixed(2);
      let g = 0, arcs = "";
      for (const i of IDS) {
        const f = D[i].k / T; if (f < 0.0005) continue;
        const m = f > 0.012 && f < 0.999 ? 0.009 : 0, x = g + m, y = g + Math.min(f, 0.9999) * 2 * Math.PI - m, L = y - x > Math.PI ? 1 : 0;
        arcs += `<path data-u=${i} fill="${this.col(i)}" opacity=${s && s !== i ? 0.3 : 1} d="M${pt(142, x)}A142 142 0 ${L} 1 ${pt(142, y)}L${pt(98, y)}A98 98 0 ${L} 0 ${pt(98, x)}Z"><title>${esc(N[i])} : ${this.kwh(D[i].k)}</title></path>`;
        g += f * 2 * Math.PI;
      }
      const rows = IDS.filter((i) => D[i].k > 0.0005).sort((x, y) => (x === "other") - (y === "other") || D[y].k - D[x].k), top = Math.max(...rows.map((i) => D[i].k)), cost = (e) => (C > 0.001 ? this.money(e) : "");
      h += `<div class=main><div class=do><svg viewBox="0 0 300 300" role=img>${arcs}</svg><div class=c>${s ? `<b>${this.num((D[s].k / T) * 100, 0)} %</b><small>${esc(N[s])}<br>${this.kwh(D[s].k)}</small>` : `<b>${this.num(T, 1)}</b><small>kWh<br>${cost(C)}</small>`}</div></div><div>${rows.map((i) => `<button class=r data-u=${i} aria-pressed=${s === i}><span class=ic style="background:${this.col(i)}"><ha-icon icon="${COL[i][2]}"></ha-icon></span><span>${esc(N[i])}<div class=bar><i style="width:${((D[i].k / top) * 100).toFixed(1)}%;background:${this.col(i)}"></i></div></span><span class=v>${D[i].k / T < 0.01 ? "< 1" : this.num((D[i].k / T) * 100, 0)} %<small>${this.kwh(D[i].k)}${C > 0.001 ? " · " + cost(D[i].e) : ""}</small></span></button>`).join("")}</div></div><h3>${this.p === "day" ? t.hours : t.days}</h3><div class=rd id=rd>${t.hint}</div>${this.bars(s)}`;
    }
    a.innerHTML = h;
    a.querySelectorAll("[data-p]").forEach((b) => (b.onclick = () => { this.p = b.dataset.p; this.o = 0; this.load(); }));
    a.querySelectorAll("[data-n]").forEach((b) => (b.onclick = () => { this.o = Math.min(0, this.o + +b.dataset.n); this.load(); }));
    a.querySelectorAll("[data-u]").forEach((b) => (b.onclick = () => { this.s = this.s === b.dataset.u ? null : b.dataset.u; this.draw(); }));
    a.querySelectorAll("[data-i]").forEach((b) => (b.onpointerenter = b.onclick = () => this.read(+b.dataset.i)));
  }
  bars(s) {
    const D = this.D, n = D.n, W = this.offsetWidth > 720 ? 1000 : 420, H = 170, l = 34, U = s ? [s] : IDS, tot = (i) => U.reduce((q, u) => q + D[u].b[i], 0);
    const mx = Math.max(0.1, ...Array.from({ length: n }, (_, i) => tot(i))), st = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50].find((p) => mx / p <= 3.2) || 100, top = Math.ceil(mx / st) * st, y = (v) => 8 + (H - 28) * (1 - v / top), w = (W - l) / n;
    let o = "";
    for (let v = 0; v <= top + 1e-9; v += st) o += `<line class=gr x1=${l} x2=${W} y1=${y(v)} y2=${y(v)} /><text class=ax x=${l - 6} y=${y(v) + 4} text-anchor=end>${this.num(v, st < 1 ? 1 : 0)}</text>`;
    for (let i = 0; i < n; i++) {
      const x = l + i * w, g = Math.min(w * 0.22, 8), d = new Date(D.r[0]); d.setDate(d.getDate() + i); let v = 0;
      for (const u of U) { const q = D[u].b[i]; if (q <= 0) continue; const h = y(v) - y(v + q); o += `<rect x=${x + g / 2} width=${w - g} y=${y(v + q)} height=${Math.max(0.5, h > 3 ? h - 1 : h)} fill="${this.col(u)}" />`; v += q; }
      if (i % (this.p === "day" ? 3 : this.p === "month" ? 5 : 1) === 0) o += `<text class=ax text-anchor=middle x=${x + w / 2} y=${H - 4}>${this.p === "day" ? i + " h" : this.p === "month" ? d.getDate() : d.toLocaleDateString(this.lang, { weekday: "short" })}</text>`;
      o += `<rect data-i=${i} x=${x} y=0 width=${w} height=${H} fill=transparent />`;
    }
    return `<svg class=ch viewBox="0 0 ${W} ${H}" preserveAspectRatio=none>${o}</svg>`;
  }
  read(i) {
    const D = this.D, N = this.S.attributes.names, d = new Date(D.r[0]); d.setDate(d.getDate() + i);
    const q = IDS.map((u) => [N[u], D[u].b[i]]).filter((x) => x[1] > 0.005).sort((x, y) => y[1] - x[1]), s = q.reduce((a, x) => a + x[1], 0);
    this.$("rd").textContent = (this.p === "day" ? `${i} h – ${i + 1} h` : d.toLocaleDateString(this.lang, { weekday: "long", day: "numeric", month: "long" })) + " : " + this.kwh(s) + (q.length ? " · " + q.slice(0, 4).map((x) => x[0] + " " + this.num(x[1], 2)).join(", ") : "");
  }
  live() {
    const W = this._w, N = this.S.attributes.names, o = IDS.filter((i) => W[i] >= 1).sort((a, b) => W[b] - W[a]);
    this.$("l").innerHTML = `<h3>${this.t.now} · ${this.num(+this.S.state || 0, 0)} W</h3><div class=live>${o.map((i) => `<i style="flex:${W[i]};background:${this.col(i)}"></i>`).join("")}</div>${o.map((i) => `<span class=li><i class=dot style="background:${this.col(i)}"></i>${esc(N[i])} ${this.num(W[i], 0)} W</span>`).join("")}`;
  }
}

class Draws extends Base {
  getCardSize() { return 10; }
  set hass(h) {
    const first = !this._h; this._h = h;
    if (first) { this.attachShadow({ mode: "open" }); this.f = "todo"; }
    const s = this.find("calls"), dark = !!h.themes?.darkMode, key = s && JSON.stringify([s.attributes.calls, s.attributes.learning, dark, this.lang]);
    if (!first && key === this._k) return;
    this._k = key; this.S = s; this.k = dark;
    if (this.shadowRoot.activeElement?.tagName === "SELECT") { this.wait = true; return; }
    this.draw();
  }
  draw() {
    const t = this.t, s = this.S;
    const css = `<style>${BASE_CSS}h2{font-size:20px;font-weight:650;margin:0 0 6px}h3{font-size:15px;font-weight:600;margin:20px 0 2px}p{margin:0 0 14px;color:var(--secondary-text-color);line-height:1.45;font-size:14px;max-width:70ch}.sc{display:flex;flex-wrap:wrap;gap:12px 32px;margin:4px 0 18px}.sc b{display:block;font-size:24px}.sc span{font-size:13px;color:var(--secondary-text-color)}.l{display:grid;gap:10px 14px;padding:14px 0;border-bottom:1px solid var(--divider-color);font-size:14px;align-items:center}.q b{font-size:16px;margin-right:10px}.q span,small{color:var(--secondary-text-color)}small{display:block;font-size:12px;margin-top:2px}select{font:inherit;font-size:16px;width:100%;box-sizing:border-box;padding:10px 12px;border-radius:12px;border:1px solid var(--divider-color);background:var(--secondary-background-color);color:var(--primary-text-color)}@container (min-width:680px){.l{grid-template-columns:1.1fr 1.4fr 1.1fr}.q b{display:block}select{font-size:14px}}</style>`;
    if (!s) { this.shadowRoot.innerHTML = css + `<ha-card><div class=msg>${t.miss}</div></ha-card>`; return; }
    const { calls, names, choices, learning: R } = s.attributes, todo = calls.filter((c) => !c.answer && !c.proof && c.conf < 0.72), done = calls.filter((c) => c.answer), V = { todo, done, all: calls }[this.f];
    let o = `<h2>${t.draws}</h2><p>${t.intro}</p><div class=sc>${R.accuracy !== null ? `<div><b>${R.accuracy} %</b><span>${t.right}, ${t.judged.replace("{n}", R.judged_on)}</span></div>` : ""}<div><b>${R.answers}</b><span>${t.ans}</span></div><div><b>${R.automatic}</b><span>${t.auto}</span></div></div><div class=seg>${[["todo", todo], ["done", done], ["all", calls]].map(([k, v]) => `<button data-f=${k} aria-pressed=${k === this.f}>${t[k]} (${v.length})</button>`).join("")}</div>`;
    if (!V.length) o += `<div class=msg>${t.empty}</div>`;
    let last = "";
    for (const c of V) {
      const d = new Date(c.id * 1000), j = d.toLocaleDateString(this.lang, { weekday: "long", day: "numeric", month: "long" });
      if (j !== last) { o += `<h3>${j[0].toUpperCase() + j.slice(1)}</h3>`; last = j; }
      const why = c.proof ? t.proof[c.proof] : c.conf ? `${t.guessed}, ${t.sure} ${Math.round(c.conf * 100)} %` : t.guessed;
      o += `<div class=l><div class=q><b>${d.toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit" })}</b><span>${this.num(c.w, 0)} W · ${c.min} min · ${this.kwh(c.wh / 1000)}</span></div><div><i class=dot style="background:${this.col(c.cat)}"></i>${esc(names[c.guess] && !c.answer ? names[c.guess] : names[c.cat])}<small>${esc(why)}</small></div><select data-id=${c.id} aria-label="${t.you}"><option value="" disabled${c.answer ? "" : " selected"}>${t.choose}</option>${choices.map((k) => `<option value="${esc(k)}"${k === c.answer ? " selected" : ""}>${esc(names[k])}</option>`).join("")}${c.answer ? `<option value="__clear">${t.clear}</option>` : ""}</select></div>`;
    }
    this.shadowRoot.innerHTML = css + `<ha-card>${o}</ha-card>`;
    this.shadowRoot.querySelectorAll("[data-f]").forEach((b) => (b.onclick = () => { this.f = b.dataset.f; this.draw(); }));
    this.shadowRoot.querySelectorAll("select").forEach((e) => {
      e.onchange = () => { const id = +e.dataset.id; e.value === "__clear" ? this._h.callService("qui_consomme", "clear_answer", { id }) : this._h.callService("qui_consomme", "answer", { id, appliance: e.value }); e.blur(); };
      e.onblur = () => { if (this.wait) { this.wait = false; setTimeout(() => this.draw(), 50); } };
    });
  }
}

for (const [n, k, name, description] of [["qui-consomme-card", Usage, "Qui Consomme", "Who uses the electricity: donut, hours, live"], ["qui-consomme-draws-card", Draws, "Qui Consomme: draws", "Every big draw, and the answers that train the algorithm"]]) {
  if (!customElements.get(n)) customElements.define(n, k);
  (window.customCards = window.customCards || []).push({ type: n, name, description });
}
