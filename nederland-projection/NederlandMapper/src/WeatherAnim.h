#pragma once

#include "ofMain.h"

// The animated live-weather views, drawn by one shader from small data pictures that
// scripts/live_weather.py writes into bin/data/weather/ (format in that file):
//   31  wind right now: streaks flowing with the wind, coloured by speed (the p5 sketch's Wind mode)
//   32  snow and rain right now: white sparkles and blue dots where the forecast has them this hour
//   33  the week ahead: the 7-day forecast played hour by hour from now, temperature colours,
//       snow and rain on top, dimmed at night (p5/weather_forecast_week.js)
// Until the first data arrive these views show LayerSource's placeholder.
class WeatherAnim {
public:
	static const int FIRST = 31, LAST = 33;
	static bool handles(int view) { return view >= FIRST && view <= LAST; }

	void setDir(const std::string & dir) { this->dir = dir; }
	// Every frame: reloads the pictures (on this, the render thread; they are tiny) when
	// weather.txt changes, checked every 2 s. True when new data were installed.
	bool service();
	// The view has just come up: the week starts again from now.
	void restart() { started = ofGetElapsedTimef(); }
	// Draws `view` over the w x h source; false if it has no data yet (show the placeholder).
	bool draw(int view, float alpha, float w, float h);

	float secondsPerDay = 10.0f;   // the week view, as the p5 sketch at Normal speed

private:
	bool load();
	bool setupShader();
	void blendHour(float hour);

	std::string dir;
	float lastCheck = -1e9f;
	long long stamp = 0;           // weather.txt modification time last loaded
	ofTexture nowTex;
	ofPixels weekPix;              // week.png, kept in memory (256 KB): the hour on show is blended from it
	ofPixels hourPix;
	ofTexture hourTex;             // that hour, 16 x 16
	float light = 1.0f;            // its daylight
	bool haveNow = false;
	int weekHours = 0, weekStart = 0;
	float started = 0.0f;
	ofShader shader;
	int shaderState = 0;           // 0 not tried, 1 ready, -1 failed (views then show the placeholder)
};
