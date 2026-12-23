#include "WeatherAnim.h"

#include <cmath>
#include <filesystem>
#include <sstream>

// After "#version 120". Positions are in model pixels (M x M): the model is square and the
// source is stretched to 16:9, so shapes drawn in this space come out round on the model.
// The sums follow p5/weather_forecast_week.js; data encodings are in scripts/live_weather.py.
static const char * WEATHER_FRAGMENT_SHADER = R"(
uniform sampler2D Data;    // 31, 32: now.png (32 x 32, smooth); 33: the hour on show (16 x 16, see WeatherAnim::blendHour)
uniform int mode;          // 1 wind, 2 snow and rain, 3 the week
uniform float t;           // seconds since the mapper started (wraps every hour)
uniform float light;       // the week: daylight of the hour on show, 0.45 at night to 1 by day

const float M = 720.0;
const float TILE = 16.0;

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
	float a = q * q * (1.0 - smoothstep(1.0, 2.0, across)) *
	          (1.0 - smoothstep(cell * 0.5 - 1.0, cell * 0.5, abs(dot(r, d))));
	return windRGB(sp) * a;
}

// A glow per cell and layer: a small four-point star (star = 1) or a round dot (star = 0) that
// lights up and fades at a new random spot each time. `amount` (0..1) is the chance a cell lights
// on a given glow; `rate` is glows per second; `phase` keeps cells out of step with each other.
// The early returns matter on the Pi: most pixels are far from any glow and stop there.
float glow(vec2 p, vec2 ci, float cell, float phase, float seed, float amount, float rate, float star) {
	float cycle = t * rate + phase;
	float n = floor(cycle);
	float h = hash(ci + seed + n * 13.0);
	if (h >= amount) return 0.0;
	vec2 r = abs(p - (ci + 0.3 + 0.4 * fract(h * vec2(4093.0, 7919.0))) * cell);   // where in the cell, from the same draw
	float x = fract(cycle);
	float env = 4.0 * x * (1.0 - x);                   // up and down once per glow, never below 0
	env *= env * env;
	if (max(r.x, r.y) >= (star > 0.5 ? 6.0 * env + 2.0 : 2.6)) return 0.0;
	float core = 1.0 - smoothstep(0.5, 1.8, length(r));
	float arms = (1.0 - smoothstep(0.4, 1.1, min(r.x, r.y))) * (1.0 - smoothstep(0.0, 6.0 * env + 0.01, max(r.x, r.y)));
	float disc = 1.0 - smoothstep(1.2, 2.6, length(r));
	return env * mix(disc, max(core, arms), star);
}

// rain and snow in inches per hour; every cell glows at 0.1 and 0.5 (the p5 sketch's RAIN_FULL, SNOW_FULL)
vec3 precip(vec2 uv, float rain, float snow) {
	if (rain <= 0.0 && snow <= 0.0) return vec3(0.0);
	vec2 p = uv * M;
	vec2 ci = floor(p / 22.0);
	float phase = hash(ci + 7.0);
	float s = snow > 0.0 ? glow(p, ci, 22.0, phase, 0.0, min(snow / 0.5, 1.0), 0.35, 1.0) : 0.0;          // white stars, about 3 s each
	float r = rain > 0.0 ? glow(p, ci, 22.0, fract(phase * 7.0), 101.0, min(rain / 0.1, 1.0), 0.5, 0.0) : 0.0;   // blue dots, about 2 s each
	return max(vec3(s), vec3(120.0, 190.0, 255.0) / 255.0 * r);
}

vec4 texel(vec2 at) { return texture2D(Data, (at + 0.5) / TILE); }

// Bilinear between the hour's 16 x 16 pixels, done here in full precision: the GPU's own
// filtering of 8-bit data steps in 1/255s, which drew the 1F band edges as blocks.
vec3 week(vec2 uv) {
	vec2 f = clamp(uv * TILE - 0.5, 0.0, TILE - 1.0);
	vec2 i = floor(f), j = min(i + 1.0, TILE - 1.0), w = f - i;
	vec4 a = texel(i), b = texel(vec2(j.x, i.y)), c = texel(vec2(i.x, j.y)), d = texel(j);
	vec4 temp = vec4(a.r, b.r, c.r, d.r) * 255.0 + vec4(a.g, b.g, c.g, d.g) * (255.0 / 256.0);   // (F + 30) * 1.7
	float tb = mix(mix(temp.x, temp.y, w.x), mix(temp.z, temp.w, w.x), w.y);
	vec2 rs = mix(mix(a.ba, b.ba, w.x), mix(c.ba, d.ba, w.x), w.y);
	return max(tempRGB(tb / 1.7 - 30.0), precip(uv, rs.x * 0.2, rs.y)) * light;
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
		col = week(uv);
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
	ofPixels now;
	if (!ofLoadImage(now, ofFilePath::join(dir, "now.png")) || now.getNumChannels() != 4) return false;
	upload(nowTex, now);
	haveNow = true;
	weekHours = 0;
	if (hours >= 2 && hours <= 256 && ofLoadImage(weekPix, ofFilePath::join(dir, "week.png")) &&
	    weekPix.getNumChannels() == 4 && weekPix.getWidth() == 256 && weekPix.getHeight() == 256) {
		weekHours = hours;
		weekStart = (first >= 0 && first < hours - 1) ? first : 0;
		if (!hourTex.isAllocated()) {
			hourPix.allocate(16, 16, OF_PIXELS_RGBA);
			hourTex.allocate(hourPix, false);              // GL_TEXTURE_2D
			hourTex.setTextureMinMagFilter(GL_NEAREST, GL_NEAREST);   // the shader blends in full precision
			hourTex.setTextureWrap(GL_CLAMP_TO_EDGE, GL_CLAMP_TO_EDGE);
		}
	}
	return true;
}

// The week's `hour` (fractional), blended from its two tiles of week.png into the 16 x 16 texture
// the shader reads: R, G = temperature with 8 more bits (so the 1F bands stay smooth), B = rain,
// A = snow. Daylight is one number for the whole map. 256 pixels, so this costs the CPU nothing,
// and the GPU reads 4 pixels where it read 8.
void WeatherAnim::blendHour(float hour) {
	const int h0 = (int)hour;
	const int h1 = (h0 + 1 < weekHours) ? h0 + 1 : weekStart;   // the loop goes back to now
	const float f = hour - h0;
	const unsigned char * src = weekPix.getData();
	auto at = [&](int h, int x, int y, int c) {
		return (float)src[(((h / 16) * 16 + y) * 256 + (h % 16) * 16 + x) * 4 + c];
	};
	auto mixed = [&](int x, int y, int c) { return at(h0, x, y, c) + (at(h1, x, y, c) - at(h0, x, y, c)) * f; };
	unsigned char * out = hourPix.getData();
	for (int y = 0; y < 16; ++y) {
		for (int x = 0; x < 16; ++x, out += 4) {
			const long temp = std::min(65535L, std::lround(mixed(x, y, 0) * 256.0f));
			out[0] = (unsigned char)(temp >> 8);
			out[1] = (unsigned char)(temp & 255);
			out[2] = (unsigned char)std::lround(mixed(x, y, 1));
			out[3] = (unsigned char)std::lround(mixed(x, y, 2));
		}
	}
	light = mixed(0, 0, 3) / 255.0f;
	hourTex.loadData(hourPix);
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
	const float now = ofGetElapsedTimef();
	if (week) blendHour(weekStart + std::fmod((now - started) * 24.0f / secondsPerDay, (float)(weekHours - weekStart)));
	ofTexture & tex = week ? hourTex : nowTex;
	ofSetColor(255, 255, 255, (int)(ofClamp(alpha, 0.0f, 1.0f) * 255.0f + 0.5f));
	shader.begin();
	shader.setUniformTexture("Data", tex, 0);
	shader.setUniform1i("mode", view - FIRST + 1);
	shader.setUniform1f("t", std::fmod(now, 3600.0f));   // never restarted, so a view fading out does not jump
	shader.setUniform1f("light", light);
	tex.draw(0, 0, w, h);
	shader.end();
	return true;
}
