// 2D flight simulator — the four forces, AoA & stall, P-factor (canvas)
window.Simulator = (() => {
  const W = 2400, MASS = W / 32.2, S_AREA = 157, RHO = 0.00238;
  const CL0 = 0.25, CLA = 0.085, CL_MAX_AOA = 16, STALL_DROP = 1.1;
  const CD0 = 0.032, KI = 0.055, KT = 0.592484;

  const COLORS = {
    bg: "#0b1220", ground: "#16321b", sky: "#0e1e38",
    plane: "#7dd3fc", lift: "#22c55e", weight: "#ef4444",
    thrust: "#eab308", drag: "#e879f9", text: "#dbeafe",
    hud: "#9fb6d9", warn: "#f87171", ok: "#4ade80", accent: "#7dd3fc",
  };

  let canvas, ctx, st, running = false, raf = null, last = 0, keysDown = {}, onExit = null;
  let phase = 0; // wing flap animation phase

  function liftCoeff(a) {
    if (a <= CL_MAX_AOA) return CL0 + CLA * a;
    return Math.max(0.45, CL0 + CLA * CL_MAX_AOA - STALL_DROP * (a - CL_MAX_AOA));
  }
  function forces(s) {
    const cl = liftCoeff(s.alpha);
    const q = 0.5 * RHO * s.v * s.v;
    const lift = q * S_AREA * cl;
    let cd = CD0 + KI * cl * cl;
    if (s.alpha > CL_MAX_AOA) cd += 0.28;
    const drag = q * S_AREA * cd;
    const thrust = Math.max(0, s.power * 620 * Math.max(0.15, 1 - s.v / 420));
    return [lift, drag, thrust];
  }
  function step(dt) {
    const [lift, drag, thrust] = forces(st);
    const g = st.gamma * Math.PI / 180;
    st.v = Math.max(25, st.v + ((thrust - drag - W * Math.sin(g)) / MASS) * dt);
    if (st.v > 5) st.gamma += ((lift - W * Math.cos(g)) / (MASS * st.v)) * 180 / Math.PI * dt;
    st.gamma = Math.max(-30, Math.min(30, st.gamma));
    st.alt += st.v * Math.sin(g) * dt;
    st.vs = st.v * Math.sin(g) * 60;
    st.stall = st.alpha > CL_MAX_AOA;
    st.buffet = st.alpha > CL_MAX_AOA - 3;
    st.cl = liftCoeff(st.alpha);
    st.lift = lift; st.drag = drag; st.thrust = thrust;
    if (st.stall) st.sink += dt; else st.sink = 0;
  }

  function defaultState(mode) {
    return { mode, v: 110 * 1.68781, gamma: 0, alt: 2000, alpha: mode === 3 ? 10 : 1.5,
      power: mode === 2 ? 1 : mode === 3 ? 0.9 : 0.74, vs: 0, stall: false, buffet: false,
      cl: 0, lift: 0, drag: 0, thrust: 0, sink: 0 };
  }

  // ------------------------------------------------ drawing helpers
  function vec(x0, y0, x1, y1, color, width = 3) {
    const ang = Math.atan2(y1 - y0, x1 - x0);
    ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = width;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    const h = 9 + width * 2;
    ctx.beginPath();
    ctx.moveTo(x1 + Math.cos(ang) * h, y1 + Math.sin(ang) * h);
    ctx.lineTo(x1 + Math.cos(ang + 2.6) * h * 0.7, y1 + Math.sin(ang + 2.6) * h * 0.7);
    ctx.lineTo(x1 + Math.cos(ang - 2.6) * h * 0.7, y1 + Math.sin(ang - 2.6) * h * 0.7);
    ctx.closePath(); ctx.fill();
  }
  function txt(s, x, y, color = COLORS.text, size = 15, bold = true) {
    ctx.fillStyle = color; ctx.font = `${bold ? "bold " : ""}${size}px monospace`;
    ctx.fillText(s, x, y);
  }
  function drawPlane(x, y, pitchDeg) {
    const t = pitchDeg * Math.PI / 180;
    ctx.save(); ctx.translate(x, y); ctx.rotate(-t);
    ctx.fillStyle = COLORS.plane;
    ctx.beginPath();
    ctx.moveTo(-46, 2); ctx.lineTo(-30, -6); ctx.lineTo(22, -6); ctx.lineTo(38, -2);
    ctx.lineTo(40, 1); ctx.lineTo(24, 4); ctx.lineTo(-40, 4); ctx.closePath(); ctx.fill();
    // prop
    const pl = 4 + Math.sin(phase * 12) * 14 + 14;
    ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(42, -pl); ctx.lineTo(42, pl); ctx.stroke();
    // wings
    ctx.fillStyle = "#38bdf8";
    ctx.fillRect(-24, 3, 30, 5);
    // tail
    ctx.fillRect(-50, -4, 16, 4);
    // wheels
    ctx.fillStyle = "#94a3b8";
    ctx.beginPath(); ctx.arc(-20, 8, 4, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.arc(8, 8, 4, 0, 7); ctx.fill();
    ctx.restore();
  }
  function arrowLabel(x, y, s, color) {
    ctx.font = "bold 14px monospace"; ctx.fillStyle = color;
    ctx.fillText(s, x, y);
  }

  // ------------------------------------------------ scenes
  function sceneForces(w, h) {
    const scale = 70 / Math.max(st.lift, W, 1);
    const hscale = 70 / Math.max(st.thrust, st.drag, 1);
    const g = st.gamma * Math.PI / 180;
    const px = w / 2, py = h * 0.42;
    drawPlane(px, py, st.alpha + st.gamma);
    // lift: perpendicular to flight path
    const lx = px - Math.sin(g) * st.lift * scale - 14;
    const ly = py - Math.cos(g) * st.lift * scale;
    vec(px - 14, py - 6, lx, ly, COLORS.lift, 4);
    arrowLabel(lx - 10, Math.max(20, ly - 6), `LIFT ${Math.round(st.lift).toLocaleString()} lb`, COLORS.lift);
    // weight
    const wy = py + 6 + W * scale;
    vec(px - 14, py + 6, px - 14, wy, COLORS.weight, 4);
    arrowLabel(px - 10, Math.min(h - 30, wy + 16), `WEIGHT ${W.toLocaleString()} lb`, COLORS.weight);
    // thrust: from the nose
    const nx = px + 44, tx = nx + Math.cos(g) * st.thrust * hscale;
    const ty = py - Math.sin(g) * st.thrust * hscale;
    vec(nx, py, tx, ty, COLORS.thrust, 4);
    arrowLabel(Math.min(w - 130, tx + 6), Math.max(20, ty - 4), `THRUST ${Math.round(st.thrust)} lb`, COLORS.thrust);
    // drag: from the tail backwards
    const dxe = px - 40 - Math.cos(g) * st.drag * hscale;
    const dye = py + Math.sin(g) * st.drag * hscale;
    vec(px - 40, py, dxe, dye, COLORS.drag, 4);
    arrowLabel(Math.max(6, dxe - 90), Math.min(h - 60, dye + 16), `DRAG ${Math.round(st.drag)} lb`, COLORS.drag);

    let status, col;
    if (st.stall) { status = "🚨 STALLED — push the nose down!"; col = COLORS.warn; }
    else {
      const bits = [];
      if (st.thrust > st.drag * 1.05) bits.push("accelerating");
      else if (st.drag > st.thrust * 1.05) bits.push("decelerating");
      if (st.vs > 60) bits.push("climbing (lift > weight)");
      else if (st.vs < -60) bits.push("descending (weight wins)");
      if (st.buffet) bits.push("burbling — stall warning");
      if (Math.abs(st.vs) < 60 && Math.abs(st.lift - W) < 0.06 * W && Math.abs(st.thrust - st.drag) < 0.06 * W && Math.abs(st.gamma) < 1) {
        status = "STEADY, LEVEL FLIGHT — lift = weight, thrust = drag ✔"; col = COLORS.ok;
      } else { status = bits.join(" · ") || "transitional"; col = "#fbbf24"; }
    }
    txt(status, 20, h - 44, col, 16);
    if (st.stall) {
      txt("exceeding the critical AoA — the airflow has separated", 20, h - 62, COLORS.warn, 13, false);
    }
  }

  function sceneStall(w, h) {
    // wing cross-section with relative wind + chord line
    const wx = w * 0.28, wy = h * 0.34;
    const tilt = -Math.min(20, st.alpha) * Math.PI / 180 * 0.9;
    txt("RELATIVE WIND", 20, wy - 46, COLORS.hud, 13, false);
    vec(w + 60, wy - 46 - Math.tan(tilt) * (w - 60), wx - 60, wy - 46, "#9fb6d9", 2);
    ctx.save();
    ctx.translate(wx, wy); ctx.rotate(tilt);
    ctx.fillStyle = "#38bdf8";
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.quadraticCurveTo(90, -26, 180, -2);
    ctx.quadraticCurveTo(90, 12, 0, 0);
    ctx.fill(); ctx.stroke();
    ctx.strokeStyle = "#64748b"; ctx.setLineDash([5, 5]);
    ctx.beginPath(); ctx.moveTo(-10, 0); ctx.lineTo(190, 0); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
    txt("chord line", wx - 10, wy + 26, COLORS.hud, 12, false);
    // separated airflow markers
    if (st.stall) {
      txt("≈≈≈ AIRFLOW SEPARATED — LIFT COLLAPSED ≈≈≈", wx + 4, wy - 34, COLORS.warn, 14);
    } else if (st.buffet) {
      txt("≈≈ burbling — stall warning ≈≈", wx + 4, wy - 34, "#fbbf24", 13, false);
    }
    txt(`ANGLE OF ATTACK: ${st.alpha.toFixed(1)}°`, wx - 10, wy + 52, COLORS.text, 16);

    // CL plot
    const px = w * 0.55, py = h * 0.16, pw = w * 0.4, ph = h * 0.5;
    ctx.strokeStyle = "#334155"; ctx.lineWidth = 1;
    ctx.strokeRect(px, py, pw, ph);
    txt("COEFFICIENT OF LIFT vs ANGLE OF ATTACK", px, py - 8, COLORS.accent, 13);
    const amin = -4, amax = 20, clmax = 2;
    // critical AoA dashed line
    const c16 = px + (CL_MAX_AOA - amin) / (amax - amin) * pw;
    ctx.strokeStyle = COLORS.warn; ctx.setLineDash([4, 4]);
    ctx.beginPath(); ctx.moveTo(c16, py); ctx.lineTo(c16, py + ph); ctx.stroke();
    ctx.setLineDash([]);
    txt(`stall ~${CL_MAX_AOA}°`, c16 + 4, py + 12, COLORS.warn, 12, false);
    // curve
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
    ctx.beginPath();
    for (let a = amin; a <= amax; a += 0.25) {
      const x = px + (a - amin) / (amax - amin) * pw;
      const y = py + ph - liftCoeff(a) / clmax * ph;
      a === amin ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }
    ctx.stroke();
    // ticks
    for (const aa of [0, 8, 16]) {
      const x = px + (aa - amin) / (amax - amin) * pw;
      txt(String(aa), x - 4, py + ph + 14, COLORS.hud, 12, false);
    }
    // live point
    const cx = px + (st.alpha - amin) / (amax - amin) * pw;
    const cy = py + ph - Math.min(st.cl, clmax) / clmax * ph;
    ctx.fillStyle = "#fbbf24";
    ctx.beginPath(); ctx.arc(cx, cy, 6, 0, 7); ctx.fill();
    txt(`CL ${st.cl.toFixed(2)}`, cx + 8, cy - 6, "#fbbf24", 13);
  }

  function scenePFactor(w, h) {
    const pfac = Math.min(1, (st.alpha / 16) * st.power);
    // top view: yaw
    const tx = w * 0.12, ty = h * 0.2;
    txt("SEEN FROM ABOVE", tx, ty - 18, COLORS.text, 14);
    ctx.strokeStyle = COLORS.plane; ctx.lineWidth = 2;
    ctx.strokeRect(tx, ty - 10, 130, 20);
    ctx.fillStyle = COLORS.plane;
    ctx.fillRect(tx + 120, ty - 3, 26, 6);
    const yl = 24 + pfac * 110;
    vec(tx + 150, ty, tx + 150 - yl, ty + 24, COLORS.drag, 4);
    txt(`P-FACTOR YAW: nose pulls LEFT (${Math.round(pfac * 100)}%)`, tx, ty + 58, COLORS.warn, 15);
    txt("correct with RIGHT rudder pressure", tx, ty + 78, COLORS.hud, 13, false);
    // side view: prop disc
    const dx = w * 0.58, dyy = h * 0.24, dr = h * 0.14;
    txt("PROPELLER DISC · SIDE VIEW", dx - 10, dyy - dr - 16, COLORS.text, 14);
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.ellipse(dx, dyy, 24, dr, 0, 0, 7); ctx.stroke();
    const bl = 14 + pfac * (dr - 12);
    // down-going blade (right side)
    vec(dx + 10, dyy - bl / 2, dx + 10, dyy + bl / 2 + 6, COLORS.thrust, 3);
    // up-going blade (left side)
    vec(dx - 10, dyy + bl / 3, dx - 10, dyy - bl / 3, "#9fb6d9", 2);
    txt(`▼ down-going blade → MORE thrust`, dx - 14, dyy + dr + 26, COLORS.thrust, 13, false);
    txt(`▲ up-going blade → less thrust`, dx - 14, dyy + dr + 44, COLORS.hud, 13, false);
    txt(`asymmetric thrust: ${Math.round(pfac * 100)}%`, dx - 14, dyy + dr + 62, COLORS.accent, 14);
    // other tendencies
    txt("other left-turning tendencies:", 20, h * 0.62, COLORS.hud, 13, false);
    txt(" torque → rolls right", 30, h * 0.62 + 18, COLORS.hud, 13, false);
    txt(" slipstream → spirals back along the fuselage", 30, h * 0.62 + 36, COLORS.hud, 13, false);
    txt(" gyroscopic precession → tailwheel raise (taildraggers)", 30, h * 0.62 + 54, COLORS.hud, 13, false);
  }

  // ------------------------------------------------ main render + loop
  function frame() {
    if (!running) return;
    const w = canvas.width, h = canvas.height;
    step(1 / 30);
    phase += 1 / 30;
    // bg
    ctx.fillStyle = COLORS.bg; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = COLORS.sky; ctx.fillRect(0, 0, w, h * 0.75);
    ctx.fillStyle = COLORS.ground; ctx.fillRect(0, h * 0.78, w, h * 0.22);
    txt(st.mode === 1 ? "THE FOUR FORCES" : st.mode === 2 ? "ANGLE OF ATTACK & THE STALL" : "P-FACTOR & LEFT-TURNING TENDENCIES",
        20, 26, COLORS.accent, 17);
    if (st.mode === 1) sceneForces(w, h);
    else if (st.mode === 2) sceneStall(w, h);
    else scenePFactor(w, h);
    // HUD
    txt(`SPEED ${(st.v * KT).toFixed(0)} kt   ALT ${Math.round(st.alt).toLocaleString()} ft   VSI ${st.vs >= 0 ? "+" : ""}${Math.round(st.vs)} fpm   AOA ${st.alpha.toFixed(1)}°   PWR ${Math.round(st.power * 100)}%`,
        20, h - 14, COLORS.text, 15);
    const hint = st.mode === 1 ? "←/→ pitch (AoA) · ↑/↓ power" : st.mode === 2 ? "↑/↓ angle of attack" : "↑/↓ power · ←/→ AoA";
    txt(hint + "   ·   1/2/3 scenes   SPACE reset   Q back", 20, h - 64, "#64748b", 12, false);
  }

  let t0 = 0;
  function key(e) {
    const s = st;
    const up = e.key === "ArrowUp", down = e.key === "ArrowDown";
    const left = e.key === "ArrowLeft", right = e.key === "ArrowRight";
    if (up) { if (s.mode === 2) s.alpha = Math.min(24, s.alpha + 0.5); else s.power = Math.min(1, s.power + 0.05); }
    if (down) { if (s.mode === 2) s.alpha = Math.max(-4, s.alpha - 0.5); else s.power = Math.max(0, s.power - 0.05); }
    if (right) s.alpha = Math.min(24, s.alpha + 0.5);
    if (left) s.alpha = Math.max(-4, s.alpha - 0.5);
    if (["1", "2", "3"].includes(e.key)) { const m = defaultState(+e.key); Object.assign(s, m); s.mode = +e.key; }
    if (e.key === " ") Object.assign(s, defaultState(s.mode), { mode: s.mode });
    e.preventDefault();
  }
  function defaultState(mode) {
    return { mode, v: 110 * 1.68781, gamma: 0, alt: 2000, alpha: mode === 3 ? 10 : 1.5,
      power: mode === 2 ? 1 : mode === 3 ? 0.9 : 0.74, vs: 0, stall: false, buffet: false,
      cl: 0, lift: 0, drag: 0, thrust: 0, sink: 0 };
  }

  function start(canvasEl, mode, exitCb) {
    canvas = canvasEl; onExit = exitCb;
    canvas.width = Math.min(960, canvas.clientWidth || 960);
    canvas.height = 540;
    ctx = canvas.getContext("2d");
    st = defaultState(mode); t0 = Date.now();
    running = true; phase = 0;
    last = performance.now();
    const loop = (now) => {
      if (!running) return;
      const dt = Math.min(0.12, (now - last) / 1000); last = now;
      // held keys
      if (keysDown["ArrowUp"]) key({ key: "ArrowUp", preventDefault() {} });
      if (keysDown["ArrowDown"]) key({ key: "ArrowDown", preventDefault() {} });
      if (keysDown["ArrowRight"]) key({ key: "ArrowRight", preventDefault() {} });
      if (keysDown["ArrowLeft"]) key({ key: "ArrowLeft", preventDefault() {} });
      step(dt);
      frame();
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
  }
  function stop() {
    running = false;
    if (raf) cancelAnimationFrame(raf);
    if (onExit) onExit();
  }
  function keyDown(k) { keysDown[k] = true; }
  function keyUp(k) { keysDown[k] = false; }

  // expose key names for App routing
  function key(e) { /* arrow state is managed via keyDown/keyUp */ }
  let keyHandler = null;

  return {
    start, stop,
    key: (e) => { if (e.key === "ArrowUp") keyDown("ArrowUp"); else if (e.key === "ArrowDown") keyDown("ArrowDown"); else if (e.key === "ArrowRight") keyDown("ArrowRight"); else if (e.key === "ArrowLeft") keyDown("ArrowLeft"); },
    keyDown, keyUp,
  };
})();
