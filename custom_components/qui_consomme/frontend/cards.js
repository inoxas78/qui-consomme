/* Qui Consomme cards. No external dependency. */
const COL = { water_heating: ["#257de0", "#338ced", "mdi:water-boiler"], heating: ["#f47230", "#e76624", "mdi:heat-pump"], cooling: ["#00b894", "#00a888", "mdi:fridge"], lighting: ["#f2a600", "#d28e05", "mdi:lightbulb"], cooking: ["#ee7fac", "#e24d8b", "mdi:stove"], laundry: ["#008a17", "#0aac23", "mdi:washing-machine"], multimedia: ["#6a4ce2", "#9887ef", "mdi:television"], car: ["#ec4647", "#eb6263", "mdi:car-electric"], standby: ["#6f7b88", "#8894a1", "mdi:power-sleep"], other: ["#b9bec4", "#565c63", "mdi:dots-horizontal"] };
const IDS = Object.keys(COL);
const TXT = {
  fr: {
    run: "En ce moment", runw: "{w} W depuis {h}", runq: "Qu'est-ce qui tourne ?", runok: "C'est noté, je l'apprendrai à la fin de l'appel.", runno: "Aucun gros appel à identifier. Il apparaîtra ici dès qu'un appareil non mesuré dépassera 900 W environ.",
    net: { title: "Réseau du calcul", brain: "Cerveau", center: "Recentrer", all: "{n} sources lues, toutes répondent", mute: "sans réponse : {m} sur {n} sources", late: "{n} en retard", stop: "calcul arrêté", link: "à relier", nov: "muet", yes: "oui", no: "non", there: "présence", away: "personne", ago: "il y a {x}", change: "dernier changement", slow: "Parle environ {n} min après le compteur : l'application en tient compte.", hub: "Intégration Home Assistant par laquelle passent ces appareils.", bridge: "Passerelle : les appareils reliés ici passent par elle.", core: "Lit ses {n} sources toutes les 10 secondes et répartit la consommation par usage.", brand: "Marque", model: "Modèle", area: "Pièce", integ: "Intégration", via: "Passe par", linked: "Reliés ici", member: "Fait partie de ce groupe", phoneOn: "questions actives", phoneOff: "questions coupées", phone: "Reçoit une question quand un gros appel reste inexpliqué.", learn: "Apprentissage", learnt: "{n} réponses", learnd: "Vos réponses servent à reconnaître les prochains appels.", none: "Aucun téléphone", nonev: "à choisir", noned: "Aucune question ne peut partir : choisissez un téléphone dans Configurer.", legend: "Un point qui file : une mesure arrive. Trait épais : beaucoup de watts. Rouge : muet. Horloge : capteur lent.", total: "Énergie et prix",
      role: { house_power: "Consommation totale : la base de tout le calcul", grid_import_energy: "Compteur d'import : base des coûts", battery_power: "Charge et décharge de la batterie", price: "Prix du kWh", measured: "Mesure directe", ac_energy_meters: "Compteur d'énergie de la clim", climates: "Clim en marche ou non", kitchen_presence: "Quelqu'un en cuisine : confirme la cuisson", oven_temperature: "Température du four : confirme la cuisson", cold_water_flow: "Débit d'eau : reconnaît le lave-vaisselle" } },
    day: "Jour", week: "Semaine", month: "Mois", today: "Aujourd'hui", yesterday: "Hier", prev: "Période précédente", next: "Période suivante", none: "Aucune donnée pour cette période.", now: "En ce moment", hours: "Heure par heure", days: "Jour par jour", hint: "kWh, touchez une barre pour le détail", load: "Chargement…", miss: "Installez et configurez l'intégration Qui Consomme.", draws: "Appel par appel", intro: "Chaque gros appel de courant d'au moins 2 minutes. Votre réponse fait foi, corrige les totaux et entraîne l'algorithme.", todo: "À préciser", done: "Répondus", all: "Tous", guess: "Mon idée", you: "Vous", choose: "Choisir…", clear: "Effacer ma réponse", empty: "Rien à préciser.", right: "de bonnes réponses", ans: "réponses apprises", auto: "exemples appris seuls", sure: "sûr à", judged: "sur les {n} dernières, jugées avant d'apprendre",
    proof: { water: "reconnu à son remplissage d'eau", oven: "le four est chaud", kitchen: "quelqu'un en cuisine", climate: "les clims tournent, démarrage progressif", plug: "retard d'une prise mesurée", late: "relevé tardif d'un appareil mesuré" }, guessed: "d'après la forme de l'appel",
    detail: "Lecture du détail…", nodetail: "Détail indisponible pour cette période.", measured: "mesuré", estimated: "estimé", nohist: "mesuré, sans historique", nowW: "en ce moment", novalue: "sans valeur", fresh: "Nouveaux appareils", freshd: "Mesurés, mais pas encore suivis. Choisissez leur usage.", add: "Ajouter", skip: "Ignorer", pick: "Usage…", idle: "{n} autres à l'arrêt", idle1: "1 autre à l'arrêt", more: "Voir les {n} autres", running: "en cours", toname: "Gros appels à préciser", yours: "votre réponse", some: "dont {n} selon vous", one: "1 appel", many: "{n} appels",
    rest: { heating: "Chauffage non mesuré", water_heating: "Eau chaude non mesurée", cooking: "Cuisson non détaillée", laundry: "Lavage non détaillé", cooling: "Frigo et petits moteurs, non mesurés", multimedia: "Non mesuré", lighting: "Éclairage non mesuré", standby: "Fond jamais éteint : box, réseau, veilles…", car: "Non mesuré", other: "Non identifié" } },
  en: {
    run: "Right now", runw: "{w} W since {h}", runq: "What is running?", runok: "Noted, it will be learnt when the draw ends.", runno: "No big draw to name. It will show here as soon as an appliance that is not measured goes above 900 W or so.",
    net: { title: "Analysis network", brain: "Brain", center: "Center", all: "{n} sources read, all answering", mute: "no answer: {m} of {n} sources", late: "{n} late", stop: "analysis stopped", link: "to be linked", nov: "silent", yes: "yes", no: "no", there: "someone", away: "nobody", ago: "{x} ago", change: "last change", slow: "Speaks about {n} min after the meter: this is taken into account.", hub: "Home Assistant integration these devices go through.", bridge: "Gateway: the devices linked here go through it.", core: "Reads its {n} sources every 10 seconds and splits the consumption between uses.", brand: "Brand", model: "Model", area: "Area", integ: "Integration", via: "Goes through", linked: "Linked here", member: "Member of this group", phoneOn: "questions on", phoneOff: "questions off", phone: "Gets a question when a big draw stays unexplained.", learn: "Learning", learnt: "{n} answers", learnd: "Your answers help to recognise the next draws.", none: "No phone", nonev: "to be chosen", noned: "No question can be sent: choose a phone in Configure.", legend: "A moving dot: a reading comes in. Thick line: many watts. Red: silent. Clock: slow sensor.", total: "Energy and price",
      role: { house_power: "Total consumption: the base of everything", grid_import_energy: "Import meter: base of the costs", battery_power: "Battery charge and discharge", price: "Price per kWh", measured: "Direct measure", ac_energy_meters: "Air conditioner energy meter", climates: "Air conditioner running or not", kitchen_presence: "Someone in the kitchen: confirms cooking", oven_temperature: "Oven temperature: confirms cooking", cold_water_flow: "Water flow: recognises the dishwasher" } },
    day: "Day", week: "Week", month: "Month", today: "Today", yesterday: "Yesterday", prev: "Previous period", next: "Next period", none: "No data for this period.", now: "Right now", hours: "Hour by hour", days: "Day by day", hint: "kWh, touch a bar for details", load: "Loading…", miss: "Install and set up the Qui Consomme integration.", draws: "Draw by draw", intro: "Every big draw of at least 2 minutes. Your answer is final, corrects the totals and trains the algorithm.", todo: "To identify", done: "Answered", all: "All", guess: "My guess", you: "You", choose: "Choose…", clear: "Clear my answer", empty: "Nothing to identify.", right: "right guesses", ans: "answers learnt", auto: "examples learnt alone", sure: "sure at", judged: "over the last {n}, judged before learning",
    proof: { water: "recognised by its water filling", oven: "the oven is hot", kitchen: "someone in the kitchen", climate: "air conditioning running, smooth start", plug: "delay of a measured plug", late: "late reading of a measured appliance" }, guessed: "from the shape of the draw",
    detail: "Reading the details…", nodetail: "No details for this period.", measured: "measured", estimated: "estimated", nohist: "measured, no history", nowW: "right now", novalue: "no value", fresh: "New appliances", freshd: "Measured, but not followed yet. Choose their use.", add: "Add", skip: "Ignore", pick: "Use…", idle: "{n} others idle", idle1: "1 other idle", more: "Show {n} more", running: "running", toname: "Big draws to identify", yours: "your answer", some: "{n} from your answers", one: "1 draw", many: "{n} draws",
    rest: { heating: "Heating, not measured", water_heating: "Hot water, not measured", cooking: "Cooking, no details", laundry: "Laundry, no details", cooling: "Fridge and small motors, not measured", multimedia: "Not measured", lighting: "Lighting, not measured", standby: "Always on: router, network, standby…", car: "Not measured", other: "Unidentified" } },
};
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const BASE_CSS = `:host{display:block}ha-card{padding:20px;container-type:inline-size;font-variant-numeric:tabular-nums}button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;padding:0}button:focus-visible,select:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}.seg{display:inline-flex;flex-wrap:wrap;background:var(--secondary-background-color);border-radius:12px;padding:3px}.seg button{padding:7px 14px;border-radius:9px;color:var(--secondary-text-color);font-size:14px}.seg button[aria-pressed=true]{background:var(--card-background-color,#fff);color:var(--primary-text-color);font-weight:600;box-shadow:0 1px 3px rgba(0,0,0,.25)}.msg{padding:40px 0;text-align:center;color:var(--secondary-text-color)}.dot{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:8px}.fr{border:1px solid var(--divider-color);border-radius:16px;padding:14px 16px;margin-bottom:18px}.fr:empty{display:none}.fr h4{margin:0;font-size:15px;font-weight:650}.fr p{margin:2px 0 8px;font-size:13px;color:var(--secondary-text-color)}.fr .o{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 0;border-top:1px solid var(--divider-color);font-size:14px}.fr .o>span{flex:1 1 170px;overflow-wrap:anywhere}.fr .o small{display:block;font-size:12px;color:var(--secondary-text-color)}.fr select{font:inherit;font-size:16px;padding:7px 10px;border-radius:10px;border:1px solid var(--divider-color);background:var(--secondary-background-color);color:var(--primary-text-color)}.fr button{padding:8px 12px;border-radius:10px;font-size:14px;background:var(--secondary-background-color)}.fr .y{background:var(--primary-color);color:var(--text-primary-color,#fff)}.fr button[disabled]{opacity:.45;cursor:default}`;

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
  /* appliances set up lately, waiting for a use */
  fresh(box) {
    const A = this.S?.attributes, P = (this._h.user?.is_admin && A?.pending) || [], t = this.t, key = JSON.stringify([P, this.lang]);
    if (!box || key === this._fk) return; this._fk = key;
    box.innerHTML = !P.length ? "" : `<h4>${t.fresh}</h4><p>${t.freshd}</p>` + P.map((x) => { const s = this._h.states[x.e]; return `<div class=o data-f="${esc(x.e)}"><span>${esc(s?.attributes.friendly_name || x.e)}<small>${esc(s ? (isNaN(parseFloat(s.state)) ? s.state : this.num(parseFloat(s.state), Math.abs(s.state) < 100 ? 1 : 0)) + " " + (s.attributes.unit_of_measurement || "") : "")}</small></span><select aria-label="${t.pick}"><option value="">${t.pick}</option>${A.uses.map((u) => `<option value=${u}${u === x.use ? " selected" : ""}>${esc(A.names[u])}</option>`).join("")}</select><button class=y${x.use ? "" : " disabled"}>${t.add}</button><button class=no>${t.skip}</button></div>`; }).join("");
    box.querySelectorAll(".o").forEach((r) => {
      const entity_id = r.dataset.f, u = r.querySelector("select"), y = r.querySelector(".y"), go = (s, d) => { r.style.opacity = 0.4; Promise.resolve(this._h.callService("qui_consomme", s, d)).catch(() => (r.style.opacity = 1)); };
      u.onchange = () => (y.disabled = !u.value); y.onclick = () => go("add_sensor", { entity_id, use: u.value }); r.querySelector(".no").onclick = () => go("ignore_sensor", { entity_id });
    });
  }
}

class Usage extends Base {
  getCardSize() { return 12; }
  set hass(h) {
    const first = !this._h; this._h = h;
    const s = this.find("entities"), dark = !!h.themes?.darkMode;
    if (first) { this.attachShadow({ mode: "open" }); this.p = "day"; this.o = 0; this.shadowRoot.innerHTML = `<style>${BASE_CSS}.top{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}.nav{display:flex;align-items:center;gap:4px;font-weight:600}.nav span{min-width:140px;text-align:center}.nav button{width:40px;height:40px;border-radius:50%}.nav button[disabled]{opacity:.25;cursor:default}.main{display:grid;gap:24px;margin-top:16px;align-items:start}.do{position:relative;width:min(100%,300px);margin:0 auto}.do svg{display:block;width:100%}.do path{cursor:pointer}.c{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none;text-align:center}.c b{font-size:32px;line-height:1.15}.c small{color:var(--secondary-text-color);font-size:14px;max-width:150px}.r{display:grid;grid-template-columns:34px 1fr auto;gap:12px;align-items:center;width:100%;text-align:left;padding:8px 6px;border-radius:12px}.r:hover{background:var(--secondary-background-color)}.ic{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;color:#fff;--mdc-icon-size:20px}.bar{height:5px;border-radius:3px;background:var(--divider-color);margin-top:6px;overflow:hidden}.bar i{display:block;height:100%}.v{text-align:right;font-weight:600}.v small{display:block;font-weight:400;font-size:12px;color:var(--secondary-text-color)}h3{font-size:16px;font-weight:600;margin:24px 0 4px}.rd{font-size:13px;color:var(--secondary-text-color);min-height:20px}.ch{display:block;width:100%;height:170px;margin-top:8px}.ax{fill:var(--secondary-text-color);font-size:11px}.gr{stroke:var(--divider-color)}.live{display:flex;gap:2px;height:14px;border-radius:7px;overflow:hidden;margin:10px 0}.li,.dl{display:grid;grid-template-columns:1fr auto;gap:12px;width:100%;box-sizing:border-box;text-align:left;font-size:14px;padding:7px 8px;border-radius:8px}.li:hover,button.dl:hover{background:var(--secondary-background-color)}.li>span:last-child,.dl>span:last-child{text-align:right;white-space:nowrap}.li>span:last-child,.dl small{color:var(--secondary-text-color)}.dl small{display:block;font-size:12px}.dt{padding:0 0 10px 44px}.dv{padding:0 0 8px 10px}.two{max-width:560px}@container (min-width:720px){.main{grid-template-columns:minmax(240px,330px) 1fr;gap:40px}}</style><ha-card><div id=n class=fr></div><div id=a class=msg></div><div id=l class=two></div></ha-card>`; }
    this.$ = (i) => this.shadowRoot.getElementById(i);
    if (!s) { this.$("a").textContent = this.t.miss; return; }
    const redraw = dark !== this.k; this.k = dark; const fresh = !this.S; this.S = s; this.fresh(this.$("n"));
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
      const n = this.p === "day" ? 24 : Math.round((r[1] - r[0]) / 864e5), D = { r, n, from: +r[1] };
      for (const i of IDS) {
        const z = (D[i] = { k: 0, e: 0, b: Array(n).fill(0) }), [en, co] = E[i] || [];
        for (const x of S[en] || []) {
          if (x.change > 0) D.from = Math.min(D.from, x.start); // nothing was sorted before the installation
          const t = new Date(x.start), c = Math.max(0, x.change || 0), d = new Date(t); d.setHours(0, 0, 0, 0);
          const j = this.p === "day" ? t.getHours() : Math.round((d - r[0]) / 864e5);
          if (j >= 0 && j < n) { z.b[j] += c; z.k += c; }
        }
        for (const x of S[co] || []) z.e += Math.max(0, x.change || 0);
      }
      this.D = D; this.err = null; this.C = {};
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
      h += `<div class=main><div class=do><svg viewBox="0 0 300 300" role=img>${arcs}</svg><div class=c>${s ? `<b>${this.num((D[s].k / T) * 100, 0)} %</b><small>${esc(N[s])}<br>${this.kwh(D[s].k)}</small>` : `<b>${this.num(T, 1)}</b><small>kWh<br>${cost(C)}</small>`}</div></div><div>${rows.map((i) => `<button class=r data-u=${i} aria-pressed=${s === i}><span class=ic style="background:${this.col(i)}"><ha-icon icon="${COL[i][2]}"></ha-icon></span><span>${esc(N[i])}<div class=bar><i style="width:${((D[i].k / top) * 100).toFixed(1)}%;background:${this.col(i)}"></i></div></span><span class=v>${D[i].k / T < 0.01 ? "< 1" : this.num((D[i].k / T) * 100, 0)} %<small>${this.kwh(D[i].k)}${C > 0.001 ? " · " + cost(D[i].e) : ""}</small></span></button>${s === i ? `<div class=dt id=dt>${this.seen?.[0] === this.key(i) ? this.seen[1] : `<div class=rd>${t.detail}</div>`}</div>` : ""}`).join("")}</div></div><h3>${this.p === "day" ? t.hours : t.days}</h3><div class=rd id=rd>${t.hint}</div>${this.bars(s)}`;
    }
    a.innerHTML = h;
    a.querySelectorAll("[data-p]").forEach((b) => (b.onclick = () => { this.p = b.dataset.p; this.o = 0; this.load(); }));
    a.querySelectorAll("[data-n]").forEach((b) => (b.onclick = () => { this.o = Math.min(0, this.o + +b.dataset.n); this.load(); }));
    a.querySelectorAll("[data-u]").forEach((b) => (b.onclick = () => { this.s = this.s === b.dataset.u ? null : b.dataset.u; this.draw(); }));
    a.querySelectorAll("[data-i]").forEach((b) => (b.onpointerenter = b.onclick = () => this.read(+b.dataset.i)));
    if (this.$("dt")) this.open(this.s);
  }
  key(i) { return [i, this.p, this.o].join("|"); }
  watt(e) {
    const s = this._h.states[e], x = s ? parseFloat(s.state) : NaN;
    return isNaN(x) ? 0 : Math.max(0, x) * ({ kW: 1000, MW: 1e6 }[s.attributes.unit_of_measurement] || 1);
  }
  label(e) {
    const n = this._h.states[e]?.attributes.friendly_name || e;
    return n.replace(/\s+(power|puissance|energy|énergie)$/i, "") || n;
  }
  liveOf(i) {
    const L = (this.S.attributes.sources?.[i] || []).map((e) => ({ n: this.label(e), e, w: this.watt(e), m: isNaN(parseFloat(this._h.states[e]?.state)) ? this.t.novalue : this.t.measured })).filter((x) => x.w >= 0.5 || x.m === this.t.novalue);
    const r = (this._w?.[i] || 0) - L.reduce((s, x) => s + x.w, 0);
    if (r > 5) L.push({ n: ["cooking", "laundry"].includes(i) ? `${this.S.attributes.names[i]}, ${this.t.running}` : this.t.rest[i], w: r, m: this.t.estimated });
    return L.sort((a, b) => b.w - a.w);
  }
  idle(i) {
    const n = (this.S.attributes.sources?.[i] || []).filter((e) => this.watt(e) < 0.5 && !isNaN(parseFloat(this._h.states[e]?.state))).length;
    return n ? `<div class=dl><span><small>${n > 1 ? this.t.idle.replace("{n}", n) : this.t.idle1}</small></span><span></span></div>` : "";
  }
  async detail(i) {
    const t = this.t, [a0, b] = this.range(), a = new Date(Math.max(a0, this.D.from)), now = Date.now(), L = [], A = this.S.attributes;
    const E = A.sources?.[i] || [], M = i === "heating" ? A.meters || [] : [];
    // five-minute statistics are kept for about ten days
    const period = this.p === "day" && now - a < 9 * 864e5 ? "5minute" : "hour";
    const get = (ids, type) => this._h.callWS({ type: "recorder/statistics_during_period", start_time: a.toISOString(), end_time: new Date(Math.min(b, now)).toISOString(), period, statistic_ids: ids, types: [type], units: { power: "W", energy: "kWh" } });
    if (E.length && a < Math.min(b, now)) {
      const q = await get(E, "mean");
      for (const e of E) q[e]?.length ? L.push({ n: this.label(e), e, m: t.measured, k: q[e].reduce((s, x) => s + (Math.max(0, x.mean || 0) * (Math.min(x.end, now) - x.start)) / 3.6e9, 0) }) : L.push({ n: this.label(e), e, m: t.nohist });
    }
    if (M.length && a < Math.min(b, now)) {
      const q = await get(M, "change");
      for (const e of M) L.push({ n: this.label(e), e, m: t.measured, k: (q[e] || []).reduce((s, x) => s + Math.max(0, x.change || 0), 0) });
    }
    const c = Object.values(this._h.states).find((s) => s.attributes.integration === "qui_consomme" && s.attributes.calls)?.attributes, G = {};
    for (const x of c?.calls || []) {
      if (x.cat !== i || x.id * 1000 < a || x.id * 1000 >= b) continue;
      const mine = x.answer && x.answer !== "unknown", n = c.names[mine ? x.answer : x.guess && (x.proof || x.conf >= 0.6) ? x.guess : ""] || t.toname;
      const z = (G[n] = G[n] || { n, k: 0, nb: 0, mine: 0, x: 1 });
      z.k += x.wh / 1000; z.nb++; if (mine) z.mine++;
    }
    for (const z of Object.values(G)) { z.m = (z.nb > 1 ? t.many.replace("{n}", z.nb) : t.one) + ", " + (z.mine === z.nb ? t.yours : z.mine ? t.some.replace("{n}", z.mine) : t.estimated); L.push(z); }
    // never more than the total shown: what is guessed gives way first
    const T = this.D[i].k, sum = (f) => L.filter(f).reduce((s, x) => s + (x.k || 0), 0), me = sum((x) => !x.x), es = sum((x) => x.x);
    const fm = me > T ? T / me : 1, fe = es > T - me * fm ? Math.max(0, T - me * fm) / es : 1;
    for (const x of L) if (x.k) x.k *= x.x ? fe : fm;
    const r = T - sum(() => true);
    // these uses hold nothing but measured sensors: a single one without history owns what is left
    const N = L.filter((x) => x.e && x.k === undefined);
    if (N.length === 1 && r > 0 && ["multimedia", "car", "lighting", "water_heating"].includes(i)) { N[0].k = r; N[0].m = t.measured; return L; }
    if (r > Math.max(0.01, T * 0.01)) L.push({ n: t.rest[i], k: r, m: t.estimated });
    return L;
  }
  async open(i) {
    const k = this.key(i), C = (this.C = this.C || {});
    try { C[k] = C[k] || (await this.detail(i)); } catch { C[k] = null; }
    const z = this.$("dt"); if (!z || this.s !== i || k !== this.key(i)) return;
    if (!C[k]) { z.innerHTML = `<div class=rd>${this.t.nodetail}</div>`; return; }
    const L = C[k].map((x) => ({ ...x }));
    if (this.o === 0) for (const v of this.liveOf(i)) { const x = L.find((q) => (v.e ? q.e === v.e : q.n === v.n)); if (x) x.w = v.w; else L.push(v); }
    const V = L.filter((x) => x.k >= 0.005 || x.w >= 1 || (x.e && x.k === undefined)).sort((x, y) => (y.k || 0) - (x.k || 0) || (y.w || 0) - (x.w || 0));
    const P = this.full === k || V.length < 10 ? V : V.slice(0, 8), R = V.slice(P.length);
    const o = P.map((x) => this.line(x)).join("") + (R.length ? `<button class=dl data-more=1><span>${this.t.more.replace("{n}", R.length)}</span><span>${this.kwh(R.reduce((s, x) => s + (x.k || 0), 0))}</span></button>` : "");
    this.seen = [k, o]; z.innerHTML = o; this.links(z);
    const m = z.querySelector("[data-more]"); if (m) m.onclick = () => { this.full = k; this.open(i); };
  }
  line(x) {
    const g = x.e ? "button" : "div", w = x.w >= 0.5 ? this.num(x.w, x.w < 10 ? 1 : 0) + " W" : x.k === undefined && x.m === this.t.novalue ? "–" : "";
    return `<${g} class=dl${x.e ? ` data-e="${esc(x.e)}"` : ""}><span>${esc(x.n)}<small>${esc(x.m)}</small></span><span>${x.k === undefined ? w : this.kwh(x.k) + (w ? `<small>${w} ${this.t.nowW}</small>` : "")}</span></${g}>`;
  }
  links(z) { z.querySelectorAll("[data-e]").forEach((b) => (b.onclick = () => this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: b.dataset.e } })))); }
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
    this.$("l").innerHTML = `<h3>${this.t.now} · ${isNaN(+this.S.state) ? "–" : this.num(+this.S.state, 0)} W</h3><div class=live>${o.map((i) => `<i style="flex:${W[i]};background:${this.col(i)}"></i>`).join("")}</div>${o.map((i) => `<button class=li data-l=${i} aria-expanded=${this.sl === i}><span><i class=dot style="background:${this.col(i)}"></i>${esc(N[i])}</span><span>${this.num(W[i], 0)} W</span></button>${this.sl === i ? `<div class=dv>${this.liveOf(i).map((x) => this.line(x)).join("")}${this.idle(i)}</div>` : ""}`).join("")}`;
    this.links(this.$("l"));
    this.$("l").querySelectorAll("[data-l]").forEach((b) => (b.onclick = () => { this.sl = this.sl === b.dataset.l ? null : b.dataset.l; this.live(); }));
  }
}

class Draws extends Base {
  getCardSize() { return 10; }
  set hass(h) {
    const first = !this._h; this._h = h;
    if (first) { this.attachShadow({ mode: "open" }); this.f = "todo"; }
    const s = this.find("calls"), dark = !!h.themes?.darkMode, key = s && JSON.stringify([s.attributes.calls, s.attributes.current, s.attributes.learning, dark, this.lang]);
    if (!first && key === this._k) return;
    this._k = key; this.S = s; this.k = dark;
    if (this.shadowRoot.activeElement?.tagName === "SELECT") { this.wait = true; return; }
    this.draw();
  }
  draw() {
    const t = this.t, s = this.S;
    const css = `<style>${BASE_CSS}h2{font-size:20px;font-weight:650;margin:0 0 6px}h3{font-size:15px;font-weight:600;margin:20px 0 2px}p{margin:0 0 14px;color:var(--secondary-text-color);line-height:1.45;font-size:14px;max-width:70ch}.run{border:1px solid var(--divider-color);border-radius:14px;padding:12px 16px;margin:0 0 18px}.run.on{border:2px solid var(--primary-color)}.run h3{margin:0}.run p{margin:4px 0 0}.run .l{border:0;padding:8px 0 2px}.sc{display:flex;flex-wrap:wrap;gap:12px 32px;margin:4px 0 18px}.sc b{display:block;font-size:24px}.sc span{font-size:13px;color:var(--secondary-text-color)}.l{display:grid;gap:10px 14px;padding:14px 0;border-bottom:1px solid var(--divider-color);font-size:14px;align-items:center}.q b{font-size:16px;margin-right:10px}.q span,small{color:var(--secondary-text-color)}small{display:block;font-size:12px;margin-top:2px}select{font:inherit;font-size:16px;width:100%;box-sizing:border-box;padding:10px 12px;border-radius:12px;border:1px solid var(--divider-color);background:var(--secondary-background-color);color:var(--primary-text-color)}@container (min-width:680px){.l{grid-template-columns:1.1fr 1.4fr 1.1fr}.q b{display:block}select{font-size:14px}}</style>`;
    if (!s) { this.shadowRoot.innerHTML = css + `<ha-card><div class=msg>${t.miss}</div></ha-card>`; return; }
    const { calls, names, choices, learning: R } = s.attributes, todo = calls.filter((c) => !c.answer && !c.proof && c.conf < 0.72), done = calls.filter((c) => c.answer), V = { todo, done, all: calls }[this.f];
    let o = `<h2>${t.draws}</h2><p>${t.intro}</p><div class=sc>${R.accuracy !== null ? `<div><b>${R.accuracy} %</b><span>${t.right}, ${t.judged.replace("{n}", R.judged_on)}</span></div>` : ""}<div><b>${R.answers}</b><span>${t.ans}</span></div><div><b>${R.automatic}</b><span>${t.auto}</span></div></div><div class=seg>${[["todo", todo], ["done", done], ["all", calls]].map(([k, v]) => `<button data-f=${k} aria-pressed=${k === this.f}>${t[k]} (${v.length})</button>`).join("")}</div>`;
    // the draw going on: name it without waiting for the question
    const N = s.attributes.current, pick = (c) => `<select data-id=${c.id} aria-label="${t.you}"><option value="" disabled${c.answer ? "" : " selected"}>${t.choose}</option>${choices.map((k) => `<option value="${esc(k)}"${k === c.answer ? " selected" : ""}>${esc(names[k])}</option>`).join("")}${c.answer ? `<option value="__clear">${t.clear}</option>` : ""}</select>`;
    o = o.replace("<div class=sc>", `<div class="run${N ? " on" : ""}"><h3>${t.run}</h3>${N ? `<div class=l><div class=q><b>${t.runw.replace("{w}", this.num(N.w, 0)).replace("{h}", new Date(N.id * 1000).toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit" }))}</b></div><div><i class=dot style="background:${this.col(N.cat)}"></i>${esc(N.answer ? names[N.answer] : names[N.guess] || names[N.cat])}<small>${N.answer ? t.runok : t.runq}</small></div>${pick(N)}</div>` : `<p>${t.runno}</p>`}</div><div class=sc>`);
    if (!V.length) o += `<div class=msg>${t.empty}</div>`;
    let last = "";
    for (const c of V) {
      const d = new Date(c.id * 1000), j = d.toLocaleDateString(this.lang, { weekday: "long", day: "numeric", month: "long" });
      if (j !== last) { o += `<h3>${j[0].toUpperCase() + j.slice(1)}</h3>`; last = j; }
      const why = c.proof ? t.proof[c.proof] : c.conf ? `${t.guessed}, ${t.sure} ${Math.round(c.conf * 100)} %` : t.guessed;
      o += `<div class=l><div class=q><b>${d.toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit" })}</b><span>${this.num(c.w, 0)} W · ${c.min} min · ${this.kwh(c.wh / 1000)}</span></div><div><i class=dot style="background:${this.col(c.cat)}"></i>${esc(names[c.guess] && !c.answer ? names[c.guess] : names[c.cat])}<small>${esc(why)}</small></div>${pick(c)}</div>`;
    }
    this.shadowRoot.innerHTML = css + `<ha-card>${o}</ha-card>`;
    this.shadowRoot.querySelectorAll("[data-f]").forEach((b) => (b.onclick = () => { this.f = b.dataset.f; this.draw(); }));
    this.shadowRoot.querySelectorAll("select").forEach((e) => {
      e.onchange = () => { const id = +e.dataset.id; e.value === "__clear" ? this._h.callService("qui_consomme", "clear_answer", { id }) : this._h.callService("qui_consomme", "answer", { id, appliance: e.value }); e.blur(); };
      e.onblur = () => { if (this.wait) { this.wait = false; setTimeout(() => this.draw(), 50); } };
    });
  }
}

const NET_ICON = { house_power: "mdi:home-lightning-bolt", grid_import_energy: "mdi:transmission-tower", battery_power: "mdi:home-battery", price: "mdi:cash-clock", ac_energy_meters: "mdi:air-conditioner", climates: "mdi:air-conditioner", kitchen_presence: "mdi:motion-sensor", oven_temperature: "mdi:stove", cold_water_flow: "mdi:water-pump" };
const NET_CSS = `ha-card{padding:0;overflow:hidden;display:flex;flex-direction:column;height:var(--qc-height,calc(100vh - 90px));height:var(--qc-height,calc(100dvh - 90px));min-height:440px}.t{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between;padding:16px 18px 10px}h2{font-size:18px;font-weight:650;margin:0}.t p{margin:2px 0 0;font-size:13px;color:var(--secondary-text-color)}.t button{font-size:13px;background:var(--secondary-background-color);border-radius:10px;padding:8px 12px}.z{position:relative;flex:1;overflow:hidden;touch-action:none;cursor:grab;user-select:none;-webkit-user-select:none}.m{position:absolute;left:0;top:0;transform-origin:0 0;width:0;height:0}.m svg{position:absolute;overflow:visible;width:1px;height:1px;pointer-events:none}.n{position:absolute;width:0;height:0;cursor:pointer}.n i{position:absolute;box-sizing:border-box;border-radius:50%;display:grid;place-items:center;background:var(--card-background-color,#fff);border:2px solid var(--c);color:var(--c);transform:translate(-50%,-50%);transition:box-shadow .3s}.n.c i{background:var(--primary-color);border-color:var(--primary-color);color:#fff}.n.p i{background:var(--c);color:var(--card-background-color,#fff)}.n.x i{border:2px dashed var(--error-color,#db4437);color:var(--error-color,#db4437)}.n.f i{box-shadow:0 0 0 5px color-mix(in srgb,var(--c) 30%,transparent)}.n u{position:absolute;display:none;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--warning-color,#ffa600);color:#000;--mdc-icon-size:13px;text-decoration:none}.n.w u{display:grid}.n span{position:absolute;transform:translate(-50%,0);text-align:center;font-size:calc(12px * var(--f,1));line-height:1.25;width:max-content;max-width:calc(118px * max(1,var(--f,1)));color:var(--primary-text-color);text-shadow:0 0 3px var(--card-background-color,#fff),0 0 3px var(--card-background-color,#fff)}.n small{display:block;font-size:.9em;color:var(--secondary-text-color);font-variant-numeric:tabular-nums}.n.s,.n:hover{z-index:3}.sel .n:not(.v){opacity:.22}.sel line:not(.v){opacity:.08}line{stroke-linecap:round;transition:opacity .2s}.i{position:absolute;right:14px;bottom:14px;width:min(300px,calc(100% - 28px));box-sizing:border-box;background:var(--card-background-color,#fff);border:1px solid var(--divider-color);border-radius:16px;padding:14px 16px;box-shadow:0 6px 24px rgba(0,0,0,.28);font-size:13px;line-height:1.45;max-height:75%;overflow:auto;cursor:default;touch-action:auto}.i[hidden]{display:none}.i h3{margin:0 28px 6px 0;font-size:16px;font-weight:650}.i p{margin:0 0 8px;color:var(--secondary-text-color)}.i dl{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;margin:0}.i dt{color:var(--secondary-text-color)}.i dd{margin:0;text-align:right;overflow-wrap:anywhere}.i .k{position:absolute;right:8px;top:8px;width:34px;height:34px}.i .e{display:grid;grid-template-columns:1fr auto;gap:2px 12px;width:100%;text-align:left;border-top:1px solid var(--divider-color);padding:8px 0}.i .e small{grid-column:1/-1;color:var(--secondary-text-color);overflow-wrap:anywhere}.fr{margin:0 18px 10px;max-height:34%;overflow:auto;flex:none}.g{display:flex;flex-wrap:wrap;gap:4px 14px;padding:8px 18px 14px;font-size:12px;color:var(--secondary-text-color)}`;

/* Draws what the analysis really reads (attribute "inputs"), linked as the device registry says. */
class Network extends Base {
  getCardSize() { return 14; }
  getGridOptions() { return { columns: "full" }; }
  set hass(h) {
    const first = !this._h; this._h = h;
    if (first) {
      this.attachShadow({ mode: "open" }).innerHTML = `<style>${BASE_CSS}${NET_CSS}</style><ha-card><div class=t><div><h2></h2><p id=r></p></div><button id=rc></button></div><div id=n class=fr></div><div class=z id=z><div class=m id=m><svg><g id=s></g><g id=q></g></svg><div id=d></div></div><div class=i id=i hidden></div></div><div class=g id=g></div></ha-card>`;
      this.$ = (i) => this.shadowRoot.getElementById(i); this.V = { x: 0, y: 0, k: 1 }; this.controls();
      this.shadowRoot.querySelector("h2").textContent = this.t.net.title; this.$("rc").textContent = this.t.net.center;
    }
    const s = this.find("inputs"), k = !!h.themes?.darkMode;
    if (!s) { this.$("r").textContent = this.t.miss; return; }
    this.S = s; this.fresh(this.$("n")); const A = s.attributes, sig = JSON.stringify([A.inputs, A.pending, A.slow, A.phones, A.asking, A.answers, k, Object.keys(h.entities || {}).length]);
    if (sig !== this.sig) { this.sig = sig; this.k = k; this.build(); }
    for (const e in this.E) { const a = this.E[e].s, b = h.states[e]; if (a !== b) { this.E[e].s = b; if (a && b && a.last_updated !== b.last_updated) this.pulse(e); this.value(this.E[e].n); } }
    this.head();
  }
  connectedCallback() {
    this._t = setInterval(() => this.S && this.head(), 5000); this._o = new ResizeObserver(() => this.size());
    setTimeout(() => this.$ && this.isConnected && this._o.observe(this.$("z")), 0);
  }
  disconnectedCallback() { clearInterval(this._t); this._o?.disconnect(); cancelAnimationFrame(this._a); this._a = 0; }
  size() {
    const z = this.$("z"), W = z.clientWidth, H = z.clientHeight; if (!this.N || !W || !H) return;
    // first known size, or a rotated screen: lay everything out again
    if (!this.q || Math.abs(Math.log(W / H / this.q)) > 0.3) { this.q = W / H; this.moved = false; for (const n of this.N.values()) n.x = n.y = undefined; this.arrange(); this.paint(); } else if (!this.moved) this.fit();
  }
  tint(u) { return COL[u] ? this.col(u) : u === "total" ? (this.k ? "#22b8dc" : "#0284a8") : this.k ? "#aab4c0" : "#5b6470"; }
  mute(e) { const s = this._h.states[e]; return !s || s.state === "unavailable" || s.state === "unknown"; }
  text(e) {
    const s = this._h.states[e], t = this.t.net; if (this.mute(e)) return t.nov;
    if (e.startsWith("binary_sensor.")) return ["motion", "occupancy", "presence"].includes(s.attributes.device_class) ? (s.state === "on" ? t.there : t.away) : s.state === "on" ? t.yes : t.no;
    const x = parseFloat(s.state), u = s.attributes.unit_of_measurement;
    return isNaN(x) ? this._h.formatEntityState?.(s) || s.state : x.toLocaleString(this.lang, { maximumFractionDigits: Math.abs(x) >= 100 ? 0 : 2 }) + (u ? " " + u : "");
  }
  age(e) {
    const s = this._h.states[e]; if (!s) return "";
    const d = Math.max(0, (Date.now() - new Date(s.last_updated)) / 1000);
    return this.t.net.ago.replace("{x}", d < 60 ? Math.round(d) + " s" : d < 3600 ? Math.round(d / 60) + " min" : d < 86400 ? Math.round(d / 3600) + " h" : Math.round(d / 86400) + (this.t === TXT.fr ? " j" : " d"));
  }
  hub(p) { return this._h.localize?.(`component.${p}.title`) || p.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase()); }
  build() {
    const h = this._h, A = this.S.attributes, t = this.t.net, N = new Map(), L = new Map(); this.E = {};
    const node = (id, o) => { if (!N.has(id)) N.set(id, { id, e: [], ...o }); return N.get(id); };
    const link = (a, b, u, o) => { const k = a + ">" + b; if (!L.has(k)) L.set(k, { a, b, u, ...o }); };
    const router = (v) => node("d:" + v.id, { n: v.name_by_user || v.name, t: "p", u: "hub", ic: "mdi:router-wireless", r: 25, dev: v });
    node("C", { n: t.brain, t: "c", u: "total", ic: "mdi:brain", r: 40 });
    const put = (e, x, small) => {
      const g = h.entities?.[e], d = g && h.devices?.[g.device_id], pf = g?.platform, s = h.states[e], v = d?.via_device_id && h.devices[d.via_device_id];
      const id = d ? "d:" + d.id : "e:" + e, calc = !d && ["template", "group", "min_max", undefined].includes(pf);
      const n = node(id, { n: d ? d.name_by_user || d.name || e : s?.attributes.friendly_name || e, t: "a", u: x.u, ic: NET_ICON[x.k] || COL[x.u]?.[2] || "mdi:chip", r: small ? 15 : 21, dev: d, pf });
      if (n.e.some((q) => q.e === e)) return id;
      n.e.push({ e, k: x.k, u: x.u, r: x.r || t.role[x.k] });
      let up = null;
      if (v) up = router(v).id; else if (!calc) up = node("i:" + pf, { n: this.hub(pf), t: "p", u: "hub", ic: "mdi:lan", r: 25 }).id;
      this.E[e] = { n: id, s, ch: [id, ...(up ? [up] : []), "C"] };
      if (small) return id;
      if (up) { link(id, up, x.u); link(up, "C", "hub"); } else link(id, "C", x.u);
      return id;
    };
    for (const x of A.inputs) put(x.e, x);
    // a sum of sensors: show what it is made of
    for (const x of A.inputs) {
      const m = h.states[x.e]?.attributes.entity_id; if (!Array.isArray(m)) continue;
      for (const e of m.slice(0, 40)) { const known = !!this.E[e], id = known ? this.E[e].n : put(e, { ...x, k: "", r: t.member }, true); if (id !== this.E[x.e].n) link(id, this.E[x.e].n, x.u); if (!known) this.E[e].ch = [id, ...this.E[x.e].ch]; }
    }
    for (const id of [...N.keys()]) if (id.startsWith("i:")) {
      // a gateway with a single device, or none, adds nothing
      const f = [...L].filter(([, l]) => l.b === id); if (f.length > 1) continue;
      L.delete(id + ">C"); N.delete(id);
      if (f.length) { L.delete(f[0][0]); link(f[0][1].a, "C", f[0][1].u); }
      for (const e in this.E) this.E[e].ch = this.E[e].ch.filter((q) => q !== id);
    }
    for (const x of A.pending || []) { const s = h.states[x.e]; node("N:" + x.e, { n: s?.attributes.friendly_name || x.e, t: "o", u: "hub", ic: "mdi:link-variant-plus", r: 17, v: t.link, d: this.t.freshd }); link("N:" + x.e, "C", "hub", { s: 1 }); }
    if (!A.phones.length) { node("S:none", { n: t.none, t: "o", u: "hub", ic: "mdi:cellphone-off", r: 21, v: t.nonev, d: t.noned }); link("C", "S:none", "hub", { s: 1 }); }
    for (const p of A.phones) { node("S:" + p, { n: p.replace(/^mobile_app_/, "").replace(/_/g, " "), t: "o", u: "hub", ic: "mdi:cellphone-message", r: 21, v: A.asking ? t.phoneOn : t.phoneOff, d: t.phone, ko: !h.services?.notify?.[p] }); link("C", "S:" + p, "hub", { s: 1 }); }
    node("S", { n: t.learn, t: "o", u: "hub", ic: "mdi:school", r: 21, v: t.learnt.replace("{n}", A.answers), d: t.learnd }); link("S", "C", "hub", { s: 1 });
    const old = this.N; this.N = N; this.L = [...L.values()];
    if (old) for (const n of N.values()) { const v = old.get(n.id); if (v) { n.x = v.x; n.y = v.y; } }
    this.arrange(); this.paint();
  }
  // not "layout": Home Assistant writes a property of that name on every card
  arrange() {
    const N = this.N, kids = {}; for (const l of this.L) (kids[l.b] = kids[l.b] || []).push(l.a);
    const c = N.get("C"), fresh = c.x === undefined; c.x = c.y = 0;
    const ring = [...new Set((kids.C || []).concat(this.L.filter((l) => l.a === "C").map((l) => l.b)))].map((i) => N.get(i)).sort((a, b) => (a.id < b.id ? -1 : 1));
    const size = (n) => 1.2 + Math.sqrt((kids[n.id] || []).length) * 1.1, all = ring.reduce((s, n) => s + size(n), 0); let a = -Math.PI / 2;
    for (const n of ring) { const w = (size(n) / all) * 2 * Math.PI; n.an = a + w / 2; if (n.x === undefined) { n.x = Math.cos(n.an) * 230; n.y = Math.sin(n.an) * 190; } a += w; }
    const spread = (n) => { const f = (kids[n.id] || []).map((i) => N.get(i)).filter((q) => q.x === undefined); f.forEach((q, i) => { q.an = (n.an || 0) + (f.length > 1 ? (i / (f.length - 1) - 0.5) * Math.min(2.6, 0.35 * f.length) : 0); q.x = n.x + Math.cos(q.an) * 120; q.y = n.y + Math.sin(q.an) * 120; }); f.forEach(spread); };
    ring.forEach(spread); let j = 0; for (const n of N.values()) if (n.x === undefined) { n.x = 300 * Math.cos(++j); n.y = 300 * Math.sin(j); }
    for (let i = 0, t = fresh ? 1 : 0.4; i < 600; i++, t *= 0.992) this.step(t);
  }
  step(t) {
    const V = [...this.N.values()], z = this.$("z"), q = (z.clientWidth || 2) / (z.clientHeight || 1), sx = Math.max(1, Math.min(2, q)), sy = Math.max(1, Math.min(1.7, 1 / q)), m = (v, k) => Math.max(-k, Math.min(k, v));
    for (const n of V) { n.fx = (-n.x / sx) * 0.006; n.fy = (-n.y / sy) * 0.006; n.gx = n.gy = 0; }
    for (let i = 0; i < V.length; i++) for (let j = i + 1; j < V.length; j++) {
      const a = V[i], b = V[j]; let dx = (a.x - b.x) / sx, dy = (a.y - b.y) / sy; const d2 = Math.max(60, dx * dx + dy * dy);
      if (d2 < 200000) { const f = 7800 / d2, d = Math.sqrt(d2); dx /= d; dy /= d; a.fx += dx * f; a.fy += dy * f; b.fx -= dx * f; b.fy -= dy * f; }
      // room for the name, written under each circle
      const big = a.id === "C" || b.id === "C" ? 24 : 0, ox = 122 + big - Math.abs(a.x - b.x), oy = 88 + big - Math.abs(a.y - b.y);
      if (ox > 0 && oy > 0) { if (ox < oy) { const s = (a.x < b.x ? -1 : 1) * ox * 0.28; a.gx += s; b.gx -= s; } else { const s = (a.y < b.y ? -1 : 1) * oy * 0.28; a.gy += s; b.gy -= s; } }
    }
    for (const l of this.L) {
      const a = this.N.get(l.a), b = this.N.get(l.b), dx = (b.x - a.x) / sx, dy = (b.y - a.y) / sy, d = Math.hypot(dx, dy) || 1, f = ((d - (a.id === "C" || b.id === "C" ? 170 : 105)) / d) * 0.05;
      a.fx += dx * f; a.fy += dy * f; b.fx -= dx * f; b.fy -= dy * f;
    }
    for (const n of V) if (n.id !== "C" && n !== this.held) { n.x += m(n.fx, 16) * t * sx + m(n.gx, 12) * Math.min(1, t * 3); n.y += m(n.fy, 16) * t * sy + m(n.gy, 12) * Math.min(1, t * 3); }
  }
  paint() {
    this.$("s").innerHTML = this.L.map((l, i) => `<line data-l=${i} stroke="${this.tint(l.u)}"${l.s ? ' stroke-dasharray="2 7"' : ""} />`).join("");
    this.$("d").innerHTML = [...this.N.values()].map((n) => `<div class="n ${n.t}" data-n="${esc(n.id)}" role=button tabindex=0 aria-label="${esc(n.n)}" style="--c:${this.tint(n.u)}"><i style="width:${n.r * 2}px;height:${n.r * 2}px;--mdc-icon-size:${Math.round(n.r * 1.15)}px"><ha-icon icon="${n.ic}"></ha-icon></i><u style="left:${n.r * 0.35}px;top:${-n.r - 4}px"><ha-icon icon="mdi:clock-outline"></ha-icon></u><span style="top:${n.r + 3}px"></span></div>`).join("");
    this.D = {}; this.$("d").querySelectorAll(".n").forEach((e) => (this.D[e.dataset.n] = e)); this.T = [...this.$("s").querySelectorAll("line")];
    for (const id of this.N.keys()) this.value(id);
    const A = this.S.attributes; this.$("g").innerHTML = [...new Set(A.inputs.map((x) => x.u))].map((u) => `<span><b class=dot style="background:${this.tint(u)}"></b>${esc(u === "total" ? this.t.net.total : A.names[u])}</span>`).join("") + `<span>${this.t.net.legend}</span>`;
    this.move(); if (!this.moved) this.fit(); this.pick(this.sel && this.N.has(this.sel) ? this.sel : null);
  }
  move() {
    for (const id in this.D) { const n = this.N.get(id); this.D[id].style.transform = `translate(${n.x.toFixed(1)}px,${n.y.toFixed(1)}px)`; }
    this.T.forEach((e, i) => { const l = this.L[i], a = this.N.get(l.a), b = this.N.get(l.b); for (const [k, v] of [["x1", a.x], ["y1", a.y], ["x2", b.x], ["y2", b.y]]) e.setAttribute(k, v.toFixed(1)); });
  }
  power(n) { const x = n.e.find((q) => this._h.states[q.e]?.attributes.device_class === "power" && !this.mute(q.e)); if (!x) return null; const s = this._h.states[x.e]; return Math.abs(parseFloat(s.state) || 0) * ({ kW: 1000, MW: 1e6 }[s.attributes.unit_of_measurement] || 1); }
  value(id) {
    const n = this.N?.get(id), e = this.D?.[id]; if (!n || !e) return;
    const w = this.power(n), ko = n.ko || n.e.some((x) => this.mute(x.e)), p = n.e.find((x) => this._h.states[x.e]?.attributes.device_class === "power") || n.e[0], v = n.v || (p && this.text(p.e));
    e.querySelector("span").innerHTML = esc(n.n) + (v ? `<small>${esc(v)}</small>` : ""); e.classList.toggle("x", !!ko); e.classList.toggle("w", n.e.some((x) => this.S.attributes.slow[x.e]));
    this.L.forEach((l, i) => { if (l.a === id) { this.T[i].style.strokeWidth = w === null ? 1.6 : Math.min(9, 1.4 + Math.sqrt(w) / 6.5); this.T[i].style.strokeOpacity = ko ? 0.25 : 0.62; } });
    if (this.sel === id && !this.$("i").hidden) this.card(n);
  }
  head() {
    const A = this.S.attributes, t = this.t.net, m = A.inputs.filter((x) => this.mute(x.e)).length, n = A.inputs.length, late = Object.keys(A.slow).length;
    const off = !A.inputs[0] || this.mute(A.inputs[0].e);
    this.$("r").textContent = [(m ? t.mute : t.all).replace("{m}", m).replace("{n}", n), ...(late ? [t.late.replace("{n}", late)] : []), off ? t.stop : this.num(+this.S.state || 0, 0) + " W"].join(" · ");
  }
  pulse(e) {
    const ch = this.E[e].ch.filter((i) => this.D[i]); if (ch.length < 2 || document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    this.P = this.P || []; if (this.P.length > 40) return;
    const o = document.createElementNS("http://www.w3.org/2000/svg", "circle"); o.setAttribute("r", 4.5); o.setAttribute("fill", this.tint(this.N.get(ch[0]).u)); this.$("q").append(o);
    this.P.push({ o, ch, t: performance.now() }); const n = this.D[ch[0]]; n.classList.add("f"); setTimeout(() => n.classList.remove("f"), 700); this.run();
  }
  run() {
    if (this._a) return;
    const f = (t) => {
      this._a = 0;
      this.P = (this.P || []).filter((p) => { const v = Math.max(0, (t - p.t) / 650), i = Math.floor(v), a = this.N.get(p.ch[i]), b = this.N.get(p.ch[i + 1]); if (!a || !b) { p.o.remove(); return false; } p.o.setAttribute("cx", a.x + (b.x - a.x) * (v - i)); p.o.setAttribute("cy", a.y + (b.y - a.y) * (v - i)); return true; });
      if (this.hot > 0.03) { this.step(this.hot); this.hot *= this.held ? 1 : 0.96; this.move(); }
      if (this.P.length || this.hot > 0.03) this._a = requestAnimationFrame(f);
    };
    this._a = requestAnimationFrame(f);
  }
  view() { const V = this.V, m = this.$("m"); m.style.transform = `translate(${V.x}px,${V.y}px) scale(${V.k})`; m.style.setProperty("--f", V.k > 1 ? Math.max(0.42, 1 / V.k) : V.k < 0.8 ? Math.min(1.35, 0.8 / V.k) : 1); }
  fit() {
    const z = this.$("z"), W = z.clientWidth, H = z.clientHeight, V = [...this.N.values()]; if (!W || !H) return;
    const a = Math.min(...V.map((n) => n.x)) - 60, c = Math.max(...V.map((n) => n.x)) + 60, b = Math.min(...V.map((n) => n.y - n.r)) - 8, d = Math.max(...V.map((n) => n.y + n.r)) + 46, k = Math.min(1.25, W / (c - a), H / (d - b));
    this.V = { k, x: W / 2 - ((a + c) / 2) * k, y: H / 2 - ((b + d) / 2) * k }; this.view();
  }
  zoom(x, y, f) { const V = this.V, k = Math.max(0.2, Math.min(4, V.k * f)); V.x = x - ((x - V.x) * k) / V.k; V.y = y - ((y - V.y) * k) / V.k; V.k = k; this.moved = true; this.view(); }
  controls() {
    const z = this.$("z"), P = new Map(); let from = null, drag = false, gap = 0;
    const at = (e) => { const r = z.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    this.$("rc").onclick = () => { this.moved = false; this.pick(null); if (this.N) this.fit(); };
    z.addEventListener("wheel", (e) => { if (e.target.closest(".i")) return; e.preventDefault(); this.zoom(...at(e), Math.exp(-e.deltaY * 0.0016)); }, { passive: false });
    z.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".i") || !this.N) return; z.setPointerCapture(e.pointerId); P.set(e.pointerId, at(e)); drag = false; from = { p: at(e), n: e.target.closest(".n")?.dataset.n };
      if (P.size === 2) { const [a, b] = [...P.values()]; gap = Math.hypot(a[0] - b[0], a[1] - b[1]); this.held = null; from.n = null; drag = true; }
    });
    z.addEventListener("pointermove", (e) => {
      if (!P.has(e.pointerId) || !from) return; const o = P.get(e.pointerId), p = at(e); P.set(e.pointerId, p);
      if (P.size === 2) { const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); this.zoom((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, d / (gap || d)); gap = d; return; }
      if (!drag && Math.hypot(p[0] - from.p[0], p[1] - from.p[1]) < 5) return; drag = this.moved = true;
      if (from.n && from.n !== "C") { const n = (this.held = this.N.get(from.n)); n.x = (p[0] - this.V.x) / this.V.k; n.y = (p[1] - this.V.y) / this.V.k; this.hot = 0.35; this.move(); this.run(); } else { this.V.x += p[0] - o[0]; this.V.y += p[1] - o[1]; this.view(); }
    });
    const end = (e) => { if (!P.delete(e.pointerId)) return; this.held = null; if (!P.size) { if (!drag && from && e.type === "pointerup") this.pick(from.n); from = null; } };
    z.addEventListener("pointerup", end); z.addEventListener("pointercancel", end);
    z.addEventListener("keydown", (e) => { const n = e.target.closest?.(".n"); if (n && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); this.pick(n.dataset.n); } if (e.key === "Escape") this.pick(null); });
  }
  pick(id) {
    this.sel = id || null; const i = this.$("i"); this.$("m").classList.toggle("sel", !!id);
    for (const k in this.D) this.D[k].classList.remove("v", "s"); this.T?.forEach((e) => e.classList.remove("v")); if (!id) { i.hidden = true; return; }
    const S = new Set([id]), up = (q) => this.L.forEach((l) => { if (l.b === q && !S.has(l.a) && l.a !== "C") { S.add(l.a); up(l.a); } });
    up(id); if (id === "C") for (const n of this.N.keys()) S.add(n); if (id.startsWith("S")) S.add("C");
    for (const e in this.E) { const c = this.E[e].ch, j = c.indexOf(id); if (j >= 0) c.slice(j).forEach((q) => S.add(q)); }
    S.forEach((q) => this.D[q]?.classList.add("v")); this.D[id].classList.add("s"); this.L.forEach((l, k) => S.has(l.a) && S.has(l.b) && this.T[k].classList.add("v"));
    this.card(this.N.get(id)); i.hidden = false;
  }
  card(n) {
    const h = this._h, t = this.t.net, A = this.S.attributes, i = this.$("i"), d = n.dev, li = [], v = d?.via_device_id && h.devices[d.via_device_id]; let p = n.d || "";
    if (n.id === "C") p = t.core.replace("{n}", A.inputs.length);
    if (n.t === "p") { p = n.id.startsWith("i:") ? t.hub : t.bridge; li.push([t.linked, this.L.filter((l) => l.b === n.id).length]); }
    const late = Math.max(0, ...n.e.map((x) => A.slow[x.e] || 0)); if (late) p = t.slow.replace("{n}", Math.max(1, Math.round(late / 60)));
    if (d?.manufacturer) li.push([t.brand, d.manufacturer]); if (d?.model) li.push([t.model, d.model]); if (h.areas?.[d?.area_id]) li.push([t.area, h.areas[d.area_id].name]); if (n.pf) li.push([t.integ, this.hub(n.pf)]); if (v) li.push([t.via, v.name_by_user || v.name]);
    i.style.borderTop = "3px solid " + this.tint(n.u);
    i.innerHTML = `<button class=k aria-label="×"><ha-icon icon="mdi:close"></ha-icon></button><h3>${esc(n.n)}</h3>${p ? `<p>${esc(p)}</p>` : ""}${n.e.map((x) => `<button class=e data-e="${esc(x.e)}"><span>${esc(x.r)}</span><b>${esc(this.text(x.e))}</b><small>${esc(x.e)}<br>${t.change} ${this.age(x.e)}</small></button>`).join("")}<dl>${li.map(([a, b]) => `<dt>${a}</dt><dd>${esc(b)}</dd>`).join("")}</dl>`;
    i.querySelector(".k").onclick = () => this.pick(null);
    i.querySelectorAll("[data-e]").forEach((b) => (b.onclick = () => this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: b.dataset.e } }))));
  }
}

// the card picker has no translation: follow the language chosen in Home Assistant, else the browser's
let lang = "";
try { lang = (localStorage.getItem("selectedLanguage") || "").replace(/"/g, "").replace("null", ""); } catch { /* storage may be blocked */ }
const FR = /^fr/i.test(lang || navigator.language);
const CARDS = [["qui-consomme-card", Usage, "Qui Consomme", FR ? "Qui utilise l'électricité : camembert, heures, direct" : "Who uses the electricity: donut, hours, live"], ["qui-consomme-draws-card", Draws, FR ? "Qui Consomme : appels" : "Qui Consomme: draws", FR ? "Chaque gros appel, et les réponses qui entraînent l'algorithme" : "Every big draw, and the answers that train the algorithm"], ["qui-consomme-network-card", Network, FR ? "Qui Consomme : réseau" : "Qui Consomme: network", FR ? "Tout ce que le calcul lit, relié comme en vrai" : "Everything the analysis reads, linked as it really is"]];
const LISTED = (window.customCards = window.customCards || []);   // this file may be loaded from two addresses
for (const [type, , name, description] of CARDS) if (!LISTED.some((c) => c.type === type)) LISTED.push({ type, name, description });
// on older tablets Home Assistant replaces the registry of elements while it starts, and forgets what was there: wait for it
const declare = (left) => {
  if (left && !customElements.get("home-assistant")) return void setTimeout(declare, 50, left - 1);
  for (const [n, k] of CARDS) if (!customElements.get(n)) customElements.define(n, k);
};
declare(1200);
