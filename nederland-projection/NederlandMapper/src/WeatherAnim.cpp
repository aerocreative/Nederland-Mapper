#include "WeatherAnim.h"

#include <cmath>
#include <filesystem>
#include <sstream>

// After "#version 120". Positions are in model pixels (M x M): the model is square and the
// source is stretched to 16:9, so shapes drawn in this space come out round on the model.
// The sums follow p5/weather_forecast_week.js; data encodings are in scripts/live_weather.py.
static const char * WEATHER_FRAGMENT_SHADER = R"(
uniform sampler2D Data;
uniform int mode;          // 1 wind, 2 snow and rain, 3 the week
uniform float t;           // seconds since the view came up (wraps every hour)
uniform float hour;        // the week: forecast hour shown, fractional
uniform float hours;       // the week: hours in week.png
uniform float start;       // the week: the hour that is now (playback loops back to it)

const float M = 720.0;
const float TILE = 16.0;
const float TILES = 16.0;

float hash(vec2 p) {       // no sin(): stays random for large cell numbers on any GPU
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

// scripts/live_temperature.py temp_rgb(), in 1F bands: purple 0, blue 32, yellow 66, red 100
vec3 tempRGB(float f) {
	f = floor(f) + 0.5;
	vec3 frost = vec3(140.0, 30.0, 230.0), cold = vec3(0.0, 70.0, 255.0);
	vec3 mid = vec3(255.0, 225.0, 0.0), hot = vec3(230.0, 0.0, 0.0);
	if (f <= 32.0) return mix(frost, cold, clamp(f / 32.0, 0.0, 1.0)) / 255.0;
	if (f <= 66.0) return mix(cold, mid, (f - 32.0) / 34.0) / 255.0;
	return mix(mid, hot, clamp((f - 66.0) / 34.0, 0.0, 1.0)) / 255.0;
}

vec3 windRGB(float mph) {
	float a = min(mph / 30.0, 1.0);
	vec3 calm = vec3(120.0, 170.0, 255.0), strong = vec3(255.0, 90.0, 30.0);
	return (a < 0.5 ? mix(calm, vec3(255.0), a * 2.0) : mix(vec3(255.0), strong, (a - 0.5) * 2.0)) / 255.0;
}

// A streak per cell of a 22 x 22 lattice, along the wind, with light running down it.
vec3 wind(vec2 uv) {
	float cell = M / 22.0;
	vec2 p = uv * M;
	vec2 ci = floor(p / cell);
	vec2 c = (ci + 0.5) * cell;
	vec2 v = (texture2D(Data, c / M).rg * 255.0 - 128.0) / 2.0;   // mph toward east, toward south
	float sp = length(v);
	if (sp < 0.5) return vec3(40.0 / 255.0) * (1.0 - smoothstep(1.0, 2.0, length(p - c)));
	vec2 d = v / sp;
	vec2 r = p - c;
	float across = abs(r.x * d.y - r.y * d.x);
	float flow = cell * (0.4 + 2.6 * min(sp / 30.0, 1.0));
	float q = fract((dot(p, d) - flow * t) / (cell * 1.6));
	float a = pow(q, 2.2) * (1.0 - smoothstep(1.0, 2.0, across)) *
	          (1.0 - smoothstep(cell * 0.5 - 1.0, cell * 0.5, abs(dot(r, d))));
	return windRGB(sp) * a;
}

// One flake per cell of a lattice that falls at `speed`; `amount` (0..1) is the share of cells
// with a flake. Each flake fades in and out over its life, so none pops.
float flakes(vec2 p, float cell, float speed, float seed, float amount) {
	vec2 q = p - vec2(0.0, mod(speed * t, cell * 65536.0));
	vec2 ci = floor(q / cell);
	float h1 = hash(ci + seed), h2 = hash(ci + seed + 17.0), h3 = hash(ci + seed + 41.0);
	if (h1 >= amount) return 0.0;
	vec2 c = (ci + 0.25 + 0.5 * vec2(h2, h3)) * cell;
	c.x += 0.15 * cell * sin(t * 2.0 + h1 * 40.0);
	float env = sin(3.14159 * fract(t / (1.6 + 0.8 * h2) + h3));
	return env * (1.0 - smoothstep(1.5, 2.5, length(q - c)));
}

// Rain: 14 px streaks falling at 520 px/s, one per 14 x 48 cell.
float drops(vec2 p, float amount) {
	vec2 size = vec2(14.0, 48.0);
	vec2 q = p - vec2(0.0, mod(520.0 * t, size.y * 65536.0));
	vec2 ci = floor(q / size);
	float h1 = hash(ci + 3.0), h2 = hash(ci + 23.0), h3 = hash(ci + 57.0);
	if (h1 >= amount) return 0.0;
	vec2 r = q - (ci + vec2(0.2 + 0.6 * h2, 0.75)) * size;   // from the drop's lower end
	float env = sin(3.14159 * fract(t / (0.45 + 0.2 * h2) + h3));
	return env * (1.0 - smoothstep(0.6, 1.4, abs(r.x))) * step(-14.0, r.y) * step(r.y, 0.0);
}

// rain and snow in inches per hour; full density at 0.1 and 0.5 (the p5 sketch's RAIN_FULL, SNOW_FULL)
vec3 precip(vec2 uv, float rain, float snow) {
	vec2 p = uv * M;
	float s = clamp(snow / 0.5, 0.0, 1.0);
	float f = max(flakes(p, 26.0, 40.0, 0.0, s), 0.7 * flakes(p, 34.0, 28.0, 101.0, s));
	float d = drops(p, 0.6 * clamp(rain / 0.1, 0.0, 1.0));
	return max(vec3(f), vec3(150.0, 200.0, 255.0) / 255.0 * d);
}

vec4 texel(vec2 at) { return texture2D(Data, (at + 0.5) / (TILE * TILES)); }

// Bilinear between the tile's pixels done here in full precision: the GPU's own filtering of
// 8-bit data steps in 1/255s, which drew the 1F band edges as blocks.
vec4 tile(float h, vec2 uv) {
	vec2 base = vec2(mod(h, TILES), floor(h / TILES)) * TILE;
	vec2 f = clamp(uv * TILE - 0.5, 0.0, TILE - 1.0);
	vec2 i = floor(f), j = min(i + 1.0, TILE - 1.0), w = f - i;
	return mix(mix(texel(base + i), texel(base + vec2(j.x, i.y)), w.x),
	           mix(texel(base + vec2(i.x, j.y)), texel(base + j), w.x), w.y);
}

void main() {
	vec2 uv = gl_TexCoord[0].xy;
	vec3 col;
	if (mode == 1) {
		col = wind(uv);
	} else if (mode == 2) {
		vec4 d = texture2D(Data, uv);
		col = precip(uv, d.b * 0.2, d.a);
	} else {
		float h0 = floor(hour);
		float h1 = (h0 + 1.0 < hours) ? h0 + 1.0 : start;
		vec4 m = mix(tile(h0, uv), tile(h1, uv), hour - h0);
		col = max(tempRGB(m.r * 150.0 - 30.0), precip(uv, m.g * 0.2, m.b)) * m.a;
	}
	gl_FragColor = vec4(col, 1.0) * gl_Color;
}
)";

bool WeatherAnim::setupShader() {
	const std::string vert = R"(#version 120
void main() {
	gl_TexCoord[0] = gl_MultiTexCoord0;
	gl_FrontColor = gl_Color;
	gl_Position = ftransform();
})";
	const std::string frag = std::string("#version 120\n") + WEATHER_FRAGMENT_SHADER;
	if (shader.setupShaderFromSource(GL_VERTEX_SHADER, vert) &&
	    shader.setupShaderFromSource(GL_FRAGMENT_SHADER, frag) && shader.linkProgram()) {
		shaderState = 1;
		ofLogNotice("WeatherAnim") << "weather views drawn on the GPU";
	} else {
		shaderState = -1;
		ofLogWarning("WeatherAnim") << "shader failed - the weather views show their placeholder";
	}
	return shaderState == 1;
}

static void upload(ofTexture & tex, const ofPixels & pix) {
	tex.allocate(pix, false);                          // GL_TEXTURE_2D, normalised coordinates
	tex.loadData(pix);
	tex.setTextureMinMagFilter(GL_LINEAR, GL_LINEAR);  // the fields are smooth: blend between pixels
	tex.setTextureWrap(GL_CLAMP_TO_EDGE, GL_CLAMP_TO_EDGE);
}

bool WeatherAnim::load() {
	int hours = 0, first = 0;
	ofBuffer text = ofBufferFromFile(ofFilePath::join(dir, "weather.txt"));
	for (const auto & line : text.getLines()) {
		std::istringstream in(line);
		std::string key;
		if (!(in >> key)) continue;
		if (key == "week_hours") in >> hours;
		else if (key == "week_start") in >> first;
	}
	ofPixels now, week;
	if (!ofLoadImage(now, ofFilePath::join(dir, "now.png")) || now.getNumChannels() != 4) return false;
	upload(nowTex, now);
	haveNow = true;
	weekHours = 0;
	if (hours >= 2 && hours <= 256 && ofLoadImage(week, ofFilePath::join(dir, "week.png")) &&
	    week.getNumChannels() == 4 && week.getWidth() == 256 && week.getHeight() == 256) {
		upload(weekTex, week);
		weekHours = hours;
		weekStart = (first >= 0 && first < hours - 1) ? first : 0;
	}
	return true;
}

bool WeatherAnim::service() {
	const float now = ofGetElapsedTimef();
	if (dir.empty() || now - lastCheck < 2.0f) return false;
	lastCheck = now;
	std::error_code ec;
	const auto mt = std::filesystem::last_write_time(ofFilePath::join(dir, "weather.txt"), ec);
	if (ec || (long long)mt.time_since_epoch().count() == stamp) return false;
	stamp = (long long)mt.time_since_epoch().count();   // a bad set is retried when the file changes again
	if (!load()) {
		ofLogWarning("WeatherAnim") << "could not read the pictures in " << dir;
		return false;
	}
	ofLogNotice("WeatherAnim") << "new weather data, " << weekHours << " forecast hours from hour " << weekStart;
	return true;
}

bool WeatherAnim::draw(int view, float alpha, float w, float h) {
	const bool week = (view == LAST);
	if (!handles(view) || shaderState < 0 || (week ? weekHours < 2 : !haveNow)) return false;
	if (shaderState == 0 && !setupShader()) return false;
	const float el = ofGetElapsedTimef() - started;
	float hour = 0.0f;
	if (week) hour = weekStart + std::fmod(el * 24.0f / secondsPerDay, (float)(weekHours - weekStart));
	ofTexture & tex = week ? weekTex : nowTex;
	ofSetColor(255, 255, 255, (int)(ofClamp(alpha, 0.0f, 1.0f) * 255.0f + 0.5f));
	shader.begin();
	shader.setUniformTexture("Data", tex, 0);
	shader.setUniform1i("mode", view - FIRST + 1);
	shader.setUniform1f("t", std::fmod(el, 3600.0f));
	shader.setUniform1f("hour", hour);
	shader.setUniform1f("hours", (float)weekHours);
	shader.setUniform1f("start", (float)weekStart);
	tex.draw(0, 0, w, h);
	shader.end();
	return true;
}
