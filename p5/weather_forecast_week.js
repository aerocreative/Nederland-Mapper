// noprotect
// Seven-day forecast over the Nederland model, played hour by hour.
// Built on weather_open_meteo.js: same footprint, sample grid, colours and wind streaks.
// Data: Open-Meteo GFS (NOAA GFS + HRRR), one request for all 64 points, no API key.

const W = -105.721638, E = -105.438429;
const S = 39.881027, N = 40.098657;
const MERC_W = -11768878.90, MERC_E = -11737352.26;
const MERC_S = 4848668.45, MERC_N = 4880289.21;
const MAP_ASPECT = (MERC_E - MERC_W) / (MERC_N - MERC_S);
const R_EARTH = 6378137;

const PI_FRAME = false;        // true: 1280 x 720 canvas for the projector, no text in it
const USE_SAMPLE = false;      // true: read sample.json (made with the Save data button) instead of fetching

const SAMPLE_GRID = 8;
const REFRESH_MS = 60 * 60 * 1000;   // fetch once an hour (free API terms)
const RETRY_MS = 60 * 1000;          // when there is no data at all yet

const SECONDS_PER_DAY = 10;          // at Normal speed
const SPEEDS = [0.5, 1, 2];
const SPEED_NAMES = ['Slow', 'Normal', 'Fast'];
const FADE_S = 0.3;                  // cross-fade between two forecast hours (the only blending in time)

const T_COLD = 32, T_MID = 66, T_HOT = 100;
const COLD = [0, 70, 255];
const MID = [255, 225, 0];
const HOT = [230, 0, 0];
const BAND = 1;
const FIELD_RES = 120;

const WIND_GRID = 22;
const WIND_MAX_MPH = 30;
const CALM_MPH = 0.5;
const STREAK_LENGTH = 1.0;
const STREAK_WAVELENGTH = 1.6;
const STREAK_MIN_SPEED = 0.4;
const STREAK_MAX_SPEED = 2.6;
const STREAK_SHARPNESS = 2.2;
const STREAK_PIECES = 10;

const MAX_PARTICLES = 1500;
const RAIN_FULL = 0.1;               // in/h of rain that draws the densest streaks
const SNOW_FULL = 0.5;               // in/h of snowfall that draws the densest flakes
const NIGHT_LEVEL = 0.45;            // brightness between sunset and sunrise
const TWILIGHT_MIN = 60;             // length of the fade at sunrise and sunset

const MODES = [['temp', 'Temperature'], ['wind', 'Wind'], ['precip', 'Rain and snow']];

let samples = [];
let wx = null;                 // parsed forecast, see parse()
let raw = null;                // last good response, for Save data
let fetchedAt = null, lastError = null, fetching = false;
let mode = 'temp', playing = true, speed = 1, clock = 0;
let shownHour = -1, fadeStart = -1e9;
let field, prevField, tempGrid, windLattice = [];
let rainNow, snowNow;
const P = {
  x: new Float32Array(MAX_PARTICLES), y: new Float32Array(MAX_PARTICLES),
  age: new Float32Array(MAX_PARTICLES), life: new Float32Array(MAX_PARTICLES),
  kind: new Uint8Array(MAX_PARTICLES)   // 0 dormant, 1 rain, 2 snow
};
let ui = {};

function mercY(lat) {
  return R_EARTH * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360));
}

function latFromMercY(y) {
  return (2 * Math.atan(Math.exp(y / R_EARTH)) - Math.PI / 2) * 180 / Math.PI;
}

function mapSize() {
  if (PI_FRAME) return [1280, 720];
  const wide = windowWidth >= 760;
  const availW = wide ? windowWidth - 340 : windowWidth;
  const availH = wide ? windowHeight : windowHeight * 0.6;
  let h = availH, w = h * MAP_ASPECT;
  if (w > availW) { w = availW; h = w / MAP_ASPECT; }
  return [Math.floor(w), Math.floor(h)];
}

function setup() {
  // Start paused for visitors who ask for less motion; Play still works.
  playing = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  buildPage();
  const [w, h] = mapSize();
  createCanvas(w, h).parent(ui.map);

  field = makeField();
  prevField = makeField();
  tempGrid = new Float32Array(FIELD_RES * FIELD_RES);

  for (let j = 0; j < SAMPLE_GRID; j++) {
    for (let i = 0; i < SAMPLE_GRID; i++) {
      const u = (i + 0.5) / SAMPLE_GRID, v = (j + 0.5) / SAMPLE_GRID;
      samples.push({ lat: latFromMercY(MERC_N - v * (MERC_N - MERC_S)), lon: W + u * (E - W) });
    }
  }
  fetchWeather();
}

function makeField() {
  const g = createGraphics(FIELD_RES, FIELD_RES);
  g.pixelDensity(1);
  return g;
}

// ---- data ------------------------------------------------------------------

function forecastURL() {
  return 'https://api.open-meteo.com/v1/gfs' +
    '?latitude=' + samples.map(p => p.lat.toFixed(5)).join(',') +
    '&longitude=' + samples.map(p => p.lon.toFixed(5)).join(',') +
    '&hourly=temperature_2m,rain,showers,snowfall,wind_speed_10m,wind_direction_10m' +
    '&daily=temperature_2m_max,temperature_2m_min,sunrise,sunset' +
    '&timezone=America%2FDenver&forecast_days=7' +
    '&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch';
}

function fetchWeather() {
  if (fetching) return;
  fetching = true;
  fetch(USE_SAMPLE ? 'sample.json' : forecastURL())
    .then(r => r.json())
    .then(data => {
      const parsed = parse(data);             // throws with a reason if anything is off
      wx = parsed; raw = data; fetchedAt = new Date(); lastError = null;
      shownHour = -1;
      if (clock >= wx.hours) clock = 0;
    })
    .catch(err => { lastError = String(err.message || err); console.error('Forecast:', lastError); })
    .finally(() => {
      fetching = false;
      setTimeout(fetchWeather, wx ? REFRESH_MS : RETRY_MS);
      updateReadout(true);
    });
}

function minutes(stamp) {            // "2026-12-01T14:00" (local time, as Open-Meteo sends it) -> minutes
  const [d, t] = stamp.split('T');
  const [y, m, day] = d.split('-').map(Number);
  const [hh, mm] = (t || '00:00').split(':').map(Number);
  return Date.UTC(y, m - 1, day, hh, mm) / 60000;
}

// Hold the last real value over gaps (GFS turns 3-hourly after day 5; the API may send nulls there).
function held(arr, name) {
  const out = new Float32Array(arr.length);
  let last = arr.find(v => v !== null && v !== undefined);
  if (last === undefined) throw new Error(name + ' has no values');
  for (let i = 0; i < arr.length; i++) {
    if (arr[i] !== null && arr[i] !== undefined) last = arr[i];
    out[i] = last;                   // shortcut: leading nulls take the first real value, there is nothing earlier to hold
  }
  return out;
}

function parse(data) {
  if (data && data.error) throw new Error('Open-Meteo: ' + data.reason);
  const list = Array.isArray(data) ? data : [data];
  if (list.length !== samples.length) throw new Error(`got ${list.length} locations, expected ${samples.length}`);
  const times = list[0].hourly && list[0].hourly.time;
  const daily = list[0].daily;
  if (!times || !times.length || !daily || !daily.time || !daily.time.length) throw new Error('response has no hourly or daily data');
  const H = times.length, n = samples.length;
  const fields = ['temperature_2m', 'rain', 'snowfall', 'wind_speed_10m', 'wind_direction_10m'];
  const cols = {};
  for (const f of fields) cols[f] = new Float32Array(H * n);
  list.forEach((loc, k) => {
    for (const f of fields) {
      const a = loc.hourly && loc.hourly[f];
      if (!a || a.length !== H) throw new Error(`location ${k}: ${f} has ${a ? a.length : 0} values, expected ${H}`);
      const v = held(a, f);
      // Rain and snowfall are stamped with the END of the hour they fell in: show them from its start.
      // Thunderstorm rain comes separately (`showers`, GFS only): no value means none.
      const sum = f === 'rain' || f === 'snowfall';
      const showers = f === 'rain' ? loc.hourly.showers || [] : [];
      for (let h = 0; h < H; h++) {
        const from = sum ? Math.min(h + 1, H - 1) : h;
        cols[f][h * n + k] = v[from] + (showers[from] || 0);
      }
    }
  });
  const vx = new Float32Array(H * n), vy = new Float32Array(H * n);
  for (let i = 0; i < H * n; i++) {
    const rad = cols.wind_direction_10m[i] * Math.PI / 180;
    vx[i] = -cols.wind_speed_10m[i] * Math.sin(rad);
    vy[i] = cols.wind_speed_10m[i] * Math.cos(rad);
  }
  const days = daily.time.map((d, i) => ({
    date: d, max: daily.temperature_2m_max[i], min: daily.temperature_2m_min[i],
    rise: minutes(daily.sunrise[i]), set: minutes(daily.sunset[i])
  }));
  const dayOf = times.map(t => days.findIndex(d => d.date === t.slice(0, 10)));
  if (dayOf.includes(-1)) throw new Error('an hour falls outside the daily dates');
  return { hours: H, n, times, mins: times.map(minutes), dayOf, days,
           temp: cols.temperature_2m, rain: cols.rain, snow: cols.snowfall, vx, vy,
           units: list[0].hourly_units || {} };
}

function hourSlice(arr, h) {
  return arr.subarray(h * wx.n, (h + 1) * wx.n);
}

// ---- drawing helpers from the starter ----------------------------------------

function sampleAt(arr, u, v) {
  const G = SAMPLE_GRID;
  const gx = Math.min(Math.max(u * G - 0.5, 0), G - 1);
  const gy = Math.min(Math.max(v * G - 0.5, 0), G - 1);
  const i0 = Math.floor(gx), j0 = Math.floor(gy);
  const i1 = Math.min(i0 + 1, G - 1), j1 = Math.min(j0 + 1, G - 1);
  const fx = gx - i0, fy = gy - j0;
  const top = arr[j0 * G + i0] * (1 - fx) + arr[j0 * G + i1] * fx;
  const bot = arr[j1 * G + i0] * (1 - fx) + arr[j1 * G + i1] * fx;
  return top * (1 - fy) + bot * fy;
}

function blendRGB(a, b, amt) {
  return [a[0] + (b[0] - a[0]) * amt, a[1] + (b[1] - a[1]) * amt, a[2] + (b[2] - a[2]) * amt];
}

function tempRGB(t) {
  if (t <= T_MID) return blendRGB(COLD, MID, Math.min(Math.max((t - T_COLD) / (T_MID - T_COLD), 0), 1));
  return blendRGB(MID, HOT, Math.min(Math.max((t - T_MID) / (T_HOT - T_MID), 0), 1));
}

function windRGB(mph) {
  const amt = Math.min(mph / WIND_MAX_MPH, 1);
  const a = [120, 170, 255], b = [255, 255, 255], c = [255, 90, 30];
  return amt < 0.5 ? blendRGB(a, b, amt * 2) : blendRGB(b, c, (amt - 0.5) * 2);
}

function buildField(g, temps) {
  g.loadPixels();
  const px = g.pixels;
  for (let j = 0; j < FIELD_RES; j++) {
    for (let i = 0; i < FIELD_RES; i++) {
      const n = j * FIELD_RES + i;
      tempGrid[n] = sampleAt(temps, (i + 0.5) / FIELD_RES, (j + 0.5) / FIELD_RES);
      const c = tempRGB(Math.floor(tempGrid[n] / BAND) * BAND + BAND / 2);
      px[4 * n] = c[0]; px[4 * n + 1] = c[1]; px[4 * n + 2] = c[2]; px[4 * n + 3] = 255;
    }
  }
  g.updatePixels();
}

function buildWindLattice(vxs, vys) {
  windLattice = [];
  for (let j = 0; j < WIND_GRID; j++) {
    for (let i = 0; i < WIND_GRID; i++) {
      const u = (i + 0.5) / WIND_GRID, v = (j + 0.5) / WIND_GRID;
      const vx = sampleAt(vxs, u, v), vy = sampleAt(vys, u, v);
      windLattice.push({ u, v, vx, vy, speed: Math.hypot(vx, vy) });
    }
  }
}

function showHour(h) {
  [field, prevField] = [prevField, field];   // the old hour stays in prevField for the cross-fade
  buildField(field, hourSlice(wx.temp, h));
  buildWindLattice(hourSlice(wx.vx, h), hourSlice(wx.vy, h));
  rainNow = hourSlice(wx.rain, h);
  snowNow = hourSlice(wx.snow, h);
  fadeStart = shownHour < 0 ? -1e9 : millis();
  shownHour = h;
  updateReadout(false);
}

function drawTemp() {
  const a = Math.min((millis() - fadeStart) / (FADE_S * 1000), 1);
  if (a < 1) {
    image(prevField, 0, 0, width, height);
    tint(255, a * 255);
  }
  image(field, 0, 0, width, height);
  noTint();
}

function drawWind() {
  const cell = width / WIND_GRID;
  const wavelength = cell * STREAK_WAVELENGTH;
  const t = millis() / 1000;
  strokeCap(SQUARE);
  for (const L of windLattice) {
    const x = L.u * width, y = L.v * height;
    if (L.speed < CALM_MPH) {
      noStroke(); fill(255, 40); circle(x, y, 3);
      continue;
    }
    const dx = L.vx / L.speed, dy = L.vy / L.speed;
    const flow = cell * (STREAK_MIN_SPEED + STREAK_MAX_SPEED * Math.min(L.speed / WIND_MAX_MPH, 1));
    const len = cell * STREAK_LENGTH;
    const rgb = windRGB(L.speed);
    const x0 = x - dx * len / 2, y0 = y - dy * len / 2;
    const base = x0 * dx + y0 * dy;
    strokeWeight(3);
    for (let k = 0; k < STREAK_PIECES; k++) {
      const a = k / STREAK_PIECES, b = (k + 1) / STREAK_PIECES;
      let q = ((base + len * (a + b) / 2 - flow * t) / wavelength) % 1;
      if (q < 0) q += 1;
      const opacity = 255 * Math.pow(q, STREAK_SHARPNESS);
      if (opacity < 3) continue;
      stroke(rgb[0], rgb[1], rgb[2], opacity);
      line(x0 + dx * len * a, y0 + dy * len * a, x0 + dx * len * b, y0 + dy * len * b);
    }
  }
  strokeCap(ROUND);
}

// Each dormant particle tries one random spot per frame and starts there with a chance set by
// that spot's rain or snowfall, so density follows the amount and dry ground stays dark.
function drawPrecip(dt) {
  const k = height / 720;
  for (let i = 0; i < MAX_PARTICLES; i++) {
    if (P.kind[i] === 0) {
      const u = Math.random(), v = Math.random();
      const s = sampleAt(snowNow, u, v), r = sampleAt(rainNow, u, v);
      if (s > 0 && Math.random() < s / SNOW_FULL) P.kind[i] = 2;
      else if (r > 0 && Math.random() < r / RAIN_FULL) P.kind[i] = 1;
      else continue;
      P.x[i] = u * width; P.y[i] = v * height; P.age[i] = 0;
      P.life[i] = P.kind[i] === 1 ? 0.45 + 0.2 * Math.random() : 1.6 + 0.8 * Math.random();
    }
    P.age[i] += dt;
    const f = P.age[i] / P.life[i];
    if (f >= 1) { P.kind[i] = 0; continue; }
    const opacity = 255 * Math.sin(Math.PI * f);        // soft start and end, no popping
    if (P.kind[i] === 1) {
      P.y[i] += 520 * k * dt;
      stroke(150, 200, 255, opacity); strokeWeight(1.5 * k + 0.5);
      line(P.x[i], P.y[i] - 14 * k, P.x[i], P.y[i]);
    } else {
      P.y[i] += 40 * k * dt;
      noStroke(); fill(255, opacity);
      circle(P.x[i] + 5 * k * Math.sin(P.age[i] * 2 + i), P.y[i], 3.5 * k + 1);
    }
  }
}

function daylight(c) {                // 1 by day, NIGHT_LEVEL by night, smooth at sunrise and sunset
  const h = Math.floor(c), d = wx.days[wx.dayOf[h]];
  const t = wx.mins[h] + (c - h) * 60;
  const ramp = x => Math.min(Math.max(x / TWILIGHT_MIN + 0.5, 0), 1);
  return NIGHT_LEVEL + (1 - NIGHT_LEVEL) * ramp(t - d.rise) * ramp(d.set - t);
}

function draw() {
  background(0);
  if (!wx) return;
  const dt = Math.min(deltaTime / 1000, 0.1);
  if (playing) clock = (clock + dt * 24 / SECONDS_PER_DAY * SPEEDS[speed]) % wx.hours;
  const h = Math.floor(clock);
  if (h !== shownHour) showHour(h);

  if (mode === 'temp') drawTemp();
  else if (mode === 'wind') drawWind();
  else drawPrecip(dt);

  const b = daylight(clock);
  if (b < 1) { noStroke(); fill(0, (1 - b) * 255); rect(0, 0, width, height); }
}

function windowResized() {
  if (PI_FRAME) return;
  const [w, h] = mapSize();
  resizeCanvas(w, h);
}

// ---- controls and readout (HTML outside the canvas, so the projected picture has no text) ----

const CSS = `
  :root { --bg: #0f1513; --panel: #1a2320; --text: #eef2ee; --muted: #9aa8a2; --accent: #e07828; }
  html, body { margin: 0; background: var(--bg); color: var(--text);
    font: 18px/1.4 Inter, "Noto Sans", "DejaVu Sans", system-ui, sans-serif; }
  #wrap { display: flex; flex-wrap: wrap; align-items: flex-start; }
  #map canvas { display: block; }
  #panel { flex: 1 1 300px; max-width: 420px; padding: 16px 20px; box-sizing: border-box; }
  #panel h1 { font-size: 1.25rem; margin: 0 0 4px; }
  #day { font-size: 1.4rem; font-weight: 700; margin: 12px 0 0; }
  #hilo, #status, #credit { margin: 2px 0 0; }
  #status, #credit { color: var(--muted); font-size: 0.9rem; }
  #credit a { color: var(--text); }
  .group { margin-top: 16px; }
  .group > span { display: block; color: var(--muted); font-size: 0.9rem; margin-bottom: 6px; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; }
  button { font: inherit; color: var(--text); background: var(--panel); border: 1px solid #33403b;
    border-radius: 6px; min-height: 48px; min-width: 48px; padding: 0 14px; cursor: pointer; }
  button:hover { border-color: var(--muted); }
  button:active { background: #24302c; }
  button[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: #0f1513; font-weight: 700; }
  button:disabled { cursor: not-allowed; color: var(--muted); border-style: dashed; }
  button:focus-visible { outline: 3px solid var(--text); outline-offset: 2px; }
  @media (max-width: 759px) { #panel { max-width: none; } }
`;

function el(tag, parent, text, attrs = {}) {
  const e = createElement(tag, text || '');
  if (parent) e.parent(parent);
  for (const [k, v] of Object.entries(attrs)) e.attribute(k, v);
  return e;
}

function pressedOnly(buttons, i) {
  buttons.forEach((b, k) => b.attribute('aria-pressed', String(k === i)));
}

function buildPage() {
  el('style', select('head'), CSS);
  document.documentElement.lang = 'en';
  document.title = 'Nederland: the week ahead';
  const wrap = el('div', null, '', { id: 'wrap' });
  ui.map = el('main', wrap, '', { id: 'map', 'aria-label': 'Forecast map' });
  const panel = el('aside', wrap, '', { id: 'panel' });
  el('h1', panel, 'The week ahead');
  ui.day = el('p', panel, '', { id: 'day' });
  ui.hilo = el('p', panel, '', { id: 'hilo' });
  ui.status = el('p', panel, 'Loading the forecast...', { id: 'status', 'aria-live': 'polite' });

  let g = el('div', panel, '', { class: 'group', role: 'group', 'aria-labelledby': 'l-mode' });
  el('span', g, 'Show', { id: 'l-mode' });
  let row = el('div', g, '', { class: 'row' });
  ui.modes = MODES.map(([m, label], i) => {
    const b = el('button', row, label, { type: 'button' });
    b.mousePressed(() => { mode = m; pressedOnly(ui.modes, i); });
    return b;
  });
  pressedOnly(ui.modes, 0);

  g = el('div', panel, '', { class: 'group', role: 'group', 'aria-labelledby': 'l-day' });
  el('span', g, 'Day', { id: 'l-day' });
  ui.dayRow = el('div', g, '', { class: 'row' });
  ui.days = [];

  g = el('div', panel, '', { class: 'group', role: 'group', 'aria-labelledby': 'l-play' });
  el('span', g, 'Playback', { id: 'l-play' });
  row = el('div', g, '', { class: 'row' });
  ui.play = el('button', row, playing ? 'Pause' : 'Play', { type: 'button' });
  ui.play.mousePressed(() => { playing = !playing; ui.play.html(playing ? 'Pause' : 'Play'); });
  ui.speeds = SPEED_NAMES.map((name, i) => {
    const b = el('button', row, name, { type: 'button', 'aria-label': name + ' speed' });
    b.mousePressed(() => { speed = i; pressedOnly(ui.speeds, i); });
    return b;
  });
  pressedOnly(ui.speeds, speed);

  g = el('div', panel, '', { class: 'group' });
  ui.save = el('button', g, 'Save data', { type: 'button', disabled: '' });
  ui.save.mousePressed(() => { if (raw) saveJSON(raw, 'sample.json'); });

  ui.credit = el('p', panel, '', { id: 'credit' });
  ui.credit.html('Weather data: <a href="https://open-meteo.com/">Open-Meteo.com</a> (NOAA GFS), CC BY 4.0');
}

function buildDayButtons() {
  ui.dayRow.html('');
  ui.days = wx.days.map((d, i) => {
    const date = new Date(minutes(d.date) * 60000);
    const label = date.toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' });
    const b = el('button', ui.dayRow, label, { type: 'button',
      'aria-label': date.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' }) });
    b.mousePressed(() => {
      const first = wx.dayOf.indexOf(i);
      if (first >= 0) { clock = first; playing = false; ui.play.html('Play'); }
    });
    return b;
  });
}

function updateReadout(dataChanged) {
  if (dataChanged && wx) { buildDayButtons(); ui.save.removeAttribute('disabled'); }
  if (!wx) {
    ui.status.html(lastError ? `Could not load the forecast (${lastError}). Trying again in a minute.` : 'Loading the forecast...');
    return;
  }
  const at = fetchedAt.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
  ui.status.html(lastError ? `Offline, showing forecast from ${at}` : `Forecast from ${at}`);
  if (shownHour < 0) return;
  const di = wx.dayOf[shownHour], d = wx.days[di];
  const t = new Date(wx.mins[shownHour] * 60000);
  ui.day.html(t.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' }) +
    ', ' + t.toLocaleTimeString('en-US', { hour: 'numeric', timeZone: 'UTC' }));
  ui.hilo.html(`High ${Math.round(d.max)}°F, low ${Math.round(d.min)}°F`);
  pressedOnly(ui.days, di);
}
