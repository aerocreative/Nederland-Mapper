#pragma once

#include "ofMain.h"
#include "ofxPiMapper.h"
#include "LayerSource.h"
#include "OscInbox.h"

// Default OSC port the touchscreen controller sends to. Keep in sync with
// controller/nederland_control.py (--port).
#define NEDERLAND_OSC_PORT 9000

// Settings that come from the command line / environment (see main.cpp).
struct AppOptions {
	// By default only programs on this Pi can send commands. Use "0.0.0.0" to
	// accept them from the network too (for example a remote tablet).
	std::string oscHost = "127.0.0.1";
	int oscPort = NEDERLAND_OSC_PORT;

	// Folder with one numbered sub-folder per view (see ImageLoader.h).
	std::string imagesDir;

	// Slide animations: <dir>/<view>_<name>/loop.mp4 (made by animations/make_slide_animations.py,
	// installed by scripts/update_from_github.sh). Env NEDERLAND_ANIMATIONS_DIR.
	std::string animationsDir;
	// Slide sounds: <dir>/<view>_<name>.ogg (audio/ in the repo). Env NEDERLAND_AUDIO_DIR.
	std::string audioDir;

	// If set, this file is rewritten every couple of seconds while the render
	// loop is alive. The supervisor script restarts the program if it stops.
	std::string heartbeatFile;

	// Frames per second while nothing moves (fades, editing and the 2 s after any
	// input always run at 60). The picture is still, so this only sets how
	// quickly a new /layer command is noticed (at most 1/idleFps seconds).
	// Env NEDERLAND_IDLE_FPS, 5-60.
	int idleFps = 20;

	// ofxPiMapper clears the mapping / quits / reboots the Pi when you type
	// "new", "ext", "rbt" or "sdn". These are blocked unless this is true.
	bool allowDangerousKeys = false;
};

class ofApp : public ofBaseApp {
public:
	explicit ofApp(const AppOptions & options);

	void setup();
	void update();
	void draw();
	void exit();

	// ofxPiMapper needs keyboard + mouse for editing the mapping.
	void keyPressed(int key);
	void keyReleased(int key);
	void mousePressed(int x, int y, int button);
	void mouseReleased(int x, int y, int button);
	void mouseDragged(int x, int y, int button);

private:
	void startOsc();
	void handleOsc();
	void updateFrameRate();
	void writeHeartbeat();
	void editedMapping();
	void saveMappingIfDue(bool now);
	bool wouldTriggerDangerousSequence(int key);

	AppOptions opts;
	ofxPiMapper piMapper;
	LayerSource layerSource{1280, 720};  // source resolution; match your projector
	OscInbox osc;   // not ofxOscReceiver: see OscInbox.h

	int currentFps = 60;
	float lastActivity = 0.0f;
	float lastHeartbeat = -10.0f;
	float nextOscRetry = 0.0f;
	std::string keySequence;   // mirrors ofxPiMapper's own "last 3 keys" buffer
	float mappingSaveAt = 0.0f;   // > 0: save the calibration at this time (see editedMapping)
};
