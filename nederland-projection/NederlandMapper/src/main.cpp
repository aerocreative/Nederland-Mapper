#include "ofMain.h"
#include "ofAppGLFWWindow.h"
#include "ofApp.h"

#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>

#include <limits.h>
#include <unistd.h>

#include <cstdlib>
#include <filesystem>

// Command-line options:
//   -f              full screen
//   -M <name>       full screen on the monitor with this output name, e.g. HDMI-1
//                   (found by name, so it does not depend on monitor order)
//   -m <index>      monitor index to use when -M is not given or not found (default 1)
//   -w <px> -h <px> window size when not full screen (default 1280x720)
//   -i <folder>     image folder (default $NEDERLAND_IMAGES_DIR or
//                   ~/Desktop/Nederland Layer Images)
//   -o <host>       address OSC listens on (default 127.0.0.1 = this Pi only;
//                   use 0.0.0.0 to accept commands from the network)
//   -p <port>       OSC port (default 9000)
//   --allow-key-sequences   keep ofxPiMapper's "new"/"ext"/"rbt"/"sdn" words
//
// Environment: NEDERLAND_HEARTBEAT=<file> (see ofApp.h), NEDERLAND_OSC_HOST,
// NEDERLAND_IDLE_FPS (frame rate while nothing moves, 5-60, default 20).

namespace {

// The addon uses paths relative to the working directory ("data/sources/...").
// Always run from the folder that holds the executable.
void enterExecutableDirectory() {
	char buf[PATH_MAX];
	const ssize_t n = readlink("/proc/self/exe", buf, sizeof(buf) - 1);
	if (n <= 0) return;
	buf[n] = '\0';
	std::string dir(buf);
	dir = dir.substr(0, dir.find_last_of('/'));
	if (!dir.empty() && chdir(dir.c_str()) != 0) {
		ofLogWarning("main") << "could not change to " << dir;
	}
}

// ofxPiMapper's directory watcher polls these every 5 seconds and logs an error
// each time if they do not exist. Creating them keeps the log clean.
void prepareDataFolders() {
	std::error_code ec;
	for (const char * d : { "data/sources/images", "data/sources/videos", "data/layers", "data/mapping_backups" }) {
		std::filesystem::create_directories(d, ec);
	}
}

// Returns the GLFW monitor index to use, or -1 if there is none that fits.
int pickMonitor(const std::string & wantedName, int fallbackIndex) {
	if (!glfwInit()) return fallbackIndex;
	int count = 0;
	GLFWmonitor ** monitors = glfwGetMonitors(&count);
	int byName = -1;
	for (int i = 0; i < count; ++i) {
		const char * name = glfwGetMonitorName(monitors[i]);
		int x = 0, y = 0;
		glfwGetMonitorPos(monitors[i], &x, &y);
		ofLogNotice("main") << "monitor " << i << ": " << (name ? name : "?") << " at +" << x << "+" << y;
		if (!wantedName.empty() && name && wantedName == name) byName = i;
	}
	if (byName >= 0) return byName;
	if (!wantedName.empty()) {
		ofLogWarning("main") << "no monitor named " << wantedName << "; using index " << fallbackIndex;
	}
	return (fallbackIndex >= 0 && fallbackIndex < count) ? fallbackIndex : -1;
}

std::string envOr(const char * name, const std::string & fallback) {
	const char * v = std::getenv(name);
	return (v && *v) ? std::string(v) : fallback;
}

} // namespace

int main(int argc, char * argv[]) {
	enterExecutableDirectory();

	bool fullscreen = false;
	int monitor = 1;
	std::string monitorName;
	int w = 1280, h = 720;

	AppOptions opts;
	opts.oscHost = envOr("NEDERLAND_OSC_HOST", opts.oscHost);
	opts.heartbeatFile = envOr("NEDERLAND_HEARTBEAT", "");
	opts.imagesDir = envOr("NEDERLAND_IMAGES_DIR", envOr("HOME", "") + "/Desktop/Nederland Layer Images");
	opts.animationsDir = envOr("NEDERLAND_ANIMATIONS_DIR", envOr("HOME", "") + "/nederland-projection/animations");
	opts.audioDir = envOr("NEDERLAND_AUDIO_DIR", envOr("HOME", "") + "/nederland-projection/audio");
	{
		const int fps = std::atoi(envOr("NEDERLAND_IDLE_FPS", "0").c_str());
		if (fps >= 5 && fps <= 60) opts.idleFps = fps;
	}

	for (int i = 1; i < argc; ++i) {
		const std::string a = argv[i];
		const bool hasValue = i + 1 < argc;
		if (a == "-f") fullscreen = true;
		else if (a == "-m" && hasValue) monitor = std::atoi(argv[++i]);
		else if (a == "-M" && hasValue) monitorName = argv[++i];
		else if (a == "-w" && hasValue) w = std::atoi(argv[++i]);
		else if (a == "-h" && hasValue) h = std::atoi(argv[++i]);
		else if (a == "-i" && hasValue) opts.imagesDir = argv[++i];
		else if (a == "-o" && hasValue) opts.oscHost = argv[++i];
		else if (a == "-p" && hasValue) opts.oscPort = std::atoi(argv[++i]);
		else if (a == "--allow-key-sequences") opts.allowDangerousKeys = true;
		else ofLogWarning("main") << "unknown option " << a;
	}

	prepareDataFolders();

	if (fullscreen) {
		const int idx = pickMonitor(monitorName, monitor);
		if (idx >= 0) {
			monitor = idx;
		} else {
			// Never cover the touchscreen when the projector is not there.
			ofLogWarning("main") << "projector monitor not found; opening a window instead of full screen";
			fullscreen = false;
		}
	}

	ofGLFWWindowSettings settings;
#ifdef TARGET_OPENGLES
	settings.setGLESVersion(2);
#endif
	settings.numSamples = 0;   // the default is 4x MSAA; a flat warped image does not need it
	settings.setSize(w, h);
	settings.windowMode = fullscreen ? OF_FULLSCREEN : OF_WINDOW;
	settings.monitor = monitor;
	settings.title = "NederlandMapper";

	auto window = ofCreateWindow(settings);
	ofRunApp(window, std::make_shared<ofApp>(opts));
	return ofRunMainLoop();
}
