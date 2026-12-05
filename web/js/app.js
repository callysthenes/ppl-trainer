// PPL Trainer (web) — engine + UI
window.App = (() => {
  const $ = (sel) => document.querySelector(sel);
  const esc = (s) => String(s).replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
  const norm = (s) => String(s).toLowerCase().replace(/[\s\-_'.,–—]/g, "");

  function parseNum(t) {
    const m = String(t).match(/-?\d[\d.,]*/); if (!m) return null;
    let s = m[0];
    if (s.includes(",") && s.includes(".")) s = s.replace(/,/g, "");
    else if ((s.match(/,/g) || []).length === 1 && /,\d{3}$/.test(s)) s = s.replace(/,/g, "");
    else s = s.replace(",", ".");
    const v = parseFloat(s); return Number.isFinite(v) ? v : null;
  }

  function checkAnswer(raw, q) {
    const u = norm(raw);
    if (u && q.answers.some((a) => norm(a) === u)) return true;
    if (q.tolerance == null) return false;
    const got = parseNum(raw); if (got == null) return false;
    for (const a of q.answers) {
      const e = parseNum(a); if (e == null) continue;
      if (e !== 0 && Math.abs(got - e) / Math.abs(e) <= q.tolerance) return true;
      if (e === 0 && Math.abs(got - e) <= q.tolerance) return true;
    }
    return false;
  }

  // ------------------------------------------------------------- persistence
  const LS = "ppltrainer_v1";
  const store = () => { try { return JSON.parse(localStorage.getItem(LS)) || {}; } catch { return {}; } };
  const saveStore = (s) => { try { localStorage.setItem(LS, JSON.stringify(s)); } catch {} };

  function packStats(p) {
    let total = 0, mastered = 0, answered = 0, right = 0;
    const prog = store().prog || {};
    for (const g of p.games || []) {
      if (!g.ids || !g.ids.length) continue;
      const ma = g.masteredAt || 2;
      const pr = prog[g.key] || {};
      for (const id of g.ids) {
        const s = pr[id]; if (!s) { total++; continue; }
        total++; answered += s.a || 0; right += s.r || 0;
        if ((s.c || 0) >= ma) mastered++;
      }
    }
    return { total, mastered, answered, right };
  }
  function updateHstats() {
    const el = document.getElementById("hstats");
    if (!el) return;
    let answered = 0, right = 0, mastered = 0, total = 0;
    for (const p of PACKS) { const s = packStats(p);
      total += s.total; mastered += s.mastered; answered += s.answered; right += s.right; }
    const pct = answered ? Math.round(100 * right / answered) : 0;
    el.innerHTML = `<span class="chip">answered <b>${answered}</b></span>
      <span class="chip">correct <b>${pct}%</b></span>
      <span class="chip">mastered <b>${mastered}/${total}</b></span>`;
  }

  // ------------------------------------------------------------- mastery trainer
  class Trainer {
    constructor(ids, masteredAt, key) {
      this.ids = ids; this.masteredAt = masteredAt || 2; this.key = key;
      const prog = store().prog?.[key] || {};
      this.stats = {}; this.consec = {};
      ids.forEach((id) => { const p = prog[id] || { a: 0, r: 0, c: 0 };
        this.stats[id] = { asked: p.a, right: p.r }; this.consec[id] = p.c; });
      this.streak = 0; this.best = 0; this.score = 0; this.celebrated = false;
    }
    mastered(id) { return this.consec[id] >= this.masteredAt; }
    masteredCount() { return this.ids.filter((i) => this.mastered(i)).length; }
    allMastered() { return this.masteredCount() === this.ids.length; }
    pickId() {
      const fresh = this.ids.filter((i) => this.stats[i].asked === 0);
      if (fresh.length && Math.random() < 0.85) return pick(fresh);
      const un = this.ids.filter((i) => !this.mastered(i));
      if (un.length) {
        const ws = un.map((i) => { const s = this.stats[i];
          return 1 + 5 * (s.asked - s.right) + 3 * (this.masteredAt - this.consec[i]); });
        const total = ws.reduce((a, b) => a + b, 0);
        let r = Math.random() * total;
        for (let i = 0; i < un.length; i++) { r -= ws[i]; if (r <= 0) return un[i]; }
        return un[un.length - 1];
      }
      return pick(this.ids);
    }
    record(id, ok) {
      const s = this.stats[id]; s.asked++;
      let just = false;
      if (ok) { s.right++; this.streak++; this.score += 10 + Math.min(this.streak, 10);
        this.best = Math.max(this.best, this.streak); this.consec[id]++;
        just = this.consec[id] === this.masteredAt;
      } else { this.streak = 0; this.score = Math.max(0, this.score - 5); this.consec[id] = 0; }
      this.persist(); return just;
    }
    persist() {
      const s = store(); s.prog = s.prog || {};
      const out = {};
      this.ids.forEach((i) => { const st = this.stats[i];
        out[i] = { a: st.asked, r: st.right, c: this.consec[i] }; });
      s.prog[this.key] = out; saveStore(s);
    }
    get asked() { return Object.values(this.stats).reduce((a, s) => a + s.asked, 0); }
    get right() { return Object.values(this.stats).reduce((a, s) => a + s.right, 0); }
  }

  // ------------------------------------------------------------- screens
  const setScreen = (name) => { document.body.dataset.screen = name; };
  const setHTML = (html) => { $("#app").innerHTML = html; };

  // ------------------------------------------------------------- generators
  function genLetterWord() {
    const letter = pick(Object.keys(DATA.alphabet));
    const [word, emo] = DATA.alphabet[letter];
    const aliases = DATA.alphabetAliases[letter] || [];
    return { id: letter, text: `What is the phonetic word for “${letter}”?`,
      answers: [word, ...aliases], reveal: `${letter} — ${word} ${emo}` };
  }

  function signalPairs() {
    return Object.keys(DATA.SIGNALS).flatMap((s) => ["ground", "air"].map((ctx) => `${s}-${ctx}`))
      .filter((id) => id !== "flashing-white-air");
  }
  function sigParts(pairId) {
    const sigId = pairId.slice(0, pairId.lastIndexOf("-"));
    const ctx = pairId.slice(pairId.lastIndexOf("-") + 1);
    return [DATA.SIGNALS[sigId], sigId, ctx];
  }
  const ALIAS_SIGNAL = {
    "steady-green-ground": ["takeoff clearance", "cleared to take off"],
    "steady-green-air": ["landing clearance"],
    "flashing-green-ground": ["taxi clearance"],
    "flashing-green-air": ["return to land", "return to the airport for landing"],
    "steady-red-ground": ["hold position"],
    "steady-red-air": ["give way", "continue circling"],
    "flashing-red-ground": ["clear the runway", "taxi off the runway"],
    "flashing-red-air": ["do not land", "airport unsafe"],
    "flashing-white-ground": ["return to your starting point"],
    "alternating-red-green-ground": ["extreme caution", "exercise caution"],
    "alternating-red-green-air": ["extreme caution", "be extremely careful"],
  };

  function genSignalMeaning() {
    const pair = pick(signalPairs());
    const [sig, , ctx] = sigParts(pair);
    const where = ctx === "ground" ? "on the ground" : "in flight";
    const meaning = sig[ctx];
    return { id: pair,
      text: `${sig.emo} You see a ${sig.display} light gun signal — you are ${where}. What does it mean?`,
      answers: [meaning, ...(ALIAS_SIGNAL[pair] || [])],
      reveal: `${sig.emo} ${sig.display}, ${where}: ${meaning} · ${sig.note}` };
  }

  function genSignalName() {
    const pair = pick(signalPairs());
    const [sig, sigId, ctx] = sigParts(pair);
    const where = ctx === "ground" ? "on the ground" : "in flight";
    const meaning = sig[ctx];
    return { id: pair,
      text: `Which light gun signal tells an aircraft ${where} to: “${meaning}”?`,
      answers: [sig.display, sigId.replace(/-/g, " ")],
      reveal: `${sig.emo} ${sig.display}, ${where}: ${meaning} · ${sig.note}` };
  }

  function genSignalMC() {
    const pair = pick(signalPairs());
    const [sig, sigId, ctx] = sigParts(pair);
    const where = ctx === "ground" ? "on the ground" : "in flight";
    const meaning = sig[ctx];
    const sameColour = Object.values(DATA.SIGNALS).filter((s) => s[ctx] !== meaning
      && s.display.split(" ")[0] === sig.display.split(" ")[0]).map((s) => s[ctx]);
    const pool = [...new Set([...sameColour, ...Object.values(DATA.SIGNALS).map((s) => s[ctx])
      .filter((m) => m !== meaning)])].slice(0, 3);
    const choices = [meaning, ...pool];
    for (let i = choices.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [choices[i], choices[j]] = [choices[j], choices[i]]; }
    return { id: pair, text: `You are ${where} and see a ${sig.display} ${sig.emo} light gun signal. What does it mean?`,
      choices, answers: [meaning],
      reveal: `${sig.emo} ${sig.display}, ${where}: ${meaning} · ${sig.note}` };
  }

  function genSquawkMeaning() {
    const code = pick(Object.keys(DATA.SQUAWKS));
    const [meaning, emo, note] = DATA.SQUAWKS[code];
    const aliases = { 7500: ["hijack", "unlawful interference"], 7600: ["communication failure", "comms failure"],
      7700: ["emergency"], 7000: ["conspicuity"] }[code] || [];
    return { id: code, text: `You squawk ${code}. What does it mean?`,
      answers: [meaning, ...aliases], reveal: `${emo} ${code} — ${meaning} · ${note}` };
  }

  function genSquawkCode() {
    const code = pick(Object.keys(DATA.SQUAWKS));
    const [meaning, emo, note] = DATA.SQUAWKS[code];
    return { id: code, text: `Which transponder code means “${meaning}”?`,
      answers: [code], reveal: `${emo} ${code} — ${meaning} · ${note}` };
  }

  function genSemi(vfr) {
    const track = Math.floor(Math.random() * 360);
    const east = track < 180;
    const thousands = pick(east ? [3, 5, 7] : [4, 6]);
    const level = thousands * 1000 + (vfr ? 500 : 0);
    const rule = vfr ? "VFR" : "IFR";
    const hemi = east ? "east" : "west";
    return { id: `${east ? "E" : "W"}-${rule}`, tolerance: 0.004,
      text: `Magnetic track ${String(track).padStart(3, "0")}°, flying ${rule} below the transition altitude. Which cruising level?`,
      answers: [`${level.toLocaleString("en-US")} ft`, `FL${level / 100}`],
      reveal: `${String(track).padStart(3, "0")}° = ${hemi} → ${east ? "odd" : "even"} thousands${vfr ? " + 500 ft for VFR" : ""} → ${level.toLocaleString("en-US")} ft · East is odd, VFR adds five hundred` };
  }

  function genMinima() {
    const i = Math.floor(Math.random() * DATA.MINIMA.length);
    const m = DATA.MINIMA[i];
    const choices = [...m.choices];
    for (let j = choices.length - 1; j > 0; j--) { const k = Math.floor(Math.random() * (j + 1)); [choices[j], choices[k]] = [choices[k], choices[j]]; }
    return { id: "min-" + i, text: m.q, choices, answers: m.answers, reveal: `${m.expl} · ${m.hook}` };
  }

  function genConv(toUs) {
    const tkey = pick(Object.keys(DATA.CONVERSIONS));
    const c = DATA.CONVERSIONS[tkey];
    const dir = toUs == null ? Math.random() < 0.5 : toUs;
    const value = pick(dir ? c.euPool : c.usPool);
    const unitIn = dir ? c.eu : c.us, unitOut = dir ? c.us : c.eu;
    const answer = c.f(value, dir);
    const fa = (x) => { x = Math.round(x * 100) / 100; if (Math.abs(x) >= 100) x = Math.round(x);
      return Number.isInteger(x) ? x.toLocaleString("en-US") : x.toLocaleString("en-US", { maximumFractionDigits: 2 }); };
    return { id: tkey, tolerance: c.tol,
      text: `${c.emo} Convert ${fa(value)} ${unitIn} to ${unitOut}.`,
      answers: [fa(answer)], reveal: `${c.emo} ${fa(value)} ${unitIn} = ${fa(answer)} ${unitOut} · ${c.mn}` };
  }

  function genControls(fid) {
    const g = DATA.GROUPS.find((x) => x.key === fid.split("-")[0]);
    const aspect = fid.split("-")[1];
    const chain = `${g.control} (hinged on ${g.surface}) → ${g.movement.toUpperCase()} → about the ${g.axis.toUpperCase()} axis → ${g.stability.toUpperCase()} stability`;
    const acc = (...vs) => { const out = []; for (const v of vs) out.push(...(DATA.ACCEPT[v] || [v])); return out; };
    const ctl = g.control.toLowerCase();
    const forward = Math.random() < 0.5;
    if (aspect === "surface") {
      if (forward) return { id: fid, text: `The ${ctl}s are hinged on which surface of the aircraft?`, answers: acc(g.surfaceShort), reveal: chain };
      return { id: fid, text: `Which primary control is hinged on ${g.surface}?`, answers: acc(g.key), reveal: chain };
    }
    if (aspect === "movement") {
      const mv = g.movement.split(" (")[0];
      if (forward) return { id: fid, text: `What movement do the ${ctl}s produce?`, answers: acc(mv, g.movement), reveal: chain };
      return { id: fid, text: `Which primary control produces ${mv}?`, answers: acc(g.key), reveal: chain };
    }
    if (aspect === "axis") {
      if (forward) return { id: fid, text: `The ${ctl}s rotate the aircraft about which axis?`, answers: acc(g.axis), reveal: chain };
      return { id: fid, text: `Which primary control rotates the aircraft about the ${g.axis} axis?`, answers: acc(g.key), reveal: chain };
    }
    if (forward) return { id: fid, text: `Which stability do the ${ctl}s primarily contribute to?`, answers: acc(g.stability + "-st"), reveal: chain };
    return { id: fid, text: `Which primary control contributes to ${g.stability} stability?`, answers: acc(g.key), reveal: chain };
  }

  function genSecondary(qid) {
    const item = DATA.SECONDARY_DRILL.find((x) => x.id === qid);
    const q = { id: qid, text: item.text, answers: item.answers.slice(),
      reveal: item.expl, pause: true };
    if (item.kind === "mc") {
      const choices = [...item.choices];
      for (let i = choices.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [choices[i], choices[j]] = [choices[j], choices[i]]; }
      q.choices = choices;
    }
    return q;
  }

  // ------------------------------------------------------------- packs
  const PACKS = [
    { key: "alphabet", icon: "🅰️", title: "Aviation Alphabet", tag: "ICAO/NATO phonetic alphabet", games: [
      { key: "alphabet-drill", icon: "⌨️", name: "Letter → Word", desc: "the classic drill", type: "quiz", gen: genLetterWord, masteredAt: 2, ids: Object.keys(DATA.alphabet) },
      { key: "alphabet-time", icon: "⏱️", name: "Time Attack", desc: "60 seconds of letter → word", type: "timed", gen: genLetterWord, ids: Object.keys(DATA.alphabet) },
      { key: "alphabet-cards", icon: "🃏", name: "Picture Flashcards", desc: "learn the associations", type: "cards", cards: cardsAlphabet },
      { key: "alphabet-table", icon: "📋", name: "Study the Table", desc: "full alphabet", type: "table", render: tableAlphabet },
    ]},
    { key: "airlaw", icon: "🚦", title: "Air Law Essentials", tag: "signals · squawks · levels · VMC minima", games: [
      { key: "airlaw-signal", icon: "🟢", name: "Signal → Meaning", desc: "light gun signal → what you do", type: "quiz", gen: genSignalMeaning, masteredAt: 2, ids: signalPairs() },
      { key: "airlaw-name", icon: "🟢", name: "Meaning → Signal", desc: "“Airport unsafe” → which signal?", type: "quiz", gen: genSignalName, masteredAt: 2, ids: signalPairs() },
      { key: "airlaw-signal-mc", icon: "🎯", name: "Signal multiple choice", desc: "spot the right meaning — watch the traps", type: "quiz", gen: genSignalMC, masteredAt: 2, ids: signalPairs() },
      { key: "airlaw-squawk", icon: "📻", name: "Squawk → Meaning", desc: "7600 → radio failure", type: "quiz", gen: genSquawkMeaning, masteredAt: 2, ids: Object.keys(DATA.SQUAWKS) },
      { key: "airlaw-squawk-code", icon: "🔢", name: "Meaning → Squawk", desc: "“general emergency” → 7700", type: "quiz", gen: genSquawkCode, masteredAt: 2, ids: Object.keys(DATA.SQUAWKS) },
      { key: "airlaw-semi-vfr", icon: "🧭", name: "Semi-circular (VFR)", desc: "track 135° → 3,500 ft — endless headings", type: "quiz", gen: () => genSemi(true), masteredAt: 2, ids: ["E-VFR", "W-VFR"] },
      { key: "airlaw-semi-ifr", icon: "🧭", name: "Semi-circular (IFR)", desc: "odd/even thousands without the +500", type: "quiz", gen: () => genSemi(false), masteredAt: 2, ids: ["E-IFR", "W-IFR"] },
      { key: "airlaw-minima", icon: "☁️", name: "VFR minima quiz", desc: "VMC scenarios — vis, cloud, airspace classes", type: "quiz", gen: genMinima, masteredAt: 2, ids: DATA.MINIMA.map((_, i) => "min-" + i) },
      { key: "airlaw-cards", icon: "🃏", name: "Flashcards", desc: "signals, squawks & rules", type: "cards", cards: cardsAirLaw },
      { key: "airlaw-table", icon: "📋", name: "Study Sheet", desc: "full reference tables", type: "table", render: tableAirLaw },
    ]},
    { key: "conversions", icon: "🌡️", title: "Conversions: Spain ↔ USA", tag: "ft/m · NM/km · °C/°F · hPa/inHg · kt/km/h", games: [
      { key: "conv-eu-us", icon: "🇪🇸", name: "Spain → USA", desc: "metric question, US-unit answer", type: "quiz", gen: () => genConv(true), masteredAt: 2, ids: Object.keys(DATA.CONVERSIONS) },
      { key: "conv-us-eu", icon: "🇺🇸", name: "USA → Spain", desc: "US-unit question, metric answer", type: "quiz", gen: () => genConv(false), masteredAt: 2, ids: Object.keys(DATA.CONVERSIONS) },
      { key: "conv-fire", icon: "⏱️", name: "Quick-fire 60 s", desc: "mixed directions — speed under pressure", type: "timed", gen: () => genConv(null), ids: Object.keys(DATA.CONVERSIONS) },
      { key: "conv-cards", icon: "🃏", name: "Factor Flashcards", desc: "exact factors and shortcuts", type: "cards", cards: cardsConversions },
      { key: "conv-table", icon: "📋", name: "Conversion Table", desc: "the full reference", type: "table", render: tableConversions },
    ]},
    { key: "controls", icon: "✈️", title: "Controls & Axes", tag: "surfaces → controls → movements → axes → stability", games: [
      { key: "controls-lab", icon: "🛩️", name: "Interactive Plane Lab", desc: "3 views · axes · 1/2/3 light up each chain", type: "lab", lab: "controls" },
      { key: "controls-drill", icon: "⌨️", name: "The Must-Learn Table — drill", desc: "every mapping, both directions", type: "quiz", gen: genControls, masteredAt: 2,
        ids: DATA.GROUPS.flatMap((g) => ["surface", "movement", "axis", "stability"].map((a) => `${g.key}-${a}`)) },
      { key: "controls-table", icon: "📋", name: "The Must-Learn Table", desc: "the crossing pattern", type: "table", render: tableControls },
    ]},
    { key: "secondary", icon: "🎛️", title: "Primary & Secondary Controls", tag: "active vs passive, with real aircraft", games: [
      { key: "secondary-lab", icon: "🛩️", name: "Interactive Controls Lab", desc: "colour layers: primary / secondary / passive · E = real planes", type: "lab", lab: "secondary" },
      { key: "secondary-drill", icon: "⌨️", name: "Primary vs Secondary — drill", desc: "classification, effects and real-aircraft trivia", type: "quiz", gen: genSecondary, masteredAt: 2, ids: DATA.SECONDARY_DRILL.map((d) => d.id) },
    ]},
    { key: "banks", icon: "📚", title: "EASA Question Banks", tag: "your captured tests + book banks (EN/ES)", games: [], dynamic: true },
    { key: "animations", icon: "🎬", title: "Visual Explanations", tag: "AI-generated interactive lessons for the topics you test", games: [], dynamic: true },
    { key: "simulator", icon: "🎮", title: "Aerodynamics Visual Lab", tag: "2D flight sim — four forces · stall · P-factor", games: [
      { key: "sim-forces", icon: "🛩️", name: "The Four Forces", desc: "pitch & power — watch the vectors balance", type: "sim", mode: 1 },
      { key: "sim-stall", icon: "⚠️", name: "Angle of Attack & Stall", desc: "pull past 16° and watch the CL curve collapse", type: "sim", mode: 2 },
      { key: "sim-pfactor", icon: "🌀", name: "P-Factor", desc: "high nose + high power → the nose yaws left", type: "sim", mode: 3 },
    ]},
  ];

  // ------------------------------------------------------------- cards & tables
  function cardsAlphabet() {
    return Object.entries(DATA.alphabet).map(([l, [w, e]]) => ({ front: l, back: `${l} — ${w}`, emo: e }));
  }
  function cardsAirLaw() {
    const cards = [];
    for (const [id, sig] of Object.entries(DATA.SIGNALS))
      cards.push({ front: `${sig.display} ${sig.emo}`, back: `Ground: ${sig.ground} · Flight: ${sig.air}`, emo: sig.emo, note: sig.note });
    for (const [code, sq] of Object.entries(DATA.SQUAWKS))
      cards.push({ front: code, back: sq[0], emo: sq[1], note: sq[2] });
    cards.push({ front: "Semi-circular rule", emo: "🧭", lines: ["Track 000–179° (east): odd thousands", "Track 180–359° (west): even thousands", "VFR: add 500 ft"], note: "East is odd — VFR adds five hundred" });
    cards.push({ front: "VMC minima (SERA)", emo: "☁️", lines: ["≥FL100: 8 km vis", "<FL100: 5 km vis", ">3,000 ft: 1,500 m / 1,000 ft from cloud", "F/G ≤3,000 ft: 5 km, clear of cloud, surface in sight"], note: "Class A: no VFR" });
    return cards;
  }
  function cardsConversions() {
    return Object.entries(DATA.CONVERSIONS).map(([k, c]) => ({ big: `${c.eu} ↔ ${c.us}`, emo: c.emo, note: c.mn }));
  }

  function tableAlphabet(root) {
    const letters = Object.keys(DATA.alphabet);
    let rows = "";
    for (let i = 0; i < 13; i++) {
      const L = letters[i], R = letters[i + 13];
      rows += `<tr><td class="ax">${L}</td><td>${DATA.alphabet[L][0]} ${DATA.alphabet[L][1]}</td><td class="ax">${R || ""}</td><td>${R ? DATA.alphabet[R][0] + " " + DATA.alphabet[R][1] : ""}</td></tr>`;
    }
    root.innerHTML = `<table class="table">${rows}</table>
      <p class="dim">Say it like a controller: Alfa = AL-FA · Juliett = JU-LEE-ETT · Uniform = YOU-NEE-FORM</p>`;
  }
  function tableAirLaw(root) {
    let rows = "";
    for (const [id, sig] of Object.entries(DATA.SIGNALS))
      rows += `<tr><td>${sig.emo} ${sig.display}</td><td>${sig.ground}</td><td>${sig.air}</td></tr>`;
    let sq = "";
    for (const [code, s] of Object.entries(DATA.SQUAWKS)) sq += `<div>${code} ${s[1]} ${s[0]} <span class="dim">(${s[2]})</span></div>`;
    root.innerHTML = `
      <h3>Light gun signals (14 CFR 91.125 / AIM 4-3-13)</h3>
      <table class="table"><tr><th>Signal</th><th>On the ground</th><th>In flight</th></tr>${rows}</table>
      <h3>Transponder codes</h3>${sq}
      <h3>Semi-circular rule</h3>
      <p>Track 000–179° MAG (east) → odd thousands · Track 180–359° (west) → even thousands · VFR: add 500 ft</p>
      <h3>VMC minima — SERA.5001</h3>
      <p>≥FL100: 8 km · &lt;FL100: 5 km · &gt;3,000 ft: 1,500 m h / 1,000 ft v · F/G ≤3,000 ft: 5 km, clear of cloud, surface in sight · Class A: no VFR</p>`;
  }
  function tableConversions(root) {
    const rows = [
      ["Altitude / elevation", "m", "ft", "1 ft = 0.3048 m", "ft × 0.3 · m × 3.3"],
      ["Runway length", "m", "ft", "1 ft = 0.3048 m", "same as altitude"],
      ["Distance", "km", "NM", "1 NM = 1.852 km", "NM × 2 − 10%"],
      ["Visibility", "km", "SM", "1 SM = 1.609 km", "5 km ≈ 3 SM · 8 km ≈ 5 SM"],
      ["Airspeed", "km/h", "kt", "1 kt = 1.852 km/h", "kt × 2 − 10%"],
      ["Old POH speeds", "km/h", "mph", "1 mph = 1.609 km/h", "60 mph ≈ 97 km/h"],
      ["Temperature", "°C", "°F", "°F = °C × 1.8 + 32", "×2 + 30 · −40 both equal"],
      ["QNH / altimeter", "hPa", "inHg", "1 inHg = 33.86 hPa", "1013 = 29.92 · ÷ / × 34"],
      ["Vertical speed", "m/s", "ft/min", "1 m/s = 196.85 fpm", "× 200"],
      ["Mass", "kg", "lb", "1 kg = 2.205 lb", "× 2.2"],
      ["Fuel volume", "L", "US gal", "1 US gal = 3.785 L", "÷ 4 then +5%"],
    ].map((r) => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td><td>${r[3]}</td><td class="dim">${r[4]}</td></tr>`).join("");
    root.innerHTML = `<table class="table"><tr><th>Quantity</th><th>Spain/EU</th><th>USA</th><th>Exact factor</th><th>Quick mental math</th></tr>${rows}</table>
      <p class="dim">METAR temps are °C on both sides of the Atlantic · avgas ≈ 0.72 kg/L · Jet A-1 ≈ 0.80 kg/L · 1 US gal = 3.785 L</p>`;
  }
  function tableControls(root) {
    root.innerHTML = `<table class="table">
      <tr><th>SURFACE</th><th>CONTROL</th><th>MOVEMENT</th><th>AXIS</th><th>STABILITY</th></tr>
      <tr><td>Wings (trail. edge)</td><td>Ailerons</td><td>Roll</td><td>Longitudinal</td><td>Lateral</td></tr>
      <tr><td>Horizontal stab.</td><td>Elevator</td><td>Pitch</td><td>Lateral</td><td>Longitudinal</td></tr>
      <tr><td>Vertical stab.</td><td>Rudder</td><td>Yaw</td><td>Vertical</td><td>Directional</td></tr></table>
      <p class="dim">⚠ the names CROSS: pitch is about the lateral axis but gives LONGITUDINAL stability; roll about the longitudinal axis gives LATERAL stability.</p>`;
  }

  // ------------------------------------------------------------- animations (generated lessons)
  const ANIM_DIR = "/generated_animations";
  let ANIMS = [];          // [{file, title, description, topics[], lang}]
  let animationsLoaded = false;

  async function loadAnimations() {
    if (animationsLoaded) return;
    try {
      const r = await fetch(`${ANIM_DIR}/index.json`);
      if (r.ok) ANIMS = (await r.json()).animations || [];
    } catch {}
    animationsLoaded = true;
    const pack = PACKS.find((p) => p.key === "animations");
    if (pack && ANIMS.length) {
      pack.games = ANIMS.map((a, i) => ({
        key: `anim-${i}`, icon: "🎬", name: a.title || a.file,
        desc: a.description || "interactive lesson", type: "lesson",
        file: `${ANIM_DIR}/${a.file}`, topics: a.topics || [],
      }));
    }
  }

  function animationsForTopic(topic) {
    if (!topic) return [];
    const t = norm(topic);
    return ANIMS.filter((a) => (a.topics || []).some((tt) => norm(tt) === t || t.includes(norm(tt)) || norm(tt).includes(t)));
  }

  let lessonOverlay = null;
  function openLessonOverlay(file, title) {
    closeLessonOverlay();
    lessonOverlay = document.createElement("div");
    lessonOverlay.className = "lesson-overlay";
    lessonOverlay.innerHTML = `
      <div class="lesson-bar"><b>🎬 ${esc(title || "Interactive lesson")}</b>
        <button class="btn" onclick="App.closeLessonOverlay()">✖ close lesson</button></div>
      <iframe class="lesson-frame" src="${esc(file)}"></iframe>`;
    document.body.appendChild(lessonOverlay);
  }
  function closeLessonOverlay() {
    if (lessonOverlay) { lessonOverlay.remove(); lessonOverlay = null; }
  }
  function openLessonScreen(file, title) {
    setScreen("lesson");
    setHTML(`<div class="lesson-bar screen"><b>🎬 ${esc(title || "Interactive lesson")}</b>
      <button class="btn big" onclick="App.backToPack()">✖ close lesson</button></div>
      <iframe class="lesson-frame full" src="${esc(file)}"></iframe>`);
  }

  // ------------------------------------------------------------- banks  // ------------------------------------------------------------- banks
  const BANK_PATHS = {
    public: ["/banks/hpl.json", "/banks/agk.json", "/banks/met.json", "/banks/com.json", "/banks/fpp.json"],
    private: ["/banks/private/agk-aerotest.json", "/banks/private/agk-aerotest-all.json"],
  };
  let banksLoaded = false;

  function loadOneBank(path, data, privateBank, games) {
    const stem = path.split("/").pop().replace(".json", "");
    const qs = (data.questions || []).filter((q) => Array.isArray(q.choices) && q.choices.length === 4
      && q.answer && typeof q.q === "string" && q.q.length >= 8);
    qs.forEach((q) => { if (Array.isArray(q.images)) q.imgs = q.images.map((p) => "/banks/private/" + p); });
    if (!qs.length) return;
    const title = data.title || stem;
    const tag = privateBank ? " · personal" : "";
    for (const [lang, suffix] of [["en", " (English)"], ["es", " (Español)"]]) {
      if (lang === "es" && !qs.every((q) => q.q_es && Array.isArray(q.choices_es))) continue;
      const byId = {}; qs.forEach((q) => { byId[q.id] = q; });
      const build = (qid) => {
        const q = byId[qid];
        const idx = "ABCD".indexOf(q.answer);
        const es = lang === "es";
        const correct = es ? q.choices_es[idx] : q.choices[idx];
        let choices = es ? [...q.choices_es] : [...q.choices];
        for (let i = choices.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [choices[i], choices[j]] = [choices[j], choices[i]]; }
        const expl = (es ? q.explanation_es : q.explanation) || "";
        const src = q.source ? ` 📖 ${q.source}` : "";
        return { text: es ? q.q_es : q.q, imgs: q.imgs || null, topic: q.topic || "",
          choices, answers: [correct],
          reveal: `${q.answer} — ${correct}${expl ? ` · ${expl}` : ""}${src}`, pause: true,
          warn: q.user_failed };
      };
      games.push({
        key: `bank-${stem}-${lang}`, name: `${title}${suffix}${tag}`,
        desc: `${qs.length} ${lang === "es" ? "preguntas · repetición con dominio" : "questions · mastery drill"}`,
        ids: qs.map((q) => q.id), gen: (qid) => build(qid), masteredAt: 2,
        label: (qid) => (byId[qid]?.q || "").slice(0, 45),
      });
      const ordered = [...qs].sort((a, b) => (a.paper || 0) - (b.paper || 0));
      let i = 0;
      games.push({
        key: `bank-${stem}-${lang}-exam`,
        name: (lang === "es" ? `${title} — simulacro de examen` : `${title} — exam run`) + tag,
        desc: lang === "es" ? "todas las preguntas una vez, en orden del libro" : "every question once, book order",
        ids: ordered.map((q) => q.id), masteredAt: 1,
        generate: () => i < ordered.length ? build(ordered[i++].id) : null,
        label: (qid) => (byId[qid]?.q || "").slice(0, 45),
      });
    }
  }

  async function loadBanks() {
    const pack = PACKS.find((p) => p.key === "banks");
    pack.games = [];
    const games = [];
    for (const p of BANK_PATHS.private) {
      try { const r = await fetch(p); if (r.ok) loadOneBank(p, await r.json(), true, games); } catch {}
    }
    for (const p of BANK_PATHS.public) {
      try { const r = await fetch(p); if (r.ok) loadOneBank(p, await r.json(), false, games); } catch {}
    }
    pack.games = games;
    banksLoaded = true;
    if (currentPack === "banks") showPack("banks");
  }

  // ------------------------------------------------------------- quiz engine
  let Q = null;

  function startGame(packKey, game) {
    if (!game) return;
    if (game.type === "lab") { openLab(game.lab); return; }
    if (game.type === "sim") { openSim(game.mode); return; }
    if (game.type === "lesson") { openLessonScreen(game.file, game.name); return; }
    if (game.type === "cards") { openCards(packKey + "-" + game.key, game.cards()); return; }
    if (game.type === "table") { openTable(game.name, game.render); return; }
    const ids = typeof game.ids === "function" ? game.ids() : game.ids;
    Q = { game, trainer: new Trainer(ids, game.masteredAt || 2, game.key),
          timed: game.type === "timed", t0: Date.now(), current: null, currentChoice: null };
    setScreen("quiz");
    nextQuestion();
  }

  function bar(t) {
    const filled = Math.round(12 * t.masteredCount() / (t.ids.length || 1));
    return "█".repeat(filled) + "░".repeat(12 - filled);
  }

  function nextQuestion() {
    if (!Q) return;
    if (Q.timed && (Date.now() - Q.t0) / 1000 >= 60) return finishQuiz();
    let id, q;
    if (Q.game.generate) [id, q] = Q.game.generate();
    else { id = Q.trainer.pickId(); q = Q.game.gen(id); }
    if (!q) return finishQuiz();
    Q.current = { id, q, answered: false }; Q.currentChoice = null;
    const remain = Q.timed ? Math.max(0, 60 - (Date.now() - Q.t0) / 1000) : null;
    const pct = Q.trainer.ids.length ? Math.round(100 * Q.trainer.masteredCount() / Q.trainer.ids.length) : 0;
    const top = `<div class="qtop">
      <div class="pbar"><i style="width:${pct}%"></i></div>
      <div class="pbarrow"><span>${Q.trainer.masteredCount()}/${Q.trainer.ids.length} mastered · score ${Q.trainer.score} · streak ${Q.trainer.streak}</span>
      ${Q.timed ? `<span class="gold">⏱ ${Math.ceil(remain)} s</span>` : `<button class="btn dim" onclick="App.finishQuiz()">✖ end session</button>`}</div></div>`;
    let body = q.warn ? `<div class="warn">⚠ you missed this one in the real test</div>` : "";
    body += `<div class="qcard"><div class="qtext">${esc(q.text)}</div>`;
    if (q.imgs && q.imgs.length) {
      body += `<div class="qimgs">${q.imgs.map((p) => `<img src="${p}" loading="lazy">`).join("")}</div>`;
    }
    if (q.choices) {
      body += `<div class="choices">` + q.choices.map((ch, i) =>
        `<button class="choice" data-i="${i}"><span class="cl">${"ABCD"[i]}</span> ${esc(ch)}</button>`).join("") + `</div>
        <div class="qin"><button class="btn" id="submit" disabled>Answer</button></div>`;
    } else {
      body += `<div class="qin"><input id="ans" autocomplete="off" placeholder="your answer">
        <button class="btn" id="submit">Answer</button></div>`;
    }
    body += `<div id="feedback"></div></div><div id="nextwrap"></div>`;
    setHTML(top + body);
    $("#submit").onclick = submitAnswer;
    const inp = $("#ans");
    if (inp) { inp.focus(); inp.onkeydown = (e) => { if (e.key === "Enter") submitAnswer(); }; }
    else document.querySelectorAll(".choice").forEach((b) => b.onclick = () => selectChoice(b));
  }

  function selectChoice(btn) {
    document.querySelectorAll(".choice").forEach((b) => b.classList.remove("sel"));
    btn.classList.add("sel");
    $("#submit").disabled = false;
    Q.currentChoice = btn.textContent.replace(/^[A-D]\s*/, "");
  }

  function submitAnswer() {
    if (!Q || !Q.current || Q.current.answered) return;
    const raw = Q.current.q.choices ? Q.currentChoice : $("#ans") ? $("#ans").value : "";
    const ok = checkAnswer(raw, Q.current.q);
    const just = Q.trainer.record(Q.current.id, ok);
    updateHstats();
    const fb = $("#feedback");
    fb.className = ok ? "good" : "bad";
    fb.innerHTML = (ok ? `<div class="ok">✔ Correct!</div>` : `<div class="no">✘ ${raw && raw.trim() && !Q.current.q.choices ? `You said “${esc(raw.trim())}”. ` : ""}Correct answer:</div>`)
      + `<div class="reveal">${Q.current.q.reveal}</div>`
      + (just ? `<div class="mastered">🎯 Mastered — off your active list!</div>` : "");
    const anims = animationsForTopic(Q.current.q.topic);
    if (anims.length) {
      const a = anims[0];
      fb.innerHTML += `<button class="btn animbtn" onclick="App.openLessonOverlay('${ANIM_DIR}/${esc(a.file)}', '${esc(a.title).replace(/'/g, "")}')">🎬 There's an interactive lesson on this — watch it</button>`;
    }
    $("#submit").disabled = true;
    $("#nextwrap").innerHTML = `<button class="btn big" id="next">Next ▶</button>`;
    $("#next").focus();
    $("#next").onclick = () => { Q.current = null; nextQuestion(); };
  }

  function tickTimer() {
    if (!Q || !Q.timed || !Q.current) return;
    const remain = 60 - (Date.now() - Q.t0) / 1000;
    const el = document.querySelector(".gold");
    if (el) el.textContent = `⏱ ${Math.ceil(remain)} s`;
    if (remain <= 0) finishQuiz();
  }
  setInterval(() => { if (Q && Q.timed && document.body.dataset.screen === "quiz") tickTimer(); }, 500);

  function finishQuiz() {
    if (!Q) return;
    clearTimeout(Q.timerId);
    const t = Q.trainer, g = Q.game;
    const pct = t.asked ? Math.round(100 * t.right / t.asked) : 0;
    const hs = store().hs || {}; const best = hs[g.key] || 0;
    const isBest = t.score > best;
    if (isBest) { const s = store(); s.hs = s.hs || {}; s.hs[g.key] = t.score; saveStore(s); }
    const un = t.ids.filter((i) => !t.mastered(i));
    const remaining = un.slice(0, 8);
    const remMore = un.length - remaining.length;
    const labelOf = g.label || ((i) => i);
    setScreen("summary");
    setHTML(`
      <h2>Session summary</h2>
      <div class="summary">
        <div>Score: <b>${t.score}</b>${isBest ? ` <span class="gold">★ new personal best!</span>` : ""}</div>
        <div>Answered: ${t.asked}</div>
        <div>Correct: ${t.right} (${pct}%)</div>
        <div>Best streak: ${t.best}</div>
        <div>Mastered: ${t.masteredCount()}/${t.ids.length}</div>
        <div>Remaining: <span class="gold">${un.length}</span> to master</div>
        ${remaining.length ? `<div class="dim">→ ${remaining.map(labelOf).join(", ")}${remMore > 0 ? ` … +${remMore} more` : ""}</div>`
          : `<div class="gold">🏆 full set mastered</div>`}
      </div>
      <div class="row"><button class="btn big" onclick="App.startGame(null, App.findGame(App.quizKey()))">Play again</button>
      <button class="btn big" onclick="App.backToPack()">◀ back to the games</button></div>`);
    Q = null;
  }

  // ------------------------------------------------------------- flashcards
  let CARDS = null;
  function openCards(key, cards) {
    CARDS = { key, cards, i: 0, showBack: false };
    setScreen("cards"); renderCard();
  }
  function renderCard() {
    const c = CARDS.cards[CARDS.i];
    setHTML(`
      <div class="cardcount dim">card ${CARDS.i + 1}/${CARDS.cards.length}</div>
      <div class="flash" onclick="App.flipCard()">
        <div class="front">${esc(c.front)}</div>
        ${CARDS.showBack ? `<div class="backtext">${esc(c.back)}${c.lines ? `<br>` + c.lines.map(esc).join("<br>") : ""}${c.note ? `<br><span class="dim">“${esc(c.note)}”</span>` : ""}</div>` : `<div class="dim">click / Enter to reveal</div>`}
      </div>
      <div class="row"><button class="btn" onclick="App.moveCard(-1)">◀ back</button>
      <button class="btn" onclick="App.flipCard()">flip</button>
      <button class="btn" onclick="App.moveCard(1)">next ▶</button>
      <button class="btn big" onclick="App.closeCards()">done</button></div>`);
  }
  function flipCard() { CARDS.showBack = !CARDS.showBack; renderCard(); }
  function moveCard(d) { CARDS.i = Math.max(0, Math.min(CARDS.cards.length - 1, CARDS.i + d)); CARDS.showBack = false; renderCard(); }
  function closeCards() { const k = CARDS.key.split("-")[0]; CARDS = null; showPack(k); }

  function openTable(title, render) {
    setScreen("table");
    const root = document.createElement("div");
    render(root);
    setHTML(`<h2>${esc(title)}</h2><div id="tbl"></div>
      <button class="btn big" onclick="App.backToPack()">◀ back</button>`);
    $("#tbl").replaceWith(root);
  }

  // ------------------------------------------------------------- labs
  let LAB = null;
  function openLab(kind) {
    LAB = { kind };
    if (kind === "controls") LAB.state = { view: "top", hi: null };
    else LAB.state = { view: "side", layer: 0, examples: false, table: false };
    setScreen("lab"); renderLab();
  }
  function renderLab() {
    const root = document.createElement("div");
    if (LAB.kind === "controls") LABS.controlsLab(root, LAB.state);
    else LABS.secondaryLab(root, LAB.state);
    root.innerHTML += `<div class="dim labkeys">←/→ views · 1/2/3 highlight · ${LAB.kind === "controls" ? "0 all · T table" : "E examples · T table"} · Q back</div>`;
    setHTML(root);
  }

  // ------------------------------------------------------------- simulator
  function openSim(mode) {
    setScreen("sim");
    setHTML(`<canvas id="simcanvas"></canvas>
      <div class="dim">↑/↓ / ←/→ fly · 1/2/3 scenes · SPACE reset · Q back to the games</div>`);
    Simulator.start($("#simcanvas"), mode, () => showPack("simulator"));
  }

  // ------------------------------------------------------------- navigation
  function findGame(key) {
    for (const p of PACKS) { const g = (p.games || []).find((x) => x.key === key); if (g) return g; }
    return null;
  }
  function backToPack() { showPack(currentPack); }

  function showHome() {
    setScreen("home");
    const cards = PACKS.map((p) => {
      const s = packStats(p);
      const pct = s.total ? Math.round(100 * s.mastered / s.total) : 0;
      return `
      <div class="pack" onclick="App.showPack('${p.key}')">
        <div class="picon">${p.icon}</div>
        <div class="ptitle">${esc(p.title)}</div>
        <div class="ptag dim">${esc(p.tag)}</div>
        <div class="pbar"><i style="width:${pct}%"></i></div>
        <div class="pbarrow"><span>${s.mastered}/${s.total} mastered</span><span>${p.games.length} games</span></div>
      </div>`;
    }).join("");
    let answered = 0, right = 0, mastered = 0, total = 0;
    for (const p of PACKS) { const s = packStats(p);
      total += s.total; mastered += s.mastered; answered += s.answered; right += s.right; }
    setHTML(`
      <div class="hero">
        <h1>Train now. <span>Pass later.</span></h1>
        <p>Every subject from your EASA PPL(A) studies, drilled the way that works:
        master a question twice in a row and it steps aside until you've covered
        everything — misses come back sooner. Explanations after every answer.</p>
        <div class="hstatsrow">
          <div class="stat"><div class="n">${total}</div><div class="t">QUESTIONS</div></div>
          <div class="stat"><div class="n">${mastered}</div><div class="t">MASTERED</div></div>
          <div class="stat"><div class="n">${answered}</div><div class="t">ANSWERED</div></div>
          <div class="stat"><div class="n">${answered ? Math.round(100 * right / answered) + "%" : "—"}</div><div class="t">ACCURACY</div></div>
        </div>
      </div>
      <div class="packs">${cards}</div>
      <p class="dim center">keyboard: 1-4 answers · Enter continue · everything saves automatically</p>`);
    updateHstats();
  }

  let currentPack = null;
  function showPack(key) {
    currentPack = key;
    const pack = PACKS.find((p) => p.key === key);
    setScreen("pack");
    if (pack.key === "banks" && !banksLoaded) {
      setHTML(`<h2>${pack.icon} ${esc(pack.title)}</h2><p class="dim">loading banks…</p>`);
      loadBanks().then(() => { if (currentPack === "banks") showPack("banks"); });
      return;
    }
    if (pack.key === "animations" && !animationsLoaded) {
      setHTML(`<h2>${pack.icon} ${esc(pack.title)}</h2><p class="dim">loading animations…</p>`);
      loadAnimations().then(() => { if (currentPack === "animations") showPack("animations"); });
      return;
    }
    const list = (pack.games || []).map((g) => {
      const total = (g.ids || []).length;
      const pr = (store().prog || {})[g.key] || {};
      const ma = g.masteredAt || 2;
      let m = 0;
      for (const id of (g.ids || [])) if (((pr[id] || {}).c || 0) >= ma) m++;
      const pct = total ? Math.round(100 * m / total) : 0;
      return `
      <div class="game" onclick="App.startGame('${pack.key}', App.findGame('${g.key}'))">
        <span class="gicon">${g.icon || "▸"}</span>
        <div class="gmain"><b>${esc(g.name)}</b> <span class="dim">— ${esc(g.desc)}</span>
          ${total ? `<div class="gbar"><i style="width:${pct}%"></i></div>` : ""}
        </div>
        ${total ? `<span class="gpct">${pct}%</span>` : ""}
      </div>`;
    }).join("");
    setHTML(`
      <div class="packhead">
        <div><h2>${pack.icon} ${esc(pack.title)}</h2>
        <p class="dim">${esc(pack.tag)}</p></div>
        <button class="btn" onclick="App.showHome()">◀ subjects</button>
      </div>
      <div id="pack-list" data-pack="${key}" class="games">${list}</div>
      ${pack.key === "banks" ? `<p class="dim">banks are fetched from banks/ — run <b>python3 web.py</b> (not file://) so the browser can read them.</p>` : ""}`);
    updateHstats();
  }

  // ------------------------------------------------------------- keyboard
  document.addEventListener("keydown", (e) => {
    const scr = document.body.dataset.screen;
    if (scr === "lab") {
      const isCtrl = LAB.kind === "controls";
      if (e.key === "ArrowRight") { const V = isCtrl ? LABS.C_VIEWS : LABS.S_VIEWS; LAB.state.view = V[(V.indexOf(LAB.state.view) + 1) % V.length]; renderLab(); }
      else if (e.key === "ArrowLeft") { const V = isCtrl ? LABS.C_VIEWS : LABS.S_VIEWS; LAB.state.view = V[(V.indexOf(LAB.state.view) - 1 + V.length) % V.length]; renderLab(); }
      else if (isCtrl && ["1", "2", "3"].includes(e.key)) { const k = ["aileron", "elevator", "rudder"][+e.key - 1]; LAB.state.highlight = LAB.state.highlight === k ? null : k; renderLab(); }
      else if (!isCtrl && ["1", "2", "3", "4"].includes(e.key)) { LAB.state.layer = +e.key - 1; renderLab(); }
      else if (["0", "t", "T"].includes(e.key)) { LAB.state.table = !LAB.state.table; renderLab(); }
      else if (["q", "Q"].includes(e.key)) backToPack();
      else if (["e", "E"].includes(e.key) && !isCtrl) { LAB.state.examples = !LAB.state.examples; renderLab(); }
      return;
    }
    if (scr === "sim") {
      if (["q", "Q", "Escape"].includes(e.key)) { Simulator.stop(); return; }
      Simulator.keyDown(e.key);
      if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "].includes(e.key)) e.preventDefault();
      return;
    }
    if (scr === "cards") {
      if (e.key === "Enter") flipCard();
      if (e.key === "ArrowRight") moveCard(1);
      if (e.key === "ArrowLeft") moveCard(-1);
      return;
    }
    if (scr === "quiz" && Q?.current) {
      if (["1", "2", "3", "4"].includes(e.key) && Q.current.q.choices) {
        const b = document.querySelectorAll(".choice")[+e.key - 1];
        if (b) selectChoice(b);
      } else if (e.key === "Enter") {
        if (!Q.current.answered) submitAnswer(); else { Q.current = null; nextQuestion(); }
      }
    }
  });
  document.addEventListener("keyup", (e) => {
    if (document.body.dataset.screen === "sim") Simulator.keyUp(e.key);
  });

  // ------------------------------------------------------------- boot
  function boot() {
    showHome();
    loadBanks().then(() => { if (document.body.dataset.screen === "home") showHome(); });
    loadAnimations();
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => App.boot());
  } else {
    boot();
  }

  return { showHome, showPack, startGame, findGame, flipCard, moveCard, closeCards,
           openLab, openSim, boot, backToPack, quizKey: () => Q?.game?.key || null,
           finishQuiz: () => finishQuiz(), submitAnswer };
})();
