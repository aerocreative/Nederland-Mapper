#pragma once

#include "ofMain.h"

#include <atomic>
#include <condition_variable>
#include <mutex>
#include <thread>

// Watches the image folders on a background thread. When an image appears or
// changes it is decoded, fitted to the projector size and handed to the render
// thread, so adding artwork never stalls the projection and needs no restart.
// This class never touches OpenGL.
//
// Where images are looked for (best first), for every layer number N:
//   1. <uploadDir>/<any sub-folder whose name starts with N>/<any image>
//      (e.g. "1 Foliage by Elevation/map.jpg"); the newest image wins
//   2. <uploadDir>/<any image whose file name starts with N>   (e.g. "1_foliage.png")
//   3. <legacyDir>/<any image whose file name starts with N>   (bin/data/layers)
// A readable status report is written to <uploadDir>/STATUS.txt whenever it changes.
class ImageLoader {
public:
	struct LayerInfo {
		std::string title;       // shown in STATUS.txt, e.g. "Foliage by Elevation"
		bool optional = false;   // the home screen has a built-in default
	};

	struct Settings {
		std::string uploadDir;   // user-facing folder (may be empty or missing)
		std::string legacyDir;   // old location, files named "<N>_something.png"
		std::vector<LayerInfo> layers;
		int maxWidth = 1280;     // images larger than this are shrunk (never enlarged)
		int maxHeight = 720;
		int scanIntervalMs = 1500;
	};

	struct Result {
		int layer = -1;
		bool cleared = false;    // true: the image was removed, go back to the placeholder
		std::string label;       // file name, for logs
		int sourceWidth = 0;
		int sourceHeight = 0;
		ofPixels pixels;         // RGBA, already fitted to maxWidth x maxHeight
	};

	ImageLoader() = default;
	~ImageLoader() { stop(); }
	ImageLoader(const ImageLoader &) = delete;
	ImageLoader & operator=(const ImageLoader &) = delete;

	void start(const Settings & settings);
	void stop();

	// Non-blocking; call from the render thread.
	bool tryReceive(Result & out);

	// Forget what was loaded or rejected before and read everything again.
	void requestRescan();

private:
	void run();

	Settings cfg;
	std::thread worker;
	std::mutex mutex;
	std::condition_variable wake;
	std::atomic<bool> stopFlag{false};
	std::atomic<bool> rescanFlag{false};
	ofThreadChannel<Result> results;
};
