// ✈️ Controls & Axes lab + 🎛️ Primary/Secondary lab (SVG diagrams)
window.LABS = (() => {

  // ------------------------------------------------ controls & axes lab
  const C_GROUPS = [
    { key: "aileron", control: "Ailerons", chain: "AILERONS · hinged on the WINGS → ROLL → LONGITUDINAL AXIS → LATERAL STABILITY",
      hook: "roll about the LONGITUDINAL axis gives LATERAL stability — the names cross!", color: "#22c55e" },
    { key: "elevator", control: "Elevator", chain: "ELEVATOR · hinged on the HORIZONTAL STABILIZER → PITCH → LATERAL AXIS → LONGITUDINAL STABILITY",
      hook: "pitch about the LATERAL axis gives LONGITUDINAL stability — the names cross!", color: "#eab308" },
    { key: "rudder", control: "Rudder", chain: "RUDDER · hinged on the VERTICAL STABILIZER (fin) → YAW → VERTICAL AXIS → DIRECTIONAL STABILITY",
      hook: "yaw about the VERTICAL axis gives DIRECTIONAL stability", color: "#e879f9" },
  ];
  const C_VIEWS = ["top", "front", "side"];
  const C_TITLES = { top: "TOP VIEW — plan form (nose away from you)",
                     front: "FRONT VIEW — from behind",
                     side: "SIDE VIEW — from its left" };

  function topSVG(hi) {
    const ax = `stroke="${hi ? "#555" : "#e879f9"}" stroke-dasharray="${hi ? "" : "6 4"}"`;
    const wing = `fill="${hi === "aileron" ? "#22c55e" : "#1e3a5f"}" stroke="${hi === "aileron" ? "#22c55e" : "#7dd3fc"}"`;
    const rud = `fill="${hi === "rudder" ? "#e879f9" : "#1e3a5f"}" stroke="#7dd3fc"`;
    return `
    <svg viewBox="0 0 380 210" class="lab">
      <text x="150" y="14" text-anchor="middle" class="no">▲ NOSE</text>
      <line x1="150" y1="18" x2="150" y2="70" ${ax} stroke-width="2"/>
      <text x="155" y="45" class="ax">LONGITUDINAL axis · ROLL</text>
      <rect x="40" y="75" width="60" height="16" ${wing}/>
      <text x="70" y="87" text-anchor="middle" class="lbl ${hi === "aileron" ? "hot" : ""}">AILERON</text>
      <rect x="200" y="75" width="60" height="16" ${wing}/>
      <text x="230" y="87" text-anchor="middle" class="lbl ${hi === "aileron" ? "hot" : ""}">AILERON</text>
      <line x1="8" y1="83" x2="292" y2="83" stroke="#7dd3fc" stroke-width="3"/>
      <polygon points="4,83 12,79 12,87" fill="#7dd3fc"/>
      <polygon points="296,83 288,79 288,87" fill="#7dd3fc"/>
      <text x="12" y="100" class="ax">◀ LATERAL axis · PITCH ▶</text>
      <rect x="120" y="83" width="60" height="90" fill="none" stroke="#7dd3fc"/>
      <text x="128" y="130" class="dim">fuselage</text>
      <rect x="138" y="160" width="24" height="10" ${rud}/>
      <text x="150" y="184" text-anchor="middle" class="lbl ${hi === "rudder" ? "hot" : ""}">TAIL</text>
      <text x="166" y="176" class="dim">◀ RUDDER · yaw</text>
    </svg>`;
  }

  function frontSVG(hi) {
    const ax = `stroke="${hi ? "#555" : "#22c55e"}" stroke-dasharray="${hi ? "" : "6 4"}"`;
    const wing = `fill="${hi === "aileron" ? "#22c55e" : "#1e3a5f"}" stroke="${hi === "aileron" ? "#22c55e" : "#7dd3fc"}"`;
    return `
    <svg viewBox="0 0 380 190" class="lab">
      <text x="150" y="14" text-anchor="middle" class="no">▲</text>
      <line x1="150" y1="18" x2="150" y2="52" ${ax} stroke-width="2"/>
      <text x="155" y="38" class="ax">VERTICAL axis · YAW</text>
      <line x1="8" y1="62" x2="292" y2="62" stroke="#7dd3fc" stroke-width="3"/>
      <polygon points="4,62 12,58 12,66" fill="#7dd3fc"/>
      <polygon points="296,62 288,58 288,66" fill="#7dd3fc"/>
      <text x="10" y="78" class="ax">◀ LATERAL axis · PITCH ▶</text>
      <rect x="30" y="66" width="240" height="16" ${wing}/>
      <text x="60" y="78" text-anchor="middle" class="lbl ${hi === "aileron" ? "hot" : ""}">AILERON</text>
      <text x="240" y="78" text-anchor="middle" class="lbl ${hi === "aileron" ? "hot" : ""}">AILERON</text>
      <circle cx="150" cy="74" r="7" fill="none" stroke="#7dd3fc"/>
      <text x="150" y="105" text-anchor="middle" class="dim">ailerons at the wing tips — roll</text>
      <text x="152" y="130" class="dim">the fin (vertical stabilizer) stands on the vertical axis — yaw</text>
    </svg>`;
  }

  function sideSVG(hi) {
    const ax = `stroke="${hi ? "#555" : "#7dd3fc"}" stroke-dasharray="${hi ? "" : "6 4"}"`;
    const elev = `fill="${hi === "elevator" ? "#eab308" : "#1e3a5f"}" stroke="${hi === "elevator" ? "#eab308" : "#7dd3fc"}"`;
    const rud = `fill="${hi === "rudder" ? "#e879f9" : "#1e3a5f"}" stroke="#7dd3fc"`;
    return `
    <svg viewBox="0 0 380 200" class="lab">
      <rect x="215" y="30" width="8" height="26" ${rud}/>
      <text x="228" y="44" class="lbl ${hi === "rudder" ? "hot" : ""}">◀ FIN + RUDDER · yaw</text>
      <path d="M 20 95 L 40 75 L 150 75 L 215 78 L 218 84 L 60 92 L 30 92 Z"
            fill="none" stroke="#7dd3fc" stroke-width="2"/>
      <rect x="150" y="92" width="60" height="10" ${elev}/>
      <text x="180" y="118" text-anchor="middle" class="lbl ${hi === "elevator" ? "hot" : ""}">HORIZONTAL STABILIZER + ELEVATOR · pitch</text>
      <line x1="10" y1="112" x2="240" y2="112" ${ax} stroke-width="2"/>
      <polygon points="244,112 236,108 236,116" fill="#7dd3fc"/>
      <text x="30" y="128" class="ax">◀ NOSE · LONGITUDINAL axis · ROLL ▶</text>
      <circle cx="45" cy="112" r="6" fill="none" stroke="#7dd3fc"/>
      <circle cx="80" cy="112" r="6" fill="none" stroke="#7dd3fc"/>
    </svg>`;
  }

  function controlsLab(root, state) {
    const g = C_GROUPS.find(x => x.key === state.hi);
    root.innerHTML = `
      <div class="lab-title">${C_TITLES[state.view]}</div>
      ${state.view === "top" ? topSVG(state.hi) : state.view === "front" ? frontSVG(state.hi) : sideSVG(state.hi)}
      <div class="chain ${state.hi ? "on" : ""}" style="${state.hi ? `color:${g.color}` : ""}">
        ${state.hi ? g.chain : "press 1 / 2 / 3 to light up a control's full chain"}
      </div>
      <div class="hook">${state.hi ? "⭐ " + g.hook : "⚠ the names CROSS: pitch is about the lateral axis but gives LONGITUDINAL stability"}</div>`;
  }

  // ------------------------------------------------ primary & secondary lab
  const S_VIEWS = ["side", "top", "front"];
  const S_TITLES = { side: "SIDE VIEW", top: "TOP VIEW", front: "FRONT VIEW (from behind)" };
  const LAYERS = [
    { name: "ALL layers", n: 0 },
    { name: "PRIMARY only (active — ailerons, elevator, rudder)", n: 1 },
    { name: "PASSIVE / fixed only (winglets, dihedral, slots, washout…)", n: 2 },
  ];

  function sideSVG2(layer) {
    const P = c => (layer === 0 || layer === 1) ? c : "#2b3b52";
    const S2 = c => (layer === 0 || layer === 1) ? c : "#2b3b52";
    const V = c => (layer === 0 || layer === 2) ? c : "#2b3b52";
    return `
    <svg viewBox="0 0 460 190" class="lab">
      <text x="8" y="14" class="vt">SIDE VIEW</text>
      <g transform="translate(120,10)">
      <rect x="205" y="52" width="9" height="26" fill="${P("#e879f9")}"/>
      <text x="218" y="66" class="lbl" fill="${P("#e879f9")}">RUDDER · yaw</text>
      <polygon points="196,50 205,52 205,60 196,58" fill="${V("#e879f9")}"/>
      <text x="150" y="46" class="lbl" fill="${V("#e879f9")}">dorsal fin · stability</text>
      <path d="M 20 118 L 40 98 L 150 98 L 212 101 L 216 108 L 62 116 L 32 116 Z"
            fill="none" stroke="#7dd3fc" stroke-width="2"/>
      <rect x="150" y="116" width="58" height="10" fill="${P("#22c55e")}"/>
      <text x="150" y="140" text-anchor="middle" class="lbl" fill="${P("#22c55e")}">ELEVATOR · pitch</text>
      <rect x="152" y="128" width="24" height="6" fill="${S2("#eab308")}"/>
      <text x="180" y="152" class="lbl" fill="${S2("#eab308")}">TRIM TAB · hands-off trim</text>
      <line x1="10" y1="150" x2="250" y2="150" stroke="${V("#7dd3fc")}" stroke-width="2"/>
      <polygon points="254,150 246,146 246,154" fill="${V("#7dd3fc")}"/>
      <text x="30" y="164" class="ax">◀ LONGITUDINAL axis · ROLL ▶</text>
      <line x1="56" y1="184" x2="66" y2="196" stroke="${V("#7dd3fc")}" stroke-width="3"/>
      <line x1="92" y1="184" x2="102" y2="196" stroke="${V("#7dd3fc")}" stroke-width="3"/>
      <text x="110" y="194" class="dim">washout (passive · root stalls first)</text>
      </g>
    </svg>`;
  }

  function topSVG2(layer) {
    const P = c => (layer === 0 || layer === 1) ? c : "#2b3b52";
    const S2 = c => (layer === 0 || layer === 1) ? c : "#2b3b52";
    const V = c => (layer === 0 || layer === 2) ? c : "#2b3b52";
    return `
    <svg viewBox="0 0 440 200" class="lab">
      <text x="8" y="14" class="vt">TOP VIEW</text>
      <path d="M 30 60 L 70 40 L 150 40 L 230 40 L 270 60 L 230 80 L 70 80 Z"
            fill="none" stroke="#7dd3fc" stroke-width="2"/>
      <rect x="60" y="66" width="50" height="10" fill="${S2("#eab308")}"/>
      <text x="60" y="62" class="lbl" fill="${S2("#eab308")}">SLATS (secondary · delay the stall)</text>
      <rect x="80" y="82" width="70" height="10" fill="${S2("#eab308")}"/>
      <text x="80" y="106" class="lbl" fill="${S2("#eab308")}">FLAPS (secondary · inboard trailing edge)</text>
      <rect x="210" y="82" width="45" height="10" fill="${P("#22c55e")}"/>
      <text x="210" y="106" class="lbl" fill="${P("#22c55e")}">AILERONS (primary · roll)</text>
      <rect x="290" y="52" width="8" height="16" fill="${V("#e879f9")}"/>
      <text x="255" y="82" class="lbl" fill="${V("#e879f9")}">WINGLET (passive · less induced drag)</text>
      <line x1="150" y1="30" x2="150" y2="40" stroke="${V("#7dd3fc")}" stroke-width="2"/>
      <text x="155" y="34" class="dim">nose</text>
    </svg>`;
  }

  function frontSVG2(layer) {
    const V = c => (layer === 0 || layer === 2) ? c : "#2b3b52";
    const P = c => (layer === 0 || layer === 1) ? c : "#2b3b52";
    return `
    <svg viewBox="0 0 440 200" class="lab">
      <text x="8" y="14" class="vt">FRONT VIEW (from behind)</text>
      <line x1="170" y1="20" x2="170" y2="66" stroke="${V("#7dd3fc")}" stroke-width="2"/>
      <text x="175" y="40" class="ax">VERTICAL axis · YAW</text>
      <line x1="40" y1="90" x2="168" y2="74" stroke="#7dd3fc" stroke-width="3"/>
      <line x1="172" y1="74" x2="300" y2="90" stroke="#7dd3fc" stroke-width="3"/>
      <rect x="34" y="88" width="10" height="14" fill="${V("#e879f9")}"/>
      <rect x="296" y="88" width="10" height="14" fill="${V("#e879f9")}"/>
      <text x="30" y="116" class="lbl" fill="${V("#e879f9")}">winglets (passive · less induced drag)</text>
      <text x="120" y="64" class="lbl" fill="${V("#e879f9")}">DIHEDRAL angle (passive · lateral stability)</text>
      <text x="150" y="98" text-anchor="middle" class="lbl" fill="${P("#22c55e")}">AILERONS at the tips — roll</text>
      <circle cx="170" cy="86" r="9" fill="none" stroke="#7dd3fc" stroke-width="2"/>
    </svg>`;
  }

  function secondaryLab(root, state) {
    const svg = { side: sideSVG2, top: topSVG2, front: frontSVG2 }[state.view](state.layer);
    const L = state.layer;
    const legend = `
      <div class="legend">
        <span style="color:${L === 0 || L === 1 ? "#22c55e" : "#2b3b52"}">■ PRIMARY (steers)</span>
        <span style="color:${L === 0 || L === 1 ? "#eab308" : "#2b3b52"}">■ SECONDARY (refines)</span>
        <span style="color:${L === 0 || L === 2 ? "#e879f9" : "#2b3b52"}">■ PASSIVE (designed in)</span>
      </div>`;
    root.innerHTML = `
      <div class="lab-title">${S_TITLES[state.view]} — ${LAYERS[state.layer].name}</div>
      ${legend}
      ${svg}
      ${state.examples ? `<div class="examples">${[" Piper J-3 Cub — NO flaps, NO trim: only the three primary controls",
        " Piper PA-28 — STABILATOR instead of an elevator; manual flaps (the Johnson bar)",
        " Cessna 172 — electric flaps up to 40°; rudder pedals steer the nosewheel",
        " Bf 109 — AUTOMATIC leading-edge slats: moved by airflow, not the pilot",
        " Boeing 737 — trim moves the WHOLE stabilizer; spoilers + automatic yaw damper",
        " Concorde — ELEVONS: ailerons and elevator combined on a delta wing"].map(l => `<div>${l}</div>`).join("")}</div>` : ""}
      ${state.table ? `<div class="ctable"><table>
        <tr><th></th><th>PRIMARY (active)</th><th>SECONDARY (active)</th><th>PASSIVE (fixed/automatic)</th></tr>
        <tr><td>Job</td><td>steer the aircraft</td><td>refine lift, drag, feel</td><td>built-in stability & efficiency</td></tr>
        <tr><td>Surfaces</td><td>aileron · elevator · rudder</td><td>flaps · slats · spoilers · trim</td><td>winglets · dihedral · washout · slots · dorsal fin · mass balance</td></tr>
        <tr><td>Examples</td><td>C172 ailerons/elevator/rudder</td><td>C172 flaps 40° · PA-28 trim tab</td><td>737 winglets · PA-28 dihedral · Bf 109 auto-slats</td></tr>
      </table></div>` : ""}`;
  }

  return { controlsLab, secondaryLab, C_VIEWS, C_TITLES, S_VIEWS, S_TITLES, LAYERS };
})();
