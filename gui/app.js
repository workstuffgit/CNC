/* CNC Studio: GUI layout mockup.
 * Everything here is static demo data. Nothing talks to the PC service or the RP2350 yet.
 * Wiring plan: replace the demo state / draw functions with calls to the Python service (REST + WebSocket).
 */
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

/* ------------------------------------------------------------------ */
/* Small HTML builders                                                 */
/* ------------------------------------------------------------------ */
const dec = step => (String(step).split('.')[1] || '').length;
const fmt = (v, step) => Number(v).toFixed(dec(step));
const sl = (label, min, max, val, unit = '', step = 1) =>
  `<div class="row sl"><label>${label}</label><input type="range" min="${min}" max="${max}" step="${step}" value="${val}" data-unit="${unit}"><output>${fmt(val, step)}${unit}</output></div>`;
const num = (label, val, unit = '', step = 'any') =>
  `<div class="row"><label>${label}</label><span class="inp"><input type="number" value="${val}" step="${step}"><i>${unit}</i></span></div>`;
const numId = (label, val, unit, step, id) =>
  `<div class="row"><label>${label}</label><span class="inp"><input type="number" id="${id}" value="${(+val).toFixed(1)}" step="${step}"><i>${unit}</i></span></div>`;
/* image box on the bed (mm, y = bottom edge) and the real-size picks (u,v = 0..1 of the image, v = 0 at top) */
const BOX = { laser: { x: 60, y: 60, w: 200, h: 266.7 }, pen: { x: 70, y: 62, w: 135, h: 180 } };
const CAL = { laser: { X: [], Y: [] }, pen: { X: [], Y: [] } };
const txt = (label, val) => `<div class="row"><label>${label}</label><input type="text" value="${val}"></div>`;
const sel = (label, opts, i = 0) =>
  `<div class="row"><label>${label}</label><select>${opts.map((o, k) => `<option${k === i ? ' selected' : ''}>${o}</option>`).join('')}</select></div>`;
const selOnly = (opts, i = 0) => `<select>${opts.map((o, k) => `<option${k === i ? ' selected' : ''}>${o}</option>`).join('')}</select>`;
const chk = (label, on = false) => `<label class="chk"><input type="checkbox"${on ? ' checked' : ''}>${label}</label>`;
const seg = (opts, i = 0, group = '', cls = '') =>
  `<div class="seg ${cls}"${group ? ` data-group="${group}"` : ''}>${opts.map((o, k) => `<button data-i="${k}" class="${k === i ? 'on' : ''}">${o}</button>`).join('')}</div>`;
const segRow = (label, opts, i = 0, group = '') => `<div class="row"><label>${label}</label>${seg(opts, i, group)}</div>`;
const btn = (t, cls = '', attr = '') => `<button class="btn ${cls}" ${attr}>${t}</button>`;
const sec = (title, body, open = true, badge = '') =>
  `<details class="sec"${open ? ' open' : ''}><summary>${title}${badge ? `<span class="badge pill">${badge}</span>` : ''}</summary><div class="secb">${body}</div></details>`;
const pane = (group, i, body, on = false) => `<div data-pane="${group}:${i}" class="${on ? 'show' : ''}">${body}</div>`;
const card = (title, body, style = '') => `<div class="card" style="${style}"><h3>${title}</h3>${body}</div>`;
const xyz = (label, v, unit = 'mm', id = '') =>
  `<div class="row"><label>${label}</label><div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px">${['X', 'Y', 'Z'].map((a, k) => `<span class="inp"><i>${a}</i><input type="number"${id ? ` id="${id}-${a.toLowerCase()}"` : ''} value="${v[k]}"></span>`).join('')}</div></div>`;

const textTool = () => sec('Text', `
  <textarea rows="2">Hello world</textarea>
  ${sel('Font', ['Segoe Script', 'Arial', 'Georgia', 'Hershey Sans (single line)', 'Hershey Script (single line)', 'Consolas', 'Load TTF / OTF…'])}
  ${num('Size (cap height)', 24, 'mm', 0.5)}
  ${segRow('Style', ['Outline', 'Fill', 'Single line'])}
  ${sl('Letter spacing', -20, 50, 0, '%')}
  ${sl('Line spacing', 80, 250, 120, '%')}
  ${segRow('Align', ['Left', 'Centre', 'Right'])}
  ${num('Fill spacing', 0.4, 'mm', 0.05)}
  ${sl('Fill angle', 0, 180, 45, '°')}
  <div class="btnrow fill">${btn('Add to page', 'primary')}${btn('Update selected')}</div>`, false);

/* ------------------------------------------------------------------ */
/* MACHINE tab                                                         */
/* ------------------------------------------------------------------ */
function leds() {
  return `<div class="leds" id="ledsBox">${['X−', 'X+', 'Y−', 'Y+', 'Z−', 'Z+'].map(n => `<div class="led" data-led="${n}"><i></i>${n} limit</div>`).join('')}
  <div class="led okk" data-led="estop"><i></i>E-stop</div><div class="led okk" data-led="encl"><i></i>Enclosure</div></div>`;
}
function viewMachine() {
  const axisRow = (a, pitch, cpr, feed, acc) => `<tr><td><b>${a}</b></td>
    <td><input type="number" value="200"></td><td>${selOnly(['1', '2', '4', '8', '16', '32', '64'], 4)}</td>
    <td><input type="number" value="${pitch}"></td><td><input type="number" value="${cpr}"></td>
    <td><input type="number" value="${feed}"></td><td><input type="number" value="${acc}"></td>
    <td style="text-align:center"><input type="checkbox"${a === 'Y' ? ' checked' : ''}></td><td style="text-align:center"><input type="checkbox"></td>
    <td class="num">${(200 * 16 / pitch).toFixed(1)}</td><td class="num">${(200 * 16 / pitch * feed / 60 / 1000).toFixed(1)}</td></tr>`;
  const swRow = (n, home) => `<tr><td>${n}</td><td>${selOnly(['NC (recommended)', 'NO'])}</td><td style="text-align:center"><input type="radio" name="h${n[0]}"${home ? ' checked' : ''}></td><td><span class="led" style="display:inline-flex"><i></i>open</span></td></tr>`;
  return `
  <div class="left">
    ${sec('Machine profiles', `
      <div class="list">
        <div class="li sel"><span class="ico op">R</span><div class="grow"><div>Bench router</div><div class="meta">600 × 400 × 120 mm · 3 heads</div></div></div>
        <div class="li"><span class="ico op">L</span><div class="grow"><div>Small laser table</div><div class="meta">400 × 400 × 60 mm · 2 heads</div></div></div>
      </div>
      <div class="btnrow fill">${btn('+ New', 'primary')}${btn('Copy')}${btn('Rename')}${btn('Delete', 'danger')}</div>
      <div class="btnrow fill">${btn('Import…')}${btn('Export…')}</div>
      <div class="hint">Each XYZ table gets its own profile. Its heads and tool library are stored with it.</div>`)}
    ${sec('Input test (live)', `${leds()}<div class="hint">Press each switch by hand. Its light must change. A light that's always on means a wrong NC/NO setting or broken wiring.</div>`)}
    ${sec('Connection', `
      ${sel('Port', ['COM5: RP2350 CNC', 'COM3: USB serial', 'Simulator'])}
      ${chk('Connect automatically on start', true)}
      ${chk('Push this profile to the RP2350 on connect', true)}
      <div class="btnrow fill">${btn('Rescan ports')}${btn('Send config now')}</div>
      <div class="kv"><span>Firmware</span><span>0.1.0</span><span>Protocol</span><span>1</span><span>Queue</span><span>1024 slices</span><span>Slice</span><span>1000 µs</span></div>`, false)}
  </div>
  <div class="center form-center">
    <div class="page-title"><h2>Machine profile: Bench router</h2><span class="spacer"></span>${btn('Revert')}${btn('Save', 'primary')}</div>
    <div class="grid2">
      ${card('General', `${txt('Name', 'Bench router')}${xyz('Work area', [600, 400, 120])}${segRow('Units', ['mm', 'inch'])}
        <div class="row"><label>Notes</label><textarea rows="2">Ball screws 1605, NEMA23, DM542 drivers</textarea></div>`)}
      ${card('Parking & soft limits', `${xyz('Park position', [0, 400, 115])}${chk('Soft limits: refuse jobs outside the work area', true)}
        ${chk('Soft limits while jogging', true)}${num('Soft-limit margin', 1, 'mm', 0.1)}`)}
      ${card('Axes', `<table class="t"><thead><tr><th>Axis</th><th>Motor steps/rev</th><th>Microsteps</th><th>Ball-screw pitch (mm)</th><th>Encoder counts/rev (×4)</th>
        <th>Max feed (mm/min)</th><th>Accel (mm/s²)</th><th>DIR invert</th><th>Enc. invert</th><th>Steps/mm</th><th>Max step rate (kHz)</th></tr></thead>
        <tbody>${axisRow('X', 5, 4000, 6000, 500)}${axisRow('Y', 5, 4000, 6000, 500)}${axisRow('Z', 4, 4000, 1500, 250)}</tbody></table>
        <div class="hint">Steps/mm = steps/rev × microsteps ÷ pitch. Keep the step-rate column below what your drivers accept.</div>`, 'grid-column:1/-1')}
      ${card('Limit switches', `<table class="t"><thead><tr><th>Switch</th><th>Type</th><th>Home here</th><th>Now</th></tr></thead><tbody>
        ${swRow('X− (min)', true)}${swRow('X+ (max)')}${swRow('Y− (min)', true)}${swRow('Y+ (max)')}${swRow('Z− (min)')}${swRow('Z+ (max)', true)}</tbody></table>
        ${sel('E-stop type', ['NC (recommended)', 'NO'])}${sel('Enclosure switch', ['NC (recommended)', 'NO', 'Not fitted (laser blocked)'])}`)}
      ${card('Homing (run by the PC)', `<div class="row"><label>Order</label><div><b>Z → Y → X</b> <span class="hint">(fixed)</span></div></div>
        ${segRow('Method', ['Switches (SEEK)', 'Manual: jog + Set home'])}
        ${num('Fast seek', 1500, 'mm/min')}${num('Slow seek', 100, 'mm/min')}${num('Back-off', 3, 'mm', 0.1)}${num('Pull-off after home', 2, 'mm', 0.1)}
        ${num('Max seek travel', 650, 'mm')}${xyz('Home position', [0, 0, 120])}
        ${chk('Require homing before a job', true)}${chk('Home automatically after connect')}`)}
      ${card('Closed loop (encoders)', `${num('Follow tolerance', 0.05, 'mm', 0.01)}<div class="hint">= 32 steps on X/Y. Above this the RP2350 adds correction steps.</div>
        ${num('Fault threshold', 0.5, 'mm', 0.01)}${num('Correction tries', 3, '', 1)}${num('Time per try', 50, 'ms', 1)}
        ${sl('Correction speed', 1, 25, 10, '% of max', 1)}`)}
      ${card('Driver signals', `${num('STEP pulse width', 2.5, 'µs', 0.1)}${num('DIR setup time', 5, 'µs', 0.5)}
        ${segRow('Driver EN', ['Active low', 'Active high'])}
        <div class="hint">Fit the GP8 pull resistor so the drivers are disabled while the RP2350 is in reset.</div>
        ${chk('Disable drivers when idle')}${num('Idle disable after', 30, 's', 1)}`)}
      ${card('Motion planner', `${segRow('Profile', ['Trapezoid', 'S-curve'])}${num('Junction deviation', 0.02, 'mm', 0.005)}
        ${num('Arc tolerance', 0.002, 'mm', 0.001)}${num('Hold / stop ramp', 200, 'ms', 10)}
        <div class="btnrow">${btn('Auto (≥ v/a = 200 ms)', 'sm')}</div>
        ${num('Prefill before start', 200, 'slices', 10)}`)}
      ${card('Safety & watchdogs', `${num('Job watchdog', 500, 'ms', 10)}${num('Jog watchdog', 200, 'ms', 10)}
        ${chk('Laser allowed on this machine', true)}${chk('Spindle allowed on this machine', true)}
        <div class="okbox">Hardware laser gate fitted: laser EN = MCU EN · E-stop OK · enclosure closed.</div>`)}
      ${card('Laser output', `${num('PWM frequency', 5000, 'Hz', 100)}${sl('Max PWM duty', 10, 100, 100, '%')}${chk('Invert PWM')}`)}
    </div>
  </div>`;
}

/* ------------------------------------------------------------------ */
/* HEADS tab                                                           */
/* ------------------------------------------------------------------ */
function headPage(type) {
  const bits = [
    ['6 mm flat 2F', 'Flat end mill', 6, '–', 2, 1800, 500, 2, 40],
    ['3.175 mm flat', 'Flat end mill', 3.175, '–', 2, 1200, 300, 1, 40],
    ['60° V-bit', 'V-bit', 12.7, 60, 2, 1500, 400, 1.5, 20],
    ['90° V-bit', 'V-bit', 12.7, 90, 2, 1500, 400, 2, 20],
    ['6 mm ball nose', 'Ball nose', 6, '–', 2, 1500, 400, 1, 15],
    ['30° engraver 0.2', 'Engraving', 3.175, 30, 1, 800, 200, 0.3, 10],
  ];
  const bitRow = (b, k) => `<tr class="${k === 0 ? 'sel' : ''}"><td><input type="text" value="${b[0]}"></td>
    <td>${selOnly(['Flat end mill', 'Ball nose', 'V-bit', 'Engraving', 'Down-cut', 'Compression', 'Surfacing'], ['Flat end mill', 'Ball nose', 'V-bit', 'Engraving'].indexOf(b[1]))}</td>
    ${b.slice(2).map(v => `<td><input type="${v === '–' ? 'text' : 'number'}" value="${v}"></td>`).join('')}</tr>`;
  const mats = [['Plywood (birch)', 3, 'Cut', 100, 300, 2], ['Plywood (birch)', 3, 'Engrave', 35, 3000, 1], ['MDF', 3, 'Cut', 100, 250, 3], ['Leather', 2, 'Engrave', 20, 4000, 1], ['Paper / card', 0.3, 'Cut', 40, 1500, 1]];
  const lists = {
    router: [['Makita RT0701', '6 bits in library']],
    laser: [['10 W diode', '5 kHz PWM · 5 presets'], ['2 W diode (fine engrave)', '5 kHz PWM']],
    pen: [['0.5 mm fineliner', 'black'], ['Ballpoint', 'blue']],
  };
  const label = { router: 'Router', laser: 'Laser', pen: 'Pen' }[type];
  const editors = {
    router: `<div class="grid2">
      ${card('General', `${txt('Name', 'Makita RT0701')}${num('Offset X (from spindle centre)', 0, 'mm', 0.01)}${num('Offset Y', 0, 'mm', 0.01)}`)}
      ${card('Spindle (on / off only)', `${num('Spin-up wait', 3, 's', 0.5)}${num('Spin-down wait', 5, 's', 0.5)}
        ${chk('Ask to confirm before spindle on', true)}<div class="hint">Speed is set on the router's own dial. The RP2350 only switches the relay or SSR.</div>`)}
      ${card('Tool library (bits)', `<table class="t"><thead><tr><th>Name</th><th>Type</th><th>Ø (mm)</th><th>V angle (°)</th><th>Flutes</th><th>Feed (mm/min)</th><th>Plunge (mm/min)</th><th>Depth/pass (mm)</th><th>Step-over (%)</th></tr></thead>
        <tbody>${bits.map(bitRow).join('')}</tbody></table>
        <div class="btnrow">${btn('+ Add bit', 'primary')}${btn('Duplicate')}${btn('Delete', 'danger')}<span class="spacer"></span>${btn('Import library…')}${btn('Export library…')}</div>`, 'grid-column:1/-1')}
    </div>`,
    laser: `<div class="grid2">
      ${card('General', `${txt('Name', '10 W diode')}${num('Offset X (from spindle centre)', 32.5, 'mm', 0.01)}${num('Offset Y', -4, 'mm', 0.01)}`)}
      ${card('Power', `${num('Rated optical power', 10, 'W', 0.5)}${sl('Min power (fires above)', 0, 20, 2, '%')}${sl('Max power limit', 10, 100, 100, '%')}
        ${num('PWM frequency (override)', 5000, 'Hz', 100)}${chk('Scale power with speed (even burn)', true)}`)}
      ${card('Focus', `${num('Focus height Z', 42.0, 'mm', 0.1)}<div class="btnrow">${btn('Use current Z')}${btn('Burn focus test ramp')}</div>`)}
      ${card('Defaults', `${num('Engrave speed', 3000, 'mm/min')}${num('Travel speed', 6000, 'mm/min')}${num('Line interval', 0.1, 'mm', 0.01)}${num('Overscan', 3, 'mm', 0.5)}`)}
      ${card('Material presets', `<table class="t"><thead><tr><th>Material</th><th>Thick (mm)</th><th>Mode</th><th>Power (%)</th><th>Speed (mm/min)</th><th>Passes</th></tr></thead>
        <tbody>${mats.map(m => `<tr><td><input type="text" value="${m[0]}"></td><td><input type="number" value="${m[1]}"></td><td>${selOnly(['Cut', 'Engrave', 'Score'], ['Cut', 'Engrave'].indexOf(m[2]))}</td><td><input type="number" value="${m[3]}"></td><td><input type="number" value="${m[4]}"></td><td><input type="number" value="${m[5]}"></td></tr>`).join('')}</tbody></table>
        <div class="btnrow">${btn('+ Add preset', 'primary')}${btn('Delete', 'danger')}</div>`, 'grid-column:1/-1')}
    </div>`,
    pen: `<div class="grid2">
      ${card('General', `${txt('Name', '0.5 mm fineliner')}<div class="row"><label>Colour</label><input type="color" value="#111827"></div>
        ${num('Line width', 0.5, 'mm', 0.05)}${num('Offset X (from spindle centre)', -28, 'mm', 0.01)}${num('Offset Y', 0, 'mm', 0.01)}`)}
      ${card('Pen height (Z stepper)', `${num('Z touch (on paper)', 12.40, 'mm', 0.05)}<div class="btnrow">${btn('Use current Z')}${btn('Jog down to find it…')}</div>
        ${num('Lift height above touch', 3, 'mm', 0.5)}${num('Z down speed', 600, 'mm/min')}${num('Z up speed', 1200, 'mm/min')}${num('Dwell after pen down', 30, 'ms', 5)}`)}
      ${card('Speeds', `${num('Draw speed', 3000, 'mm/min')}${num('Travel speed (pen up)', 6000, 'mm/min')}${sl('Corner slow-down', 0, 100, 40, '%')}
        <div class="btnrow">${btn('Test: draw a 10 mm square')}</div>`)}
    </div>`,
  };
  return `
  <div class="left">
    ${sec(`${label} heads (Bench router)`, `<div class="list">${lists[type].map((h, k) => `<div class="li${k ? '' : ' sel'}"><span class="ico ${type}">${type[0].toUpperCase()}</span><div class="grow"><div>${h[0]}</div><div class="meta">${h[1]}</div></div></div>`).join('')}</div>
      <div class="btnrow fill" style="margin-top:8px">${btn(`+ New ${label.toLowerCase()} head`, 'primary')}${btn('Copy')}${btn('Delete', 'danger')}</div>
      <div class="btnrow fill">${btn('Set as the fitted head', '', `data-fit="${type}"`)}</div>
      <div class="hint">Heads belong to the selected machine. The fitted head is also shown in the top bar (no auto-detect).</div>`)}
  </div>
  <div class="center form-center">
    <div class="page-title"><h2>${label} head: ${lists[type][0][0]}</h2><span class="spacer"></span>${btn('Revert')}${btn('Save', 'primary')}</div>
    ${editors[type]}
  </div>`;
}
const subtabs = (v, tabs) => `<div class="subtabs">${tabs.map((t, k) => `<button data-subtab="${v}:${t[0]}" class="${k ? '' : 'on'}">${t[1]}</button>`).join('')}</div>`;
const sub = (v, id, html, on = false) => `<div class="sub${on ? ' show' : ''}" data-sub="${v}:${id}">${html}</div>`;


/* ------------------------------------------------------------------ */
/* CNC tab                                                             */
/* ------------------------------------------------------------------ */
const bitOpts = ['6 mm flat 2F', '3.175 mm flat', '60° V-bit', '90° V-bit', '6 mm ball nose', '30° engraver 0.2'];
const OPS = [ // operations in the list: type index (Profile, Pocket, Engrave, V-carve, Relief) + their own depth
  { type: 0, depth: 18.5, dpp: 2 }, { type: 1, depth: 6, dpp: 2 }, { type: 3, depth: 6, dpp: 1.5 }, { type: 4, depth: 4, dpp: 1 }];
let curOp = 0;
function viewCnc() {
  const li = (k, t, meta) => `<div class="li${k ? '' : ' sel'}" data-op="${k}"><span class="ico op">${k + 1}</span><div class="grow"><div>${t}</div><div class="meta">${meta}</div></div><div class="act">${btn('↑', 'sm')}${btn('↓', 'sm')}${btn('✕', 'sm')}</div></div>`;
  return `
  <div class="left">
    ${sec('Import', `<div class="btnrow fill">${btn('G-code')}${btn('SVG')}${btn('DXF')}${btn('Image')}${btn('Text')}</div>
      <div class="drop">Drop .nc .gcode .svg .dxf .png .jpg files here</div>
      <div class="file">sign-outline.svg <span>3 shapes</span></div>
      <div class="file">portrait.png <span>600 × 800 px</span></div>
      <div class="hint">A G-code file skips CAM and goes straight to the sender (G-code view).</div>`)}
    ${sec('Image', `${sel('Image', ['portrait.png'])}
      ${segRow('Use image as', ['Relief (depth)', 'Trace to shapes'], 0, 'cncimg')}
      ${pane('cncimg', 0, `<div class="hint">Brightness sets the cut depth. Add a <b>Relief</b> operation and set its depth under <b>Cut depth</b>.</div>`, true)}
      ${pane('cncimg', 1, `${sl('Threshold', 0, 255, 128)}${sl('Smoothing', 0, 10, 2)}${sl('Ignore specks under', 0, 20, 2, ' mm²')}${chk('Outer outline only')}
        <div class="btnrow fill">${btn('Trace → shapes', 'primary')}</div><div class="hint">The traced shapes can then get Profile, Pocket, Engrave or V-carve.</div>`)}
      <div class="row"><label>Size</label><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px"><span class="inp"><i>W</i><input type="number" value="60"></span><span class="inp"><i>H</i><input type="number" value="80"></span></div></div>
      ${btn('Open image lab ↗', 'wide', 'data-openlab')}`)}
    ${sec('Stock & zero', `${xyz('Stock size', [360, 240, 18], 'mm', 'stock')}${sel('Material', ['Pine', 'Oak', 'Birch plywood', 'MDF', 'Acrylic', 'Aluminium (light)'], 1)}
      ${segRow('Z zero', ['Top of stock', 'Machine bed'])}
      <div class="row"><label>XY origin</label><div style="display:flex;gap:10px;align-items:center"><div class="origin" id="originPick">${[...Array(9)].map((_, k) => `<span data-o="${k}" class="${k === 6 ? 'on' : ''}"></span>`).join('')}</div><span class="hint">bottom-left<br>of the stock</span></div></div>
      ${num('Safe Z (rapids)', 5, 'mm', 0.5)}${num('Retract between passes', 2, 'mm', 0.5)}`)}
    ${sec('Operations', `<div class="list" id="opList">
        ${li(0, 'Profile: outside', 'Frame · 6 mm flat · 4 tabs')}${li(1, 'Pocket', 'Circle · 6 mm flat')}${li(2, 'V-carve', '"OAK" · 60° V-bit')}${li(3, 'Relief from image', 'portrait.png · 6 mm ball nose')}
      </div>
      <div class="btnrow fill" style="margin-top:6px">${btn('+ Profile')}${btn('+ Pocket')}${btn('+ Engrave')}</div>
      <div class="btnrow fill">${btn('+ V-carve')}${btn('+ Relief (image)')}</div>`, true, '4')}
    ${sec('Operation settings', `${txt('Name', 'Frame cut-out')}
      ${segRow('Type', ['Profile', 'Pocket', 'Engrave', 'V-carve', 'Relief'], 0, 'cncop')}
      <div class="row"><label>Shapes</label><div style="display:flex;gap:6px;align-items:center"><span>1 selected</span>${btn('Use selection', 'sm')}</div></div>
      ${pane('cncop', 0, `${sel('Bit', bitOpts)}${segRow('Cut side', ['Outside', 'Inside', 'On line'])}
        ${chk('Holding tabs', true)}${num('Tab count', 4, '', 1)}${num('Tab width', 8, 'mm', 0.5)}${num('Tab height', 3, 'mm', 0.5)}
        ${sel('Lead-in', ['None', 'Arc', 'Ramp along path'], 2)}${num('Finishing allowance', 0.3, 'mm', 0.05)}`, true)}
      ${pane('cncop', 1, `${sel('Bit', bitOpts)}${segRow('Strategy', ['Offset', 'Raster'])}${sl('Step-over', 10, 90, 40, '%')}
        ${sl('Raster angle', 0, 180, 0, '°')}${chk('Finishing pass on walls', true)}${chk('Leave islands')}`)}
      ${pane('cncop', 2, `${sel('Bit', bitOpts, 5)}<div class="hint">Follows the line centre at the cut depth.</div>`)}
      ${pane('cncop', 3, `${sel('V-bit', bitOpts, 2)}${sel('Flat clearing bit', ['None', ...bitOpts.slice(0, 2)])}
        <div class="hint">Cut depth = the deepest the V-bit may go. Wider areas are cleared flat at that depth.</div>`)}
      ${pane('cncop', 4, `${sel('Image', ['portrait.png'])}${segRow('Deepest where', ['Dark', 'Light'])}
        ${sl('Depth curve', 0.3, 3, 1, '', 0.05)}${sl('Flatten below', 0, 50, 5, '%')}<div class="hint">Areas lighter than this stay at the surface.</div>
        ${sl('Smoothing', 0, 10, 2)}${sel('Finishing bit', bitOpts, 4)}${sl('Finishing step-over', 2, 50, 10, '%')}
        ${segRow('Raster', ['Along X', 'Along Y', 'X then Y'])}${chk('Roughing pass first', true)}${sel('Roughing bit', bitOpts, 0)}${num('Leave for finishing', 0.5, 'mm', 0.1)}
        <div class="depthlegend"><span>surface</span><i></i><span id="relLegend">4.0 mm deep</span></div>`)}
      ${num('Feed', 1800, 'mm/min')}${num('Plunge', 500, 'mm/min')}${segRow('Direction', ['Climb', 'Conventional'])}`)}
    ${sec('Cut depth', `${numId('Start depth', 0, 'mm', 0.1, 'cnc-start')}${numId('Cut depth', 18.5, 'mm', 0.1, 'cnc-depth')}
      <div class="row sl"><label></label><input type="range" id="cnc-depthsl" min="0" max="30" step="0.1" value="18.5"><output></output></div>
      <div class="btnrow fill">${btn('= stock', 'sm', 'data-depth="stock"')}${btn('Through +0.5', 'sm', 'data-depth="through"')}${btn('From current Z', 'sm', 'data-depth="z"')}</div>
      ${numId('Depth per pass', 2, 'mm', 0.1, 'cnc-dpp')}
      <label class="chk"><input type="checkbox" id="cnc-even" checked>Split into equal passes</label>
      <div id="cnc-passes"></div>
      <canvas id="cnc-depthcv" class="depthcv"></canvas>
      <div class="hint"><b>From current Z:</b> jog the bit down to the depth you want (work Z0 = top of stock), then press it.</div>`, true, '<span id="depthBadge">18.5 mm</span>')}
    ${textTool()}
    <div class="sticky-actions"><div class="btnrow fill">${btn('Generate toolpaths', 'primary big')}</div>
      <div class="btnrow fill">${btn('Export G-code…')}${btn('Send to machine ▸', 'ok')}</div></div>
  </div>
  <div class="center">
    <div class="stage">
      <div class="toolbar">
        ${tools(['↖|Select', '✥|Move', '⟳|Rotate', '⤡|Scale', '⇋|Mirror', '|', 'T|Text', '▭|Rectangle', '◯|Circle', '⌖|Edit nodes', '|', '＋|Zoom in', '－|Zoom out', '⤢|Fit', '|', '↶|Undo', '↷|Redo'])}
        <span class="spacer"></span>${seg(['Design', 'Toolpaths', '3D', 'G-code'], 1, 'cncview')}
      </div>
      <div class="canvaswrap"><canvas id="cv-cnc"></canvas>${gcodeList()}
        <span class="overlay-tag">Work area 600 × 400 mm · stock 360 × 240 × 18 mm · Router</span>
        <span class="headwarn" data-need="router"></span></div>
      <div class="viewbar">
        ${['Grid', 'Stock', 'Shapes', 'Image', 'Toolpaths', 'Travel moves', 'Tabs'].map(n => `<label><input type="checkbox" checked>${n}</label>`).join('')}
        <span class="spacer"></span><label>Simulate <input type="range" min="0" max="100" value="35" id="simCnc"></label>
        <span>Est. <b>31 min 40 s</b> · cut 24.9 m · 4 ops</span>
      </div>
    </div>
  </div>`;
}

/* ---------- Cut depth: passes read-out, side-view sketch, quick buttons ---------- */
const stockT = () => +($('#stock-z')?.value) || 18;
function depthUI(from) {
  const d = $('#cnc-depth'), s = $('#cnc-depthsl');
  if (from === 'sl') d.value = (+s.value).toFixed(1); else s.value = d.value;
  s.nextElementSibling.textContent = (+s.value).toFixed(1) + ' mm';
  const start = +$('#cnc-start').value || 0, depth = +d.value || 0, dpp = +$('#cnc-dpp').value || 1, T = stockT();
  OPS[curOp].depth = depth; OPS[curOp].dpp = dpp;
  const total = Math.max(0, depth - start), n = Math.max(1, Math.ceil(total / dpp - 1e-9));
  const even = $('#cnc-even').checked, each = even ? total / n : dpp;
  const levels = []; for (let k = 1; k <= n; k++) levels.push(start + (k === n ? total : each * k));
  const box = $('#cnc-passes');
  let html = `<b>${total.toFixed(2)} mm</b> in <b>${n}</b> pass${n > 1 ? 'es' : ''} of ${even ? each.toFixed(2) + ' mm' : `${dpp} mm${total % dpp > 1e-6 ? ` (last ${(total - dpp * (n - 1)).toFixed(2)} mm)` : ''}`}`;
  let cls = 'okbox';
  if (depth > T + 1e-6) { cls = 'warnbox'; html += `<br>Goes ${(depth - T).toFixed(1)} mm into the spoilboard (stock is ${T} mm).`; }
  if (OPS[curOp].type === 4 && $('#relLegend')) $('#relLegend').textContent = depth.toFixed(1) + ' mm deep';
  box.className = cls; box.innerHTML = html;
  $('#depthBadge').textContent = depth.toFixed(1) + ' mm';
  drawDepth(start, depth, levels, T);
  if (OPS[curOp].type === 4) draw('cnc');
}
function drawDepth(start, depth, levels, T) {
  const cv = $('#cnc-depthcv'); if (!cv || !cv.offsetParent) return;
  const [c, W, H] = setup(cv), top = 14, sp = 6, max = Math.max(T + sp, depth + 2), s = (H - top - 6) / max;
  const Y = z => top + z * s, x0 = 34, x1 = W - 8;
  c.fillStyle = '#4a3a28'; c.fillRect(x0, Y(0), x1 - x0, T * s); c.strokeStyle = '#8b6b47'; c.strokeRect(x0, Y(0), x1 - x0, T * s);
  c.fillStyle = '#2a2f37'; c.fillRect(x0, Y(T), x1 - x0, sp * s);
  c.fillStyle = '#8a94a2'; c.font = '10px Segoe UI'; c.fillText('stock', x0 + 4, Y(0) + 11); c.fillText('spoilboard', x0 + 4, Y(T) + 11);
  const cx0 = x0 + (x1 - x0) * .3, cx1 = x0 + (x1 - x0) * .7;
  c.fillStyle = 'rgba(12,15,19,.55)'; c.fillRect(cx0, Y(start), cx1 - cx0, (depth - start) * s);
  c.strokeStyle = '#f59e0b'; c.setLineDash([3, 3]);
  levels.forEach(z => { c.beginPath(); c.moveTo(cx0, Y(z)); c.lineTo(cx1, Y(z)); c.stroke(); }); c.setLineDash([]);
  c.strokeStyle = depth > T ? '#ef4444' : '#22c55e'; c.lineWidth = 2; c.beginPath(); c.moveTo(cx0 - 8, Y(depth)); c.lineTo(cx1 + 8, Y(depth)); c.stroke(); c.lineWidth = 1;
  c.fillStyle = '#d8dde4'; c.textAlign = 'right';
  c.fillText('0', x0 - 4, Y(0) + 3); c.fillText(T.toFixed(0), x0 - 4, Y(T) + 3); c.textAlign = 'left';
  c.fillStyle = depth > T ? '#fca5a5' : '#86efac'; c.fillText(`${depth.toFixed(1)} mm`, cx1 + 12, Y(depth) + 4);
  c.fillStyle = '#8a94a2'; c.fillText(`Z0 = top of stock · ${levels.length} passes`, x0, 10);
}
function selectOp(k) {
  curOp = k; const o = OPS[k];
  $('#cnc-depth').value = o.depth.toFixed(1); $('#cnc-dpp').value = o.dpp;   // set first: the type click below re-reads them
  $$('#view-cnc [data-group="cncop"] button')[o.type].click();
}
document.addEventListener('input', e => {
  const id = e.target.id;
  if (id === 'cnc-depthsl') depthUI('sl');
  else if (['cnc-depth', 'cnc-start', 'cnc-dpp', 'cnc-even', 'stock-z'].includes(id)) depthUI();
});
document.addEventListener('click', e => {
  const b = e.target.closest('[data-depth]'); if (!b) return;
  const T = stockT(), d = $('#cnc-depth');
  if (b.dataset.depth === 'stock') d.value = T.toFixed(1);
  if (b.dataset.depth === 'through') d.value = (T + 0.5).toFixed(1);
  if (b.dataset.depth === 'z') {
    const z = parseFloat($$('#machinePanel table.dro td.w')[2].textContent);
    if (z >= 0) { $('#cnc-passes').className = 'warnbox'; $('#cnc-passes').innerHTML = `The bit is above the stock (work Z ${z.toFixed(3)}). Jog it down to the depth you want first.`; return; }
    d.value = (-z).toFixed(1);
  }
  depthUI();
});

function tools(list) {
  return list.map((t, k) => t === '|' ? '<span class="tsep"></span>' : `<button class="tool${k === 0 ? ' on' : ''}" title="${t.split('|')[1]}">${t.split('|')[0]}</button>`).join('');
}
function gcodeList() {
  const lines = ['(CNC Studio: sign-outline · Bench router)', 'G21 G90 G17', 'G0 Z5.000', 'M3', 'G4 P3', 'G0 X67.000 Y77.000', 'G1 Z-2.000 F500', 'G1 X213.000 F1800', 'G1 Y183.000', 'G1 X67.000', 'G1 Y77.000', 'G1 Z-4.000 F500', 'G1 X213.000 F1800', 'G1 Y183.000', 'G1 X67.000', 'G1 Y77.000', 'G1 Z-6.000 F500', '…', 'G0 Z5.000', 'M5', 'G0 X0 Y400', 'M2'];
  return `<pre class="gcode" id="gcode">${lines.map((l, k) => `<div class="${k === 8 ? 'cur' : ''}"><b>${k + 1}</b>${l.startsWith('(') ? `<span class="c">${l}</span>` : l}</div>`).join('')}</pre>`;
}

/* ------------------------------------------------------------------ */
/* LASER + PEN tabs (shared layout)                                    */
/* ------------------------------------------------------------------ */
function viewArt(kind) {
  const L = kind === 'laser', B = BOX[kind];
  const modes = ['Follow lines', 'Cross-hatch', 'Parallel lines', 'Dots'].concat(L ? ['Grayscale raster'] : []);
  const g = kind + 'mode';
  return `
  <div class="left">
    ${sec('Import', `<div class="btnrow fill">${btn('Image')}${btn('SVG')}${btn('DXF')}${btn('Text')}${L ? btn('G-code') : ''}</div>
      <div class="drop">Drop PNG / JPG / BMP / SVG / DXF here</div>
      <div class="file">portrait.jpg <span>1200 × 1600 px</span></div>`)}
    ${sec('Image lab', `${btn('Open image lab ↗', 'primary wide', 'data-openlab')}
      <div class="hint">Hue, saturation, brightness, contrast, edges, colours… The processed output opens in its own window.</div>
      <div class="thumbs"><div><canvas data-thumb="orig"></canvas>Original</div><div><canvas data-thumb="proc"></canvas>Processed</div></div>`)}
    ${sec('Drawing mode', `${seg(modes, L ? 4 : 1, g, 'wrap')}
      ${pane(g, 0, `${sel('Trace', ['Edges', 'Centre line', 'Outline of dark areas'])}${sl('Edge threshold', 0, 255, 90)}${sl('Simplify', 0, 2, 0.1, ' mm', 0.05)}
        ${sl('Smoothing', 0, 10, 3)}${num('Drop lines shorter than', 1, 'mm', 0.5)}`, false)}
      ${pane(g, 1, `${sl('Layers', 1, 4, 3)}${sl('Line spacing', 0.3, 5, 1.2, ' mm', 0.1)}${sl('First angle', 0, 180, 45, '°')}${sl('Angle step', 0, 90, 90, '°')}
        <div class="hint">Darkness where each layer starts:</div>${sl('Layer 1', 0, 100, 15, '%')}${sl('Layer 2', 0, 100, 40, '%')}${sl('Layer 3', 0, 100, 65, '%')}${sl('Layer 4', 0, 100, 85, '%')}`, !L)}
      ${pane(g, 2, `${sl('Line spacing', 0.3, 5, 2, ' mm', 0.1)}${sl('Angle', 0, 180, 0, '°')}${sl('Wave amplitude', 0, 3, 1, ' mm', 0.1)}${sl('Wave frequency', 0.1, 5, 1.5, ' /mm', 0.1)}
        ${segRow('Direction', ['Zig-zag', 'One way'])}`)}
      ${pane(g, 3, `${sl('Dot count', 500, 20000, 4000, '', 100)}${sl('Min dot', 0.1, 2, 0.3, ' mm', 0.05)}${sl('Max dot', 0.1, 3, 0.8, ' mm', 0.05)}
        ${sel('Placement', ['Weighted (stipple)', 'Random', 'Grid halftone'])}${L ? num('Dwell per dot', 5, 'ms', 1) : num('Pen-down per dot', 40, 'ms', 5)}`)}
      ${L ? pane(g, 4, `${sl('Line interval', 0.05, 1, 0.1, ' mm', 0.01)}<div class="hint">= 254 DPI</div>${sel('Dithering', ['None (grayscale power)', 'Floyd–Steinberg', 'Jarvis', 'Atkinson', 'Ordered'])}
        ${sl('Gamma', 0.3, 3, 1, '', 0.05)}${chk('Bidirectional', true)}${chk('Skip white areas', true)}`, true) : ''}`)}
    ${sec('Size & position', `${numId('Width', B.w, 'mm', 0.1, `${kind}-w`)}${numId('Height', B.h, 'mm', 0.1, `${kind}-h`)}
      <label class="chk"><input type="checkbox" id="${kind}-lock" checked>Lock aspect ratio</label>
      ${numId('Position X', B.x, 'mm', 0.1, `${kind}-x`)}${numId('Position Y', B.y, 'mm', 0.1, `${kind}-y`)}${sl('Rotate', -180, 180, 0, '°')}
      <div class="btnrow fill">${btn('Centre on page', '', `data-center="${kind}"`)}${btn('Mirror H')}${btn('Mirror V')}</div>
      <div class="grouphead">Scale to real size</div>
      <div class="hint">Press <b>Pick</b>, then click 2 points on the image along X (or Y) whose real distance you know.
        Type that real distance and press <b>Apply</b>.</div>
      <div class="cal"><b>X</b>${btn('Pick', 'sm', `data-pick="${kind}:X"`)}<span class="meas" id="${kind}-mX">–</span><span class="inp"><input type="number" id="${kind}-aX" placeholder="real" step="0.1"><i>mm</i></span></div>
      <div class="cal"><b class="cy">Y</b>${btn('Pick', 'sm', `data-pick="${kind}:Y"`)}<span class="meas" id="${kind}-mY">–</span><span class="inp"><input type="number" id="${kind}-aY" placeholder="real" step="0.1"><i>mm</i></span></div>
      <label class="chk"><input type="checkbox" id="${kind}-same" checked>Use one scale for X and Y (no stretching)</label>
      <div class="kv"><span>Scale X</span><span id="${kind}-sX">× 1.000</span><span>Scale Y</span><span id="${kind}-sY">× 1.000</span><span>Size after</span><span id="${kind}-res">${B.w.toFixed(1)} × ${B.h.toFixed(1)} mm</span></div>
      <div class="btnrow fill">${btn('Apply', 'primary', `data-calapply="${kind}"`)}${btn('Clear points', '', `data-calclear="${kind}"`)}</div>
      <div id="${kind}-calmsg" style="display:none"></div>`)}
    ${sec('Eraser', `${segRow('Brush', ['Remove', 'Restore'])}${sl('Brush size', 1, 50, 8, ' mm')}${sl('Softness', 0, 100, 0, '%')}
      ${segRow('Applies to', ['Image', 'Paths', 'Both'], 2)}<div class="btnrow fill">${btn('Clear all erasing')}</div>`, false)}
    ${textTool()}
    ${L ? sec('Laser', `${sl('Power min', 0, 100, 5, '%')}${sl('Power max', 0, 100, 60, '%')}${num('Speed', 3000, 'mm/min')}${num('Travel speed', 6000, 'mm/min')}
      ${num('Passes', 1, '', 1)}${num('Z step per pass', 0, 'mm', 0.1)}${num('Overscan', 3, 'mm', 0.5)}${sel('Material preset', ['— none —', 'Plywood 3 mm: engrave', 'Plywood 3 mm: cut', 'Leather 2 mm: engrave'], 1)}
      ${chk('Air assist reminder before start')}<div class="warnbox" data-enclwarn style="display:none">Enclosure open: the laser can't fire.</div>`)
      : sec('Paper & pen', `${sel('Page', ['A4', 'A3', 'A5', 'Letter', 'Custom'], 0)}${segRow('Orientation', ['Portrait', 'Landscape'], 1)}${num('Margin', 10, 'mm', 1)}
      ${xyz('Page corner on bed', [50, 45, 0])}${num('Pen width', 0.5, 'mm', 0.05)}${num('Draw speed', 3000, 'mm/min')}${num('Travel speed', 6000, 'mm/min')}
      ${chk('Optimise travel order', true)}${chk('Join nearby line ends', true)}${num('Join distance', 0.3, 'mm', 0.1)}`)}
    <div class="sticky-actions"><div class="btnrow fill">${btn('Generate paths', 'primary big')}</div>
      <div class="btnrow fill">${L ? btn('Frame (laser off)') : btn('Trace page corners')}${btn('Export G-code…')}${btn(L ? 'Burn ▸' : 'Plot ▸', L ? 'laser' : 'ok')}</div></div>
  </div>
  <div class="center">
    <div class="stage">
      <div class="toolbar">
        ${tools(['↖|Select', '✥|Move', '⟳|Rotate', '⤡|Scale', '⇋|Mirror', '|', 'T|Text', '⌫|Eraser', '📏|Calibrate', '⛶|Crop', '|', '＋|Zoom in', '－|Zoom out', '⤢|Fit', '|', '↶|Undo', '↷|Redo'])}
        <span class="spacer"></span>${seg(['Design', 'Paths', 'Simulate'], 1, kind + 'view')}
      </div>
      <div class="canvaswrap"><canvas id="cv-${kind}"></canvas><canvas class="ov" id="ov-${kind}"></canvas><div class="brush" id="brush-${kind}"></div>
        <span class="overlay-tag">${L ? 'Work area 400 × 400 mm · 10 W diode · plywood 3 mm' : 'Work area 400 × 300 mm · A4 landscape · 0.5 mm fineliner'}</span>
        <span class="headwarn" data-need="${kind}"></span></div>
      <div class="viewbar">
        ${['Grid', L ? 'Material' : 'Page', 'Original image', 'Paths', 'Travel moves', 'Calibration'].map((n, k) => `<label><input type="checkbox"${k === 2 ? '' : ' checked'}>${n}</label>`).join('')}
        <span class="spacer"></span><label>Simulate <input type="range" min="0" max="100" value="100"></label>
        <span>Est. <b>${L ? '38 min' : '22 min'}</b> · ${L ? '2,668 lines' : '41.8 m of ink'}</span>
      </div>
    </div>
  </div>`;
}

/* ------------------------------------------------------------------ */
/* Machine panel (right, shared by every tab)                          */
/* ------------------------------------------------------------------ */
function machinePanel() {
  const dro = (a, w, m, e) => `<tr><td class="ax">${a}</td><td class="w">${w}</td><td class="m">${m}</td><td class="e">${e}</td><td>${btn('0', 'sm')}</td></tr>`;
  return `
  <div class="state-big"><div><div class="st" id="stState">IDLE</div><div class="homed" id="homed"><span>X</span><span>Y</span><span>Z</span></div></div>
    <div class="hd" id="stHead"></div></div>
  ${sec('Position', `<table class="dro"><thead><tr><th></th><th>Work</th><th>Machine</th><th>Error</th><th></th></tr></thead><tbody>
    ${dro('X', '12.500', '52.500', '+0.004')}${dro('Y', '8.000', '48.000', '−0.002')}${dro('Z', '5.000', '23.000', '+0.000')}</tbody></table>
    <div class="btnrow fill">${btn('Zero XY')}${btn('Zero all')}${btn('Go to work zero')}</div>`)}
  ${sec('Jog', `<div class="jog">
      <span></span><button>Y+</button><span></span><span></span><button class="z">Z+</button>
      <button>X−</button><button class="stop">STOP</button><button>X+</button><span></span><span class="z" style="display:grid;place-items:center;color:var(--muted);font-size:11px">Z</span>
      <span></span><button>Y−</button><span></span><span></span><button class="z">Z−</button></div>
    ${segRow('Step', ['0.01', '0.1', '1', '10', 'Cont.'], 2)}
    ${sl('XY speed', 50, 6000, 1500, '', 50)}${sl('Z speed', 50, 1500, 600, '', 50)}
    <div class="hint">Keys: ← → X · ↑ ↓ Y · PgUp / PgDn Z · Esc stop</div>`)}
  ${sec('Home & zero', `<div class="btnrow fill">${btn('⌂ Home all (Z → Y → X)', 'primary')}</div>
    <div class="btnrow fill">${btn('Home Z')}${btn('Home Y')}${btn('Home X')}</div>
    <div class="btnrow fill">${btn('Set home here')}${btn('Park')}</div>`)}
  ${sec('Job', `<div class="btnrow fill">${btn('▶ Start', 'ok big')}${btn('❚❚ Hold', 'warn big')}${btn('▶ Resume', 'big')}${btn('■ Stop', 'danger big')}</div>
    <div class="progress"><div id="jobBar" style="width:0%"></div></div>
    <div class="kv"><span>Job</span><span id="jobName">sign-outline (CNC)</span><span>Line</span><span id="jobLine">– / 1,284</span>
      <span>Elapsed</span><span id="jobEl">0:00</span><span>Remaining</span><span id="jobRem">14:20</span></div>
    ${sl('Feed override', 10, 200, 100, '%', 5)}
    <div class="kv"><span>Queue</span><span id="qTxt">0 / 1024</span></div><div class="progress"><div id="qBar" style="width:0%;background:var(--ok)"></div></div>`)}
  ${sec('Head', `
    <div class="headctl" data-ctl="router">${segRow('Spindle', ['OFF', 'ON'])}<div class="hint">On/off only. Set speed on the router dial.</div></div>
    <div class="headctl" data-ctl="laser">${sl('Test power', 0, 10, 1, '%', 0.5)}${num('Test time', 200, 'ms', 50)}
      <div class="btnrow fill">${btn('Fire test pulse', 'laser')}${btn('Pointer (1 %)')}</div><div class="hint">Refused while the enclosure is open.</div></div>
    <div class="headctl" data-ctl="pen"><div class="btnrow fill">${btn('Pen up')}${btn('Pen down')}</div><div class="btnrow fill">${btn('Set Z touch = current Z')}</div></div>`)}
  ${sec('Inputs', leds().replace('id="ledsBox"', 'id="ledsBox2"'), false)}`;
}

/* ------------------------------------------------------------------ */
/* Build + generic behaviour                                           */
/* ------------------------------------------------------------------ */
$('#view-machine').innerHTML = sub('machine', 'main', viewMachine(), true);
$('#view-cnc').innerHTML = subtabs('cnc', [['job', '▦ CNC job'], ['head', '⛭ Router & bits']]) + sub('cnc', 'job', viewCnc(), true) + sub('cnc', 'head', headPage('router'));
$('#view-laser').innerHTML = subtabs('laser', [['job', '▦ Laser job'], ['head', '⛭ Laser head & material presets']]) + sub('laser', 'job', viewArt('laser'), true) + sub('laser', 'head', headPage('laser'));
$('#view-pen').innerHTML = subtabs('pen', [['job', '▦ Pen job'], ['head', '⛭ Pen head']]) + sub('pen', 'job', viewArt('pen'), true) + sub('pen', 'head', headPage('pen'));
// sub-tabs (job / head settings) inside each mode tab
document.addEventListener('click', e => {
  const b = e.target.closest('[data-subtab]'); if (!b) return;
  const [v] = b.dataset.subtab.split(':');
  $$('button', b.parentElement).forEach(x => x.classList.toggle('on', x === b));
  $$(`#view-${v} > .sub`).forEach(x => x.classList.toggle('show', x.dataset.sub === b.dataset.subtab));
  requestAnimationFrame(() => { draw(v); if (v === 'cnc') depthUI(); });
});
document.addEventListener('click', e => { const b = e.target.closest('[data-fit]'); if (b) { $('#headSel').value = b.dataset.fit; applyHead(); } });
$('#machinePanel').innerHTML = machinePanel();

// slider value read-outs
document.addEventListener('input', e => {
  const r = e.target;
  if (r.type === 'range' && r.nextElementSibling?.tagName === 'OUTPUT') r.nextElementSibling.textContent = fmt(r.value, r.step || 1) + (r.dataset.unit || '');
});
// segmented buttons + option panes
document.addEventListener('click', e => {
  const b = e.target.closest('.seg>button');
  if (!b) return;
  const s = b.parentElement;
  $$('button', s).forEach(x => x.classList.toggle('on', x === b));
  const g = s.dataset.group;
  if (g) {
    $$(`[data-pane^="${g}:"]`).forEach(p => p.classList.toggle('show', p.dataset.pane === `${g}:${b.dataset.i}`));
    onSeg(g, +b.dataset.i);
  }
});
// toolbar tool toggles
document.addEventListener('click', e => {
  const t = e.target.closest('.tool');
  if (!t) return;
  const bar = t.parentElement, name = t.title;
  if (['Zoom in', 'Zoom out', 'Fit', 'Undo', 'Redo'].includes(name)) return;
  $$('.tool', bar).forEach(x => x.classList.toggle('on', x === t));
  const v = t.closest('.view').id.replace('view-', '');
  const br = $('#brush-' + v); if (br) br.style.display = name === 'Eraser' ? 'block' : 'none';
  if (name === 'Calibrate' && v !== 'cnc') startPick(v, 'X');
});
// list selection
document.addEventListener('click', e => {
  const li = e.target.closest('.li');
  if (!li || e.target.closest('.act')) return;
  $$('.li', li.closest('.secb')).forEach(x => x.classList.toggle('sel', x === li));
  if (li.dataset.op) selectOp(+li.dataset.op);
});
// XY origin picker
$('#originPick').addEventListener('click', e => {
  const s = e.target.closest('span'); if (!s) return;
  $$('#originPick span').forEach(x => x.classList.toggle('on', x === s));
  state.origin = +s.dataset.o; draw('cnc');
});
// image lab window
document.addEventListener('click', e => {
  if (e.target.closest('[data-openlab]')) window.open('imagelab.html', 'imagelab', 'width=1250,height=820');
});

/* tabs (hash based so a tab can be linked / screenshotted) */
function showTab(name) {
  if (!$('#view-' + name)) name = 'cnc';
  $$('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === name));
  $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + name));
  state.tab = name;
  requestAnimationFrame(() => { draw(name); if (name === 'cnc') depthUI(); });
}
$('#tabs').addEventListener('click', e => { const t = e.target.closest('.tab'); if (t) location.hash = t.dataset.tab; });
window.addEventListener('hashchange', () => showTab(location.hash.slice(1)));

/* head selection */
function applyHead() {
  const h = $('#headSel').value;
  $$('.headctl').forEach(c => c.classList.toggle('show', c.dataset.ctl === h));
  $('#stHead').innerHTML = { router: 'Router<br>6 mm flat · spindle OFF', laser: 'Laser 10 W<br>off · enclosure closed', pen: 'Pen 0.5 mm<br>up (Z 15.4)' }[h];
  const name = { router: 'Router', laser: 'Laser', pen: 'Pen' };
  $$('.headwarn').forEach(w => {
    const need = w.dataset.need;
    w.innerHTML = need === h ? '' : `<div class="warnbox">Fitted head is <b>${name[h]}</b>. Select the ${name[need]} head to run this tab.</div>`;
  });
}
$('#headSel').addEventListener('change', applyHead);

/* ------------------------------------------------------------------ */
/* Demo machine states (status-bar "Preview state")                    */
/* ------------------------------------------------------------------ */
const state = { tab: 'cnc', origin: 6, cncView: 1, laserMode: 4, penMode: 1, laserView: 1, penView: 1 };
function setDemo(d) {
  const st = $('#stState'), ban = $('#banner'), msg = $('#bannerMsg');
  const S = (t, c) => { st.textContent = t; st.style.color = c; $('#sbState').textContent = t; };
  ban.className = 'banner';
  $('#estopPill').className = 'estop'; $('#estopPill').textContent = 'E-STOP OK';
  $('#pillUsb').className = 'pill ok'; $('#pillUsb').lastChild.textContent = 'USB connected';
  $('#pillEncl').className = 'pill ok'; $('#pillEncl').lastChild.textContent = 'Enclosure closed';
  $('#connectBtn').textContent = 'Disconnect';
  $$('[data-led="estop"],[data-led="encl"]').forEach(l => { l.className = 'led okk'; });
  $$('[data-enclwarn]').forEach(w => w.style.display = 'none');
  $('#bannerClear').style.display = '';
  let bar = 0, q = 0, line = '– / 1,284', el = '0:00', rem = '14:20';
  $$('#homed span').forEach(s => s.className = d === 'normal' || d === 'disc' ? '' : 'y');
  $('#pillHomed').className = d === 'normal' || d === 'disc' ? 'pill warn' : 'pill ok';
  $('#pillHomed').lastChild.textContent = d === 'normal' || d === 'disc' ? 'Not homed' : 'Homed';
  switch (d) {
    case 'normal': S('IDLE', 'var(--ok)'); break;
    case 'running': S('RUN', '#60a5fa'); bar = 42; q = 812; line = '538 / 1,284'; el = '6:02'; rem = '8:18'; break;
    case 'fault': S('FAULT', 'var(--danger)'); ban.classList.add('show', 'fault');
      msg.innerHTML = 'FAULT: follow error on Y. 0.62 mm off (limit 0.50 mm) after 3 correction tries. <small>Motion stopped, spindle and laser off. Check for a stall or crash, then Clear fault and re-home.</small>'; break;
    case 'encl': S('HOLD', 'var(--warn)'); ban.classList.add('show', 'warn'); $('#bannerClear').style.display = 'none';
      msg.innerHTML = 'Enclosure open: the laser is off and the job is on hold. <small>Close the lid, then press Resume.</small>';
      $('#pillEncl').className = 'pill bad'; $('#pillEncl').lastChild.textContent = 'Enclosure OPEN';
      $$('[data-led="encl"]').forEach(l => l.className = 'led on'); $$('[data-enclwarn]').forEach(w => w.style.display = 'block'); bar = 42; q = 812; line = '538 / 1,284'; break;
    case 'estop': S('E-STOP', 'var(--danger)'); ban.classList.add('show', 'fault');
      msg.innerHTML = 'E-STOP pressed: drivers disabled, laser and spindle off, queue cleared. <small>Release the E-stop, press Clear fault, then re-home.</small>';
      $('#estopPill').className = 'estop tripped'; $('#estopPill').textContent = 'E-STOP PRESSED';
      $$('[data-led="estop"]').forEach(l => l.className = 'led on'); break;
    case 'disc': S('OFFLINE', 'var(--muted)'); ban.classList.add('show', 'warn'); $('#bannerClear').style.display = 'none';
      msg.innerHTML = 'Not connected. <small>Pick a port (or the Simulator) in the top bar and press Connect.</small>';
      $('#pillUsb').className = 'pill bad'; $('#pillUsb').lastChild.textContent = 'Disconnected'; $('#connectBtn').textContent = 'Connect'; break;
  }
  $('#jobBar').style.width = bar + '%'; $('#qBar').style.width = (q / 1024 * 100) + '%'; $('#qTxt').textContent = `${q} / 1024`;
  $('#jobLine').textContent = line; $('#jobEl').textContent = el; $('#jobRem').textContent = rem;
}
$('#demoSel').addEventListener('change', e => setDemo(e.target.value));
$('#bannerClose').addEventListener('click', () => $('#banner').classList.remove('show'));
$('#bannerClear').addEventListener('click', () => { $('#demoSel').value = 'normal'; setDemo('normal'); });
$('#connectBtn').addEventListener('click', () => { const d = $('#connectBtn').textContent === 'Connect' ? 'normal' : 'disc'; $('#demoSel').value = d; setDemo(d); });
$('#logBtn').addEventListener('click', () => { $('#log').classList.toggle('show'); $('#logBtn').textContent = $('#log').classList.contains('show') ? 'Log ▾' : 'Log ▴'; });
$('#log').innerHTML = [
  ['i', '11:42:01  USB  COM5 opened · HELLO_R fw 0.1.0 proto 1 queue 1024 slice 1000 µs'],
  ['i', '11:42:01  CFG  Bench router: 41 keys sent · ACK'],
  ['', '11:42:02  STAT IDLE · drivers enabled'],
  ['w', '11:42:02  HOME Machine not homed: jobs are blocked until homing'],
  ['', '11:43:10  JOB  sign-outline: 3 ops → 1,284 G-code lines → 860,412 slices (14 min 20 s)'],
  ['e', '11:51:33  FAULT FOLLOW_ERR axis Y err 0.62 mm after 3 tries (demo)'],
].map(([c, t]) => `<div class="${c}">${t}</div>`).join('');

/* ------------------------------------------------------------------ */
/* Canvas demo drawings                                                */
/* ------------------------------------------------------------------ */
function onSeg(g, i) {
  if (g === 'cncop') { OPS[curOp].type = i; draw('cnc'); depthUI(); }
  if (g === 'cncview') { state.cncView = i; $('#gcode').style.display = i === 3 ? 'block' : 'none'; draw('cnc'); }
  if (g === 'lasermode') { state.laserMode = i; draw('laser'); }
  if (g === 'penmode') { state.penMode = i; draw('pen'); }
  if (g === 'laserview') { state.laserView = i; draw('laser'); }
  if (g === 'penview') { state.penView = i; draw('pen'); }
}
const xf = {};
function setup(cv) {
  const r = cv.getBoundingClientRect(), d = devicePixelRatio || 1;
  cv.width = Math.max(1, r.width * d); cv.height = Math.max(1, r.height * d);
  const c = cv.getContext('2d'); c.setTransform(d, 0, 0, d, 0, 0);
  return [c, r.width, r.height];
}
function fit(W, H, aw, ah, m = 36) {
  const s = Math.min((W - 2 * m) / aw, (H - 2 * m) / ah), ox = (W - aw * s) / 2, oy = (H + ah * s) / 2;
  return { s, ox, oy, X: x => ox + x * s, Y: y => oy - y * s };
}
function bed(c, t, aw, ah) {
  c.fillStyle = '#161b22'; c.fillRect(t.X(0), t.Y(ah), aw * t.s, ah * t.s);
  for (let x = 0; x <= aw; x += 10) { c.strokeStyle = x % 50 ? '#1d232c' : '#2a323d'; c.beginPath(); c.moveTo(t.X(x), t.Y(0)); c.lineTo(t.X(x), t.Y(ah)); c.stroke(); }
  for (let y = 0; y <= ah; y += 10) { c.strokeStyle = y % 50 ? '#1d232c' : '#2a323d'; c.beginPath(); c.moveTo(t.X(0), t.Y(y)); c.lineTo(t.X(aw), t.Y(y)); c.stroke(); }
  c.strokeStyle = '#3a4250'; c.lineWidth = 1.5; c.strokeRect(t.X(0), t.Y(ah), aw * t.s, ah * t.s); c.lineWidth = 1;
  c.fillStyle = '#6b7684'; c.font = '10px Segoe UI'; c.textAlign = 'center';
  for (let x = 0; x <= aw; x += 50) c.fillText(x, t.X(x), t.Y(0) + 13);
  c.textAlign = 'right'; for (let y = 50; y <= ah; y += 50) c.fillText(y, t.X(0) - 5, t.Y(y) + 3);
  c.textAlign = 'left';
}
function cross(c, x, y, col, lab, r = 9) {
  c.strokeStyle = col; c.lineWidth = 1.5; c.beginPath(); c.moveTo(x - r, y); c.lineTo(x + r, y); c.moveTo(x, y - r); c.lineTo(x, y + r); c.stroke();
  c.beginPath(); c.arc(x, y, r * .55, 0, 7); c.stroke(); c.lineWidth = 1;
  if (lab) { c.fillStyle = col; c.font = '11px Segoe UI'; c.fillText(lab, x + r + 3, y - 4); }
}
function rrect(c, t, x, y, w, h, r) { c.beginPath(); c.roundRect(t.X(x), t.Y(y + h), w * t.s, h * t.s, r * t.s); }
function handles(c, t, x, y, w, h) {
  c.setLineDash([5, 4]); c.strokeStyle = '#60a5fa'; c.strokeRect(t.X(x), t.Y(y + h), w * t.s, h * t.s); c.setLineDash([]);
  c.fillStyle = '#0c0f13'; c.strokeStyle = '#60a5fa';
  for (const [u, v] of [[0, 0], [.5, 0], [1, 0], [0, .5], [1, .5], [0, 1], [.5, 1], [1, 1]]) { const px = t.X(x + u * w), py = t.Y(y + v * h); c.fillRect(px - 4, py - 4, 8, 8); c.strokeRect(px - 4, py - 4, 8, 8); }
  c.beginPath(); c.arc(t.X(x + w / 2), t.Y(y + h) - 18, 4, 0, 7); c.stroke();
}

function draw(name) {
  const cv = $('#cv-' + name); if (!cv || !cv.offsetParent) return;
  ({ cnc: drawCnc, laser: drawLaser, pen: drawPen })[name](cv);
  if (name !== 'cnc') overlay(name);
}
function drawCnc(cv) {
  const [c, W, H] = setup(cv), v = state.cncView;
  c.fillStyle = '#0c0f13'; c.fillRect(0, 0, W, H);
  if (v === 3) return;
  if (v === 2) return draw3d(c, W, H);
  const t = fit(W, H, 600, 400); xf.cnc = t; bed(c, t, 600, 400);
  const sx = 40, sy = 40, sw = 360, sh = 240;
  c.fillStyle = '#4a3a28'; c.fillRect(t.X(sx), t.Y(sy + sh), sw * t.s, sh * t.s);
  c.strokeStyle = '#8b6b47'; c.strokeRect(t.X(sx), t.Y(sy + sh), sw * t.s, sh * t.s);
  const shapeCol = v === 0 ? '#f1f5f9' : 'rgba(241,245,249,.45)';
  c.strokeStyle = shapeCol; c.lineWidth = 1.5;
  rrect(c, t, 70, 80, 140, 100, 10); c.stroke();
  c.beginPath(); c.arc(t.X(300), t.Y(130), 45 * t.s, 0, 7); c.stroke();
  c.font = `bold ${40 * t.s}px Georgia`; c.strokeText('OAK', t.X(120), t.Y(205));
  c.lineWidth = 1;
  // relief image (depth from brightness)
  const rx = 300, ry = 190, rw = 60, rh = 80, rd = OPS[3].depth;
  if (v === 0) {
    for (let j = 0; j < 40; j++) for (let i = 0; i < 30; i++) { const d = dark((i + .5) / 30, (j + .5) / 40); c.fillStyle = `rgba(0,0,0,${(d * .85).toFixed(2)})`; c.fillRect(t.X(rx + i * 2), t.Y(ry + rh - j * 2), 2 * t.s + .5, 2 * t.s + .5); }
    c.strokeStyle = '#94a3b8'; c.strokeRect(t.X(rx), t.Y(ry + rh), rw * t.s, rh * t.s);
  } else if (v === 1) {
    c.lineWidth = Math.max(1, .8 * t.s);
    for (let y = 0; y < rh; y += 1.5) for (let x = 0; x < rw; x += 1.5) {
      const d = dark(x / rw, 1 - y / rh); if (d < .05) continue;
      c.strokeStyle = `hsl(212,85%,${(82 - d * 55).toFixed(0)}%)`; c.beginPath(); c.moveTo(t.X(rx + x), t.Y(ry + y)); c.lineTo(t.X(rx + x + 1.5), t.Y(ry + y)); c.stroke();
    }
    c.lineWidth = 1;
    const lx = W - 190, ly = H - 30, g = c.createLinearGradient(lx, 0, lx + 120, 0);
    g.addColorStop(0, 'hsl(212,85%,82%)'); g.addColorStop(1, 'hsl(212,85%,27%)');
    c.fillStyle = 'rgba(13,16,20,.85)'; c.fillRect(lx - 8, ly - 18, 186, 34); c.fillStyle = g; c.fillRect(lx, ly, 120, 8);
    c.fillStyle = '#8a94a2'; c.font = '10px Segoe UI'; c.fillText('Relief depth', lx, ly - 5); c.fillText('0', lx, ly + 18); c.fillText(`${rd.toFixed(1)} mm`, lx + 100, ly + 18);
  }
  c.fillStyle = '#94a3b8'; c.font = '11px Segoe UI'; c.fillText('portrait.png · relief', t.X(rx), t.Y(ry + rh) - 5);
  if (v === 0) handles(c, t, 70, 80, 140, 100);
  if (v === 1) {
    c.strokeStyle = '#f59e0b'; c.lineWidth = 2; rrect(c, t, 67, 77, 146, 106, 13); c.stroke();
    c.fillStyle = '#0c0f13'; for (const [x, y, w, h] of [[110, 75, 8, 4], [160, 75, 8, 4], [110, 181, 8, 4], [160, 181, 8, 4]]) c.fillRect(t.X(x), t.Y(y + h), w * t.s, h * t.s);
    c.lineWidth = 1.3; for (let r = 42; r > 2; r -= 4) { c.beginPath(); c.arc(t.X(300), t.Y(130), r * t.s, 0, 7); c.stroke(); }
    c.strokeStyle = '#c084fc'; c.lineWidth = 1; c.font = `bold ${40 * t.s}px Georgia`;
    for (let k = 0; k < 3; k++) { c.globalAlpha = 1 - k * .3; c.lineWidth = 1 + k * 2.5; c.strokeText('OAK', t.X(120), t.Y(205)); }
    c.globalAlpha = 1; c.lineWidth = 1;
    c.setLineDash([4, 4]); c.strokeStyle = '#64748b'; c.beginPath();
    [[40, 40], [67, 77], [213, 130], [342, 130], [120, 205]].forEach(([x, y], k) => k ? c.lineTo(t.X(x), t.Y(y)) : c.moveTo(t.X(x), t.Y(y))); c.stroke(); c.setLineDash([]);
    const f = (+($('#simCnc')?.value ?? 35)) / 100, per = 2 * (146 + 106); let d = f * per, px, py;
    if (d < 146) { px = 67 + d; py = 77; } else if ((d -= 146) < 106) { px = 213; py = 77 + d; } else if ((d -= 106) < 146) { px = 213 - d; py = 183; } else { d -= 146; px = 67; py = 183 - d; }
    cross(c, t.X(px), t.Y(py), '#22d3ee', 'tool');
  }
  const ox = sx + (state.origin % 3) / 2 * sw, oy = sy + (2 - Math.floor(state.origin / 3)) / 2 * sh;
  cross(c, t.X(ox), t.Y(oy), '#22c55e', 'Work 0,0', 11);
  cross(c, t.X(0), t.Y(0), '#64748b', 'Machine 0', 7);
}
function draw3d(c, W, H) {
  const P = (x, y, z) => [x + y * 0.55, -y * 0.35 - z * 1.2];
  const pts = [[0, 0, 0], [360, 240, 18]].flatMap(a => [P(a[0], a[1], a[2])]);
  const s = Math.min((W - 80) / (360 + 240 * .55), (H - 80) / (240 * .35 + 18 * 1.2 + 60)), ox = 50, oy = H - 60;
  const Q = (x, y, z) => { const [a, b] = P(x, y, z); return [ox + a * s, oy + b * s]; };
  const poly = (arr, fill, stroke) => { c.beginPath(); arr.forEach((p, k) => { const [a, b] = Q(...p); k ? c.lineTo(a, b) : c.moveTo(a, b); }); c.closePath(); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.stroke(); } };
  poly([[0, 0, 0], [360, 0, 0], [360, 0, 18], [0, 0, 18]], '#5b4630', '#8b6b47');
  poly([[360, 0, 0], [360, 240, 0], [360, 240, 18], [360, 0, 18]], '#3d2f20', '#8b6b47');
  poly([[0, 0, 18], [360, 0, 18], [360, 240, 18], [0, 240, 18]], '#6b5438', '#8b6b47');
  c.strokeStyle = '#f59e0b'; c.lineWidth = 2;
  poly([[27, 37, 18], [173, 37, 18], [173, 143, 18], [27, 143, 18]], null, '#f59e0b');
  for (let r = 42; r > 2; r -= 6) { c.beginPath(); for (let a = 0; a <= 64; a++) { const [x, y] = Q(260 + r * Math.cos(a / 64 * 6.283), 90 + r * Math.sin(a / 64 * 6.283), 12); a ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke(); }
  c.lineWidth = 1; c.fillStyle = '#8a94a2'; c.font = '12px Segoe UI'; c.fillText('3D preview: placeholder (will be three.js with orbit / zoom and material removal)', 20, 24);
}

/* fake "image": darkness 0..1 at u,v (v=0 top). Stands in for a processed photo. */
function dark(u, v) {
  const g = (x, y, sx, sy) => Math.exp(-((u - x) ** 2 / (2 * sx * sx) + (v - y) ** 2 / (2 * sy * sy)));
  const d = .9 * g(.5, .42, .3, .36) - .62 * g(.5, .45, .17, .21) + .6 * g(.39, .4, .045, .03) + .6 * g(.61, .4, .045, .03)
    + .45 * g(.5, .62, .1, .025) + .25 * g(.5, .53, .02, .06) + .5 * g(.5, 1.02, .45, .14);
  return clamp(d, 0, 1);
}
function drawArt(c, t, box, mode, kind) {
  const L = kind === 'laser';
  const P = (u, v) => [t.X(box.x + u * box.w), t.Y(box.y + (1 - v) * box.h)];
  const ink = L ? 'rgba(45,22,6,' : 'rgba(17,24,39,';
  c.lineWidth = Math.max(.6, (L ? .15 : .5) * t.s);
  if (mode === 4) { // grayscale raster
    const n = 150, m = 110;
    for (let j = 0; j < n; j++) for (let i = 0; i < m; i++) {
      const d = dark((i + .5) / m, (j + .5) / n); if (d < .03) continue;
      const [x, y] = P(i / m, j / n); c.fillStyle = ink + d.toFixed(2) + ')';
      c.fillRect(x, y, box.w / m * t.s + .5, box.h / n * t.s + .5);
    }
  } else if (mode === 1) { // cross-hatch
    const th = [.15, .4, .65], ang = [45, 135, 0], sp = 2.4;
    c.strokeStyle = ink + '.9)';
    th.forEach((T, k) => {
      const a = ang[k] * Math.PI / 180, dx = Math.cos(a), dy = Math.sin(a), R = Math.hypot(box.w, box.h) / 2, cx = box.w / 2, cy = box.h / 2;
      c.beginPath();
      for (let o = -R; o <= R; o += sp) {
        let pen = false;
        for (let s = -R; s <= R; s += .8) {
          const x = cx + dx * s - dy * o, y = cy + dy * s + dx * o;
          const inside = x >= 0 && y >= 0 && x <= box.w && y <= box.h && dark(x / box.w, y / box.h) > T;
          const [px, py] = P(x / box.w, y / box.h);
          if (inside) { pen ? c.lineTo(px, py) : c.moveTo(px, py); pen = true; } else pen = false;
        }
      }
      c.stroke();
    });
  } else if (mode === 2) { // parallel wavy lines
    c.strokeStyle = ink + '.95)';
    for (let y = 1; y < box.h; y += 2) {
      c.beginPath();
      for (let x = 0; x <= box.w; x += .5) {
        const d = dark(x / box.w, y / box.h), yy = y + Math.sin(x * 1.5 * 2) * 1.1 * d;
        const [px, py] = P(x / box.w, yy / box.h); x ? c.lineTo(px, py) : c.moveTo(px, py);
      }
      c.stroke();
    }
  } else if (mode === 3) { // stipple
    let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    c.fillStyle = ink + '1)';
    for (let k = 0; k < 9000; k++) {
      const u = rnd(), v = rnd(), d = dark(u, v); if (rnd() > d * .8) continue;
      const [px, py] = P(u, v); c.beginPath(); c.arc(px, py, Math.max(.6, (L ? .2 + .3 * d : .3) * t.s), 0, 7); c.fill();
    }
  } else { // follow lines (marching-squares contours)
    const n = 90, m = 70, lv = [.2, .38, .56, .74];
    c.strokeStyle = ink + '1)';
    c.beginPath();
    for (const T of lv) for (let j = 0; j < n; j++) for (let i = 0; i < m; i++) {
      const u0 = i / m, u1 = (i + 1) / m, v0 = j / n, v1 = (j + 1) / n;
      const a = dark(u0, v0) > T, b = dark(u1, v0) > T, cc = dark(u1, v1) > T, d = dark(u0, v1) > T;
      const e = [];
      if (a !== b) e.push([(u0 + u1) / 2, v0]); if (b !== cc) e.push([u1, (v0 + v1) / 2]);
      if (cc !== d) e.push([(u0 + u1) / 2, v1]); if (d !== a) e.push([u0, (v0 + v1) / 2]);
      for (let k = 0; k + 1 < e.length; k += 2) { const p = P(...e[k]), q = P(...e[k + 1]); c.moveTo(...p); c.lineTo(...q); }
    }
    c.stroke();
  }
  c.lineWidth = 1;
}
/* ---------- Scale to real size: pick 2 points along X / Y, enter the real distance ---------- */
let pick = null, hover = null;           // pick = {kind, axis}; hover = {kind, u, v}
const toUV = (k, xmm, ymm) => { const B = BOX[k]; return { u: clamp((xmm - B.x) / B.w, 0, 1), v: clamp(1 - (ymm - B.y) / B.h, 0, 1) }; };
const lockAxis = (ax, first, p) => first ? (ax === 'X' ? { u: p.u, v: first.v } : { u: first.u, v: p.v }) : p;
const dist = (k, ax, a, b) => ax === 'X' ? Math.abs(b.u - a.u) * BOX[k].w : Math.abs(b.v - a.v) * BOX[k].h;
const measured = (k, ax) => { const p = CAL[k][ax]; return p.length === 2 ? dist(k, ax, p[0], p[1]) : null; };
function calFactors(k) {
  const mX = measured(k, 'X'), mY = measured(k, 'Y'), aX = +$(`#${k}-aX`).value, aY = +$(`#${k}-aY`).value;
  let sx = mX && aX > 0 ? aX / mX : null, sy = mY && aY > 0 ? aY / mY : null;
  if ($(`#${k}-same`).checked) { const s = sx ?? sy; sx = sy = s; }
  return { sx: sx ?? 1, sy: sy ?? 1, ok: sx != null || sy != null };
}
function calUI(k) {
  const B = BOX[k];
  for (const ax of ['X', 'Y']) {
    const m = measured(k, ax), active = pick && pick.kind === k && pick.axis === ax;
    $(`#${k}-m${ax}`).textContent = active ? `click point ${CAL[k][ax].length + 1} of 2…` : m ? `now ${m.toFixed(1)} mm →` : '–';
    $(`[data-pick="${k}:${ax}"]`).classList.toggle('on', !!active);
  }
  const f = calFactors(k);
  $(`#${k}-sX`).textContent = '× ' + f.sx.toFixed(3); $(`#${k}-sY`).textContent = '× ' + f.sy.toFixed(3);
  $(`#${k}-res`).textContent = `${(B.w * f.sx).toFixed(1)} × ${(B.h * f.sy).toFixed(1)} mm`;
  $('#cv-' + k).style.cursor = pick && pick.kind === k ? 'crosshair' : '';
}
function sizeUI(k) { const B = BOX[k]; for (const f of ['w', 'h', 'x', 'y']) $(`#${k}-${f}`).value = B[f].toFixed(1); calUI(k); }
function calMsg(k, cls, html) { const m = $(`#${k}-calmsg`); m.className = cls; m.innerHTML = html; m.style.display = html ? 'block' : 'none'; }
function startPick(k, ax) { pick = { kind: k, axis: ax }; CAL[k][ax] = []; calMsg(k, '', ''); calUI(k); overlay(k); }
function overlay(k) {
  const cv = $('#ov-' + k); if (!cv || !cv.offsetParent || !xf[k]) return;
  const [c] = setup(cv), t = xf[k], B = BOX[k];
  const P = p => [t.X(B.x + p.u * B.w), t.Y(B.y + (1 - p.v) * B.h)];
  for (const [ax, col] of [['X', '#f0abfc'], ['Y', '#67e8f9']]) {
    const pts = [...CAL[k][ax]];
    const live = pick && pick.kind === k && pick.axis === ax && pts.length === 1 && hover && hover.kind === k;
    if (live) pts.push(lockAxis(ax, pts[0], hover));
    if (!pts.length) continue;
    const s = pts.map(P);
    c.strokeStyle = c.fillStyle = col; c.lineWidth = 1.5;
    if (s.length === 2) {
      c.setLineDash(live ? [4, 4] : []); c.beginPath(); c.moveTo(...s[0]); c.lineTo(...s[1]); c.stroke(); c.setLineDash([]);
      for (const [x, y] of s) { c.beginPath(); ax === 'X' ? (c.moveTo(x, y - 8), c.lineTo(x, y + 8)) : (c.moveTo(x - 8, y), c.lineTo(x + 8, y)); c.stroke(); }
      const d = dist(k, ax, pts[0], pts[1]), a = +$(`#${k}-a${ax}`).value;
      const lab = `${ax} ${d.toFixed(1)} mm${a > 0 && !live ? `  (real ${a.toFixed(1)})` : ''}`;
      const mx = (s[0][0] + s[1][0]) / 2, my = (s[0][1] + s[1][1]) / 2;
      c.font = '600 12px Segoe UI'; const w = c.measureText(lab).width;
      c.save(); c.translate(mx, my); if (ax === 'Y') c.rotate(-Math.PI / 2);
      c.fillStyle = 'rgba(12,15,19,.85)'; c.fillRect(-w / 2 - 5, -22, w + 10, 17); c.fillStyle = col; c.fillText(lab, -w / 2, -9); c.restore();
    }
    for (const [x, y] of s.slice(0, live ? 1 : 2)) { c.beginPath(); c.arc(x, y, 4.5, 0, 7); c.fill(); }
  }
  c.lineWidth = 1;
}
document.addEventListener('click', e => {
  const p = e.target.closest('[data-pick]');
  if (p) { const [k, ax] = p.dataset.pick.split(':'); startPick(k, ax); return; }
  const a = e.target.closest('[data-calapply]');
  if (a) {
    const k = a.dataset.calapply, f = calFactors(k), B = BOX[k];
    if (!f.ok) return calMsg(k, 'warnbox', 'Pick 2 points on X or Y and type their real distance first.');
    B.w *= f.sx; B.h *= f.sy; sizeUI(k); draw(k);
    calMsg(k, 'okbox', `Scaled X × ${f.sx.toFixed(3)}, Y × ${f.sy.toFixed(3)} → <b>${B.w.toFixed(1)} × ${B.h.toFixed(1)} mm</b>. The picked distances now match the real ones.`);
    return;
  }
  const cl = e.target.closest('[data-calclear]');
  if (cl) { const k = cl.dataset.calclear; CAL[k] = { X: [], Y: [] }; pick = null; $(`#${k}-aX`).value = $(`#${k}-aY`).value = ''; calMsg(k, '', ''); calUI(k); overlay(k); return; }
  const ce = e.target.closest('[data-center]');
  if (ce) {
    const k = ce.dataset.center, B = BOX[k], [cx, cy] = k === 'laser' ? [200, 200] : [50 + 297 / 2, 45 + 105];
    B.x = cx - B.w / 2; B.y = cy - B.h / 2; sizeUI(k); draw(k);
  }
});
document.addEventListener('input', e => {
  const m = e.target.id && e.target.id.match(/^(laser|pen)-(w|h|x|y|aX|aY|same)$/); if (!m) return;
  const [, k, f] = m, B = BOX[k], v = +e.target.value;
  if (f === 'w' || f === 'h') {
    if (!(v > 0)) return;
    const r = B.h / B.w; B[f] = v;
    if ($(`#${k}-lock`).checked) { if (f === 'w') B.h = v * r; else B.w = v / r; $(`#${k}-${f === 'w' ? 'h' : 'w'}`).value = (f === 'w' ? B.h : B.w).toFixed(1); }
    draw(k);
  } else if (f === 'x' || f === 'y') { B[f] = v; draw(k); }
  calUI(k); overlay(k);
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && pick) { const k = pick.kind; CAL[k][pick.axis] = []; pick = null; calUI(k); overlay(k); } });
function drawLaser(cv) {
  const [c, W, H] = setup(cv); c.fillStyle = '#0c0f13'; c.fillRect(0, 0, W, H);
  const t = fit(W, H, 400, 400); xf.laser = t; bed(c, t, 400, 400);
  c.fillStyle = '#c9a57a'; c.fillRect(t.X(30), t.Y(370), 340 * t.s, 340 * t.s);
  const box = BOX.laser, v = state.laserView;
  if (v === 0) { // design: show the source image faintly
    for (let j = 0; j < 80; j++) for (let i = 0; i < 60; i++) { const d = dark(i / 60, j / 80); c.fillStyle = `rgba(0,0,0,${d * .8})`; c.fillRect(t.X(box.x + i / 60 * box.w), t.Y(box.y + box.h - j / 80 * box.h), box.w / 60 * t.s + .5, box.h / 80 * t.s + .5); }
    handles(c, t, box.x, box.y, box.w, box.h);
  } else drawArt(c, t, box, state.laserMode, 'laser');
  // a vector cut layer: star
  c.strokeStyle = '#dc2626'; c.lineWidth = 1.8; c.beginPath();
  for (let k = 0; k <= 10; k++) { const r = k % 2 ? 20 : 45, a = -Math.PI / 2 + k * Math.PI / 5; const x = 320 + r * Math.cos(a), y = 290 - r * Math.sin(a); k ? c.lineTo(t.X(x), t.Y(y)) : c.moveTo(t.X(x), t.Y(y)); }
  c.stroke(); c.lineWidth = 1; c.fillStyle = '#fca5a5'; c.font = '11px Segoe UI'; c.fillText('cut layer · 100 % · 300 mm/min · 2 passes', t.X(275), t.Y(232));
  c.setLineDash([6, 4]); c.strokeStyle = '#ef4444'; c.strokeRect(t.X(57), t.Y(338), 313 * t.s, 281 * t.s); c.setLineDash([]);
  c.fillStyle = '#ef4444'; c.fillText('frame (job bounds)', t.X(57), t.Y(338) - 5);
  cross(c, t.X(60), t.Y(60), '#22c55e', 'Work 0,0', 10);
  if (v === 2) cross(c, t.X(150), t.Y(200), '#facc15', 'laser 42 %');
}
function drawPen(cv) {
  const [c, W, H] = setup(cv); c.fillStyle = '#0c0f13'; c.fillRect(0, 0, W, H);
  const t = fit(W, H, 400, 300); xf.pen = t; bed(c, t, 400, 300);
  const px = 50, py = 45, pw = 297, ph = 210;
  c.fillStyle = '#f8fafc'; c.fillRect(t.X(px), t.Y(py + ph), pw * t.s, ph * t.s);
  c.setLineDash([4, 4]); c.strokeStyle = '#cbd5e1'; c.strokeRect(t.X(px + 10), t.Y(py + ph - 10), (pw - 20) * t.s, (ph - 20) * t.s); c.setLineDash([]);
  const box = BOX.pen, v = state.penView;
  if (v === 0) {
    for (let j = 0; j < 80; j++) for (let i = 0; i < 60; i++) { const d = dark(i / 60, j / 80); c.fillStyle = `rgba(0,0,0,${d * .85})`; c.fillRect(t.X(box.x + i / 60 * box.w), t.Y(box.y + box.h - j / 80 * box.h), box.w / 60 * t.s + .5, box.h / 80 * t.s + .5); }
    handles(c, t, box.x, box.y, box.w, box.h);
  } else drawArt(c, t, box, state.penMode, 'pen');
  c.strokeStyle = '#1e293b'; c.lineWidth = Math.max(.7, .5 * t.s); c.font = `${17 * t.s}px "Segoe Script", cursive`;
  c.strokeText('Hello world', t.X(218), t.Y(160)); c.lineWidth = 1;
  c.fillStyle = '#64748b'; c.font = '11px Segoe UI'; c.fillText('A4 landscape · margin 10 mm', t.X(px), t.Y(py + ph) - 6);
  cross(c, t.X(px), t.Y(py), '#22c55e', 'Work 0,0', 10);
  if (v === 2) cross(c, t.X(140), t.Y(170), '#a78bfa', 'pen down');
}
// cursor read-out + eraser brush
for (const k of ['cnc', 'laser', 'pen']) {
  const cv = $('#cv-' + k);
  cv.addEventListener('mousemove', e => {
    const t = xf[k]; if (!t) return;
    const r = cv.getBoundingClientRect(), x = (e.clientX - r.left - t.ox) / t.s, y = (t.oy - (e.clientY - r.top)) / t.s;
    $('#sbCursor').textContent = `X ${x.toFixed(1)}  Y ${y.toFixed(1)} mm`;
    if (k !== 'cnc') { hover = { kind: k, ...toUV(k, x, y) }; if (pick && pick.kind === k) overlay(k); }
    const b = $('#brush-' + k); if (b) { const d = 8 * t.s; Object.assign(b.style, { left: e.clientX - r.left - d / 2 + 'px', top: e.clientY - r.top - d / 2 + 'px', width: d + 'px', height: d + 'px' }); }
  });
}
for (const k of ['laser', 'pen']) $('#cv-' + k).addEventListener('click', e => {
  if (!pick || pick.kind !== k) return;
  const t = xf[k], r = e.currentTarget.getBoundingClientRect();
  const p = toUV(k, (e.clientX - r.left - t.ox) / t.s, (t.oy - (e.clientY - r.top)) / t.s), arr = CAL[k][pick.axis];
  arr.push(lockAxis(pick.axis, arr[0], p));
  if (arr.length === 2) { const ax = pick.axis; pick = null; $(`#${k}-a${ax}`).focus(); }
  calUI(k); overlay(k);
});
$('#simCnc').addEventListener('input', () => draw('cnc'));
window.addEventListener('resize', () => draw(state.tab));

/* Image lab thumbnails */
function thumbs() {
  $$('canvas[data-thumb]').forEach(cv => {
    const w = 60, h = 80; cv.width = w; cv.height = h; const c = cv.getContext('2d'), im = c.createImageData(w, h);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      let d = dark(i / w, j / h); const o = (j * w + i) * 4;
      if (cv.dataset.thumb === 'orig') { const g = 255 - d * 200; im.data.set([g + 10, g - 5, g - 25, 255], o); }
      else { d = Math.round(d * 4) / 4; const g = 255 - d * 255; im.data.set([g, g, g, 255], o); }
    }
    c.putImageData(im, 0, 0);
  });
}

/* start */
document.head.insertAdjacentHTML('beforeend', '<style>.brush{position:absolute;display:none;border:1.5px dashed #f472b6;border-radius:50%;pointer-events:none;background:rgba(244,114,182,.08)}</style>');
thumbs(); applyHead(); setDemo('normal');
showTab(location.hash.slice(1) || 'cnc');
