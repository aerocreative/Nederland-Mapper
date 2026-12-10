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

// Sparkles: at most one per cell, a small four-point star (star = 1) or a round dot (star = 0)
// that glows up and fades at a new random spot each time. `amount` (0..1) is the chance a cell
// lights on a given glow; `rate` is glows per second.
float sparkles(vec2 p, float cell, float seed, float amount, float rate, float star) {
	vec2 ci = floor(p / cell);
	float cycle = t * rate + hash(ci + seed + 7.0);    // cells flash out of step with each other
	float n = floor(cycle);
	if (hash(ci + seed + n * 13.0) >= amount) return 0.0;
	vec2 c = (ci + 0.3 + 0.4 * vec2(hash(ci + seed + n * 5.0 + 1.0), hash(ci + seed + n * 7.0 + 2.0))) * cell;
	float env = pow(sin(3.14159 * fract(cycle)), 3.0);
	vec2 r = abs(p - c);
	float core = 1.0 - smoothstep(0.5, 1.8, length(r));
	float arms = (1.0 - smoothstep(0.4, 1.1, min(r.x, r.y))) * (1.0 - smoothstep(0.0, 6.0 * env + 0.01, max(r.x, r.y)));
	float dot = 1.0 - smoothstep(1.2, 2.6, length(r));
	return env * mix(dot, max(core, arms), star);
}

// rain and snow in inches per hour; every cell sparkles at 0.1 and 0.5 (the p5 sketch's RAIN_FULL, SNOW_FULL)
vec3 precip(vec2 uv, float rain, float snow) {
	vec2 p = uv * M;
	float s = sparkles(p, 22.0, 0.0, clamp(snow / 0.5, 0.0, 1.0), 0.35, 1.0);   // white stars, about 3 s each
	float r = sparkles(p, 22.0, 101.0, clamp(rain / 0.1, 0.0, 1.0), 0.5, 0.0);  // blue dots, about 2 s each
	return max(vec3(s), vec3(120.0, 190.0, 255.0) / 255.0 * r);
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
