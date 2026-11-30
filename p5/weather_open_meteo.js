// noprotect
const W = -105.721638, E = -105.438429;
const S = 39.881027, N = 40.098657;
const MERC_W = -11768878.90, MERC_E = -11737352.26;
const MERC_S = 4848668.45, MERC_N = 4880289.21;
const MAP_ASPECT = (MERC_E - MERC_W) / (MERC_N - MERC_S);
const R_EARTH = 6378137;

const PI_FRAME = false;

const SAMPLE_GRID = 8;
const REFRESH_MS = 15 * 60 * 1000;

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

let samples = [];
let sampleTemp, sampleVX, sampleVY;
let hasData = false;
let tempGrid;
let field;
let windLattice = [];
let mode = 'temp';
let tabs = [];

function mercY(lat) {
  return R_EARTH * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360));
}

function latFromMercY(y) {
  return (2 * Math.atan(Math.exp(y / R_EARTH)) - Math.PI / 2) * 180 / Math.PI;
}

function mapSize() {
  if (PI_FRAME) return [1280, 720];
  let h = windowHeight, w = h * MAP_ASPECT;
  if (w > windowWidth) { w = windowWidth; h = w / MAP_ASPECT; }
  return [Math.floor(w), Math.floor(h)];
}

function setup() {
  const [w, h] = mapSize();
  createCanvas(w, h);
  textFont('sans-serif');

  field = createGraphics(FIELD_RES, FIELD_RES);
  field.pixelDensity(1);
  tempGrid = new Float32Array(FIELD_RES * FIELD_RES);

  const n = SAMPLE_GRID * SAMPLE_GRID;
  sampleTemp = new Float32Array(n);
  sampleVX = new Float32Array(n);
  sampleVY = new Float32Array(n);

  for (let j = 0; j < SAMPLE_GRID; j++) {
    for (let i = 0; i < SAMPLE_GRID; i++) {
      const u = (i + 0.5) / SAMPLE_GRID, v = (j + 0.5) / SAMPLE_GRID;
      samples.push({
        lat: latFromMercY(MERC_N - v * (MERC_N - MERC_S)),
        lon: W + u * (E - W)
      });
    }
  }

  fetchWeather();
  setInterval(fetchWeather, REFRESH_MS);
}

function fetchWeather() {
  const url = 'https://api.open-meteo.com/v1/gfs' +
    '?latitude=' + samples.map(p => p.lat.toFixed(5)).join(',') +
    '&longitude=' + samples.map(p => p.lon.toFixed(5)).join(',') +
    '&current=temperature_2m,wind_speed_10m,wind_direction_10m' +
    '&temperature_unit=fahrenheit&wind_speed_unit=mph';

  fetch(url)
    .then(r => r.json())
    .then(data => {
      if (data.error) {
        console.error('Open-Meteo:', data.reason);
        return;
      }
      const list = Array.isArray(data) ? data : [data];
      if (list.length !== samples.length) {
        console.error('Open-Meteo returned', list.length, 'locations, expected', samples.length);
        return;
      }
      for (let k = 0; k < list.length; k++) {
        const c = list[k].current || {};
        const ws = c.wind_speed_10m || 0;
        const rad = (c.wind_direction_10m || 0) * Math.PI / 180;
        sampleTemp[k] = c.temperature_2m;
        sampleVX[k] = -ws * Math.sin(rad);
        sampleVY[k] = ws * Math.cos(rad);
      }
      hasData = true;
      buildGrid();
      buildField();
      buildWindLattice();
    })
    .catch(err => console.error(err));
}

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
  return [
    a[0] + (b[0] - a[0]) * amt,
    a[1] + (b[1] - a[1]) * amt,
    a[2] + (b[2] - a[2]) * amt
  ];
}

function tempRGB(t) {
  if (t <= T_MID) {
    const amt = Math.min(Math.max((t - T_COLD) / (T_MID - T_COLD), 0), 1);
    return blendRGB(COLD, MID, amt);
  }
  const amt = Math.min(Math.max((t - T_MID) / (T_HOT - T_MID), 0), 1);
  return blendRGB(MID, HOT, amt);
}

function buildGrid() {
  for (let j = 0; j < FIELD_RES; j++) {
    for (let i = 0; i < FIELD_RES; i++) {
      tempGrid[j * FIELD_RES + i] = sampleAt(sampleTemp, (i + 0.5) / FIELD_RES, (j + 0.5) / FIELD_RES);
    }
  }
}

function buildField() {
  field.loadPixels();
  const px = field.pixels;
  for (let n = 0; n < FIELD_RES * FIELD_RES; n++) {
    const bandMid = Math.floor(tempGrid[n] / BAND) * BAND + BAND / 2;
    const c = tempRGB(bandMid);
    const idx = 4 * n;
    px[idx] = c[0];
    px[idx + 1] = c[1];
    px[idx + 2] = c[2];
    px[idx + 3] = 255;
  }
  field.updatePixels();
}

function buildWindLattice() {
  windLattice = [];
  for (let j = 0; j < WIND_GRID; j++) {
    for (let i = 0; i < WIND_GRID; i++) {
      const u = (i + 0.5) / WIND_GRID, v = (j + 0.5) / WIND_GRID;
      const vx = sampleAt(sampleVX, u, v);
      const vy = sampleAt(sampleVY, u, v);
      windLattice.push({ u, v, vx, vy, speed: Math.hypot(vx, vy) });
    }
  }
}

function windRGB(mph) {
  const amt = Math.min(mph / WIND_MAX_MPH, 1);
  const a = [120, 170, 255], b = [255, 255, 255], c = [255, 90, 30];
  return amt < 0.5 ? blendRGB(a, b, amt * 2) : blendRGB(b, c, (amt - 0.5) * 2);
}

function drawWind() {
  const cell = width / WIND_GRID;
  const DOT = 3;
  const wavelength = cell * STREAK_WAVELENGTH;
  const t = millis() / 1000;

  strokeCap(SQUARE);

  for (const L of windLattice) {
    const x = L.u * width, y = L.v * height;

    if (L.speed < CALM_MPH) {
      noStroke();
      fill(255, 40);
      circle(x, y, DOT);
      continue;
    }

    const dx = L.vx / L.speed, dy = L.vy / L.speed;
    const speedAmt = Math.min(L.speed / WIND_MAX_MPH, 1);
    const flow = cell * (STREAK_MIN_SPEED + STREAK_MAX_SPEED * speedAmt);
    const len = cell * STREAK_LENGTH;
    const rgb = windRGB(L.speed);

    const x0 = x - dx * len / 2, y0 = y - dy * len / 2;
    const base = x0 * dx + y0 * dy;
    strokeWeight(3);

    for (let k = 0; k < STREAK_PIECES; k++) {
      const a = k / STREAK_PIECES, b = (k + 1) / STREAK_PIECES;
      const s = base + len * (a + b) / 2;
      let q = ((s - flow * t) / wavelength) % 1;
      if (q < 0) q += 1;
      const alpha = 255 * Math.pow(q, STREAK_SHARPNESS);
      if (alpha < 3) continue;
      stroke(rgb[0], rgb[1], rgb[2], alpha);
      line(x0 + dx * len * a, y0 + dy * len * a, x0 + dx * len * b, y0 + dy * len * b);
    }
  }
  strokeCap(ROUND);
}

function drawTemp() {
  image(field, 0, 0, width, height);
}

function drawMenu() {
  const items = [
    { label: 'Temperature', mode: 'temp' },
    { label: 'Wind', mode: 'wind' }
  ];
  tabs = [];
  textSize(14);
  let x = 10;
  const y = 10, h = 30, pad = 14;

  for (const it of items) {
    const w = textWidth(it.label) + pad * 2;
    const active = mode === it.mode;

    stroke(255, active ? 255 : 120);
    strokeWeight(1.5);
    fill(active ? color(255, 230) : color(0, 160));
    rect(x, y, w, h, 6);

    noStroke();
    fill(active ? 0 : 255);
    textAlign(CENTER, CENTER);
    text(it.label, x + w / 2, y + h / 2 + 1);

    tabs.push({ x, y, w, h, mode: it.mode });
    x += w + 8;
  }
}

function mousePressed() {
  for (const t of tabs) {
    if (mouseX >= t.x && mouseX <= t.x + t.w && mouseY >= t.y && mouseY <= t.y + t.h) {
      mode = t.mode;
      return false;
    }
  }
}

function draw() {
  background(0);

  if (hasData) {
    if (mode === 'temp') drawTemp();
    else drawWind();
  }

  drawMenu();
}

function windowResized() {
  if (PI_FRAME) return;
  const [w, h] = mapSize();
  resizeCanvas(w, h);
}
