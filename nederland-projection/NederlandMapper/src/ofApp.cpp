#include "ofApp.h"

#include "MappingGuard.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>

ofApp::ofApp(const AppOptions & options) : opts(options) {}

void ofApp::setup() {
	ofSetEscapeQuitsApp(false);   // Esc is used while editing; it must not end the exhibit
	ofBackground(0);
	ofSetVerticalSync(true);
	ofSetFrameRate(60);
	currentFps = 60;

	// Make sure the saved mapping is usable before ofxPiMapper reads it.
	MappingGuard::startup();

	// Register the layer source BEFORE piMapper.setup() so it appears in
	// ofxPiMapper's source list and is restored from the saved mapping.
	layerSource.configure(opts.imagesDir, ofToDataPath("layers", true));
	layerSource.setAnimationsDir(opts.animationsDir);
	layerSource.setAudioDir(opts.audioDir);
	piMapper.registerFboSource(layerSource);
	piMapper.setup();

	// Start in presentation mode (no editing UI on the projector).
	ofHideCursor();

	startOsc();
	lastActivity = ofGetElapsedTimef();
}

void ofApp::update() {
	handleOsc();
	layerSource.service();
	piMapper.update();
	saveMappingIfDue(false);
	MappingGuard::poll();
	updateFrameRate();
	writeHeartbeat();
}

void ofApp::draw() {
	piMapper.draw();
}

void ofApp::exit() {
	saveMappingIfDue(true);
	layerSource.shutdown();
	MappingGuard::poll(true);
	osc.stop();
}

// --- OSC ---------------------------------------------------------------------

void ofApp::startOsc() {
	if (osc.start(opts.oscHost, opts.oscPort)) {
		ofLogNotice("NederlandMapper") << "listening for OSC /layer on " << opts.oscHost << ":" << opts.oscPort;
	} else {
		ofLogError("NederlandMapper") << "could not open OSC port " << opts.oscPort << " on " << opts.oscHost << " - will retry";
	}
}

namespace {

// Accepts only a complete whole number such as "3"; "abc" or "3x" are rejected
// (ofToInt would turn those into 0, i.e. the idle layer).
bool parseWholeNumber(const std::string & s, long long & out) {
	if (s.empty() || s.size() > 12) return false;
	char * end = nullptr;
	const long long v = std::strtoll(s.c_str(), &end, 10);
	if (end == s.c_str() || *end != '\0') return false;
	out = v;
	return true;
}

// The layer number of a /layer or /play message (int, float or string argument).
bool readLayerArg(const OscInbox::Message & m, long long & layer) {
	if (m.argType == 'i') {
		layer = m.intValue;
		return true;
	}
	if (m.argType == 'f') {
		if (!std::isfinite(m.floatValue) || std::fabs(m.floatValue) >= 1e6) return false;
		layer = std::llround(m.floatValue);
		return true;
	}
	if (m.argType == 's') return parseWholeNumber(m.stringValue, layer);
	return false;
}

} // namespace

void ofApp::handleOsc() {
	if (!osc.isListening()) {
		// Port busy (an old copy still shutting down?). Keep trying.
		const float now = ofGetElapsedTimef();
		if (now >= nextOscRetry) {
			nextOscRetry = now + 2.0f;
			startOsc();
		}
		return;
	}

	int budget = 256;   // never spend a whole frame on a flood of messages
	OscInbox::Message m;
	while (budget-- > 0 && osc.tryPop(m)) {
		if ((m.address == "/layer" || m.address == "/play") && m.argType != 0) {
			// /layer <n>: show view n. /play <n>: show it and play its animation once
			// (the controller sends it when a visitor taps Next, followed by /layer n).
			long long layer = -1;
			const bool ok = readLayerArg(m, layer);
			if (ok && layer >= 0 && layer < layerSource.getNumLayers()) {
				if (m.address == "/play") layerSource.playLayer((int)layer);
				else layerSource.setLayer((int)layer);   // no-op if it is already the current layer
				lastActivity = ofGetElapsedTimef();
			} else {
				ofLogWarning("NederlandMapper") << "ignored " << m.address << " with a value outside 0-" << (layerSource.getNumLayers() - 1);
			}
		} else if (m.address == "/fade" && (m.argType == 'f' || m.argType == 'i')) {
			// Optional: /fade <seconds> to change the cross-fade length.
			const double f = (m.argType == 'f') ? m.floatValue : (double)m.intValue;
			if (std::isfinite(f)) layerSource.fadeSeconds = ofClamp((float)f, 0.0f, 10.0f);
		} else if (m.address == "/mute" && (m.argType == 'i' || m.argType == 'f')) {
			// /mute 1: silence the slide sounds, /mute 0: sound on (the touchscreen's button).
			layerSource.setMuted(m.argType == 'i' ? m.intValue != 0 : m.floatValue != 0.0);
		} else if (m.address == "/reload") {
			// Optional: read all images again.
			layerSource.reloadImages();
		} else {
			ofLogVerbose("NederlandMapper") << "ignored OSC " << m.address;
		}
	}
}

// --- Efficiency and health ---------------------------------------------------

// Full speed only while something moves or someone is editing; a still image
// only needs to be shown, so it runs at opts.idleFps.
void ofApp::updateFrameRate() {
	const bool editing = piMapper.getMode() != ofx::piMapper::PRESENTATION_MODE;
	const bool busy = editing || layerSource.isBusy() || (ofGetElapsedTimef() - lastActivity) < 2.0f;
	const int wanted = busy ? 60 : opts.idleFps;
	if (wanted != currentFps) {
		ofSetFrameRate(wanted);
		currentFps = wanted;
	}
}

// Proof of life for scripts/supervise.sh: if this file stops changing the
// program is hung (not just crashed) and gets restarted.
void ofApp::writeHeartbeat() {
	if (opts.heartbeatFile.empty()) return;
	const float now = ofGetElapsedTimef();
	if (now - lastHeartbeat < 2.0f) return;
	lastHeartbeat = now;
	if (FILE * f = std::fopen(opts.heartbeatFile.c_str(), "w")) {
		std::fprintf(f, "%llu %.1f %d\n", (unsigned long long)ofGetFrameNum(), ofGetFrameRate(), layerSource.getLayer());
		std::fclose(f);
	}
}

// --- Input --------------------------------------------------------------------

// ofxPiMapper reacts to the typed words "new" (delete every surface), "ext"
// (quit), "rbt" and "sdn" (reboot / shut down), in any mode. Typing "renew" or
// "next" with a keyboard attached must not wipe the calibration. This mirrors
// the addon's own last-3-keys buffer so the key that would complete one of
// these words is simply not passed on.
bool ofApp::wouldTriggerDangerousSequence(int key) {
	std::string next = keySequence + static_cast<char>(key);
	if (next.size() > 3) next = next.substr(next.size() - 3);
	if (next == "new" || next == "ext" || next == "rbt" || next == "sdn") {
		ofLogWarning("NederlandMapper") << "blocked the key that would complete \"" << next
										<< "\" (clears the mapping / quits / reboots)";
		return true;
	}
	keySequence = next;
	return false;
}

// The calibration is saved by itself one second after the last key or drag in an
// edit mode (2, 3, 4), and at once when 1 goes back to the show. ofxPiMapper alone
// saves only on "s" or once a minute, so a restart could lose the last corrections.
// An unchanged file is written again harmlessly; MappingGuard snapshots only changes.
void ofApp::editedMapping() {
	if (piMapper.getMode() != ofx::piMapper::PRESENTATION_MODE) mappingSaveAt = ofGetElapsedTimef() + 1.0f;
}

void ofApp::saveMappingIfDue(bool now) {
	if (mappingSaveAt <= 0.0f || (!now && ofGetElapsedTimef() < mappingSaveAt)) return;
	mappingSaveAt = 0.0f;
	piMapper.saveProject();
	MappingGuard::poll(true);   // snapshot it right away
	ofLogNotice("NederlandMapper") << "calibration saved";
}

void ofApp::keyPressed(int key) {
	lastActivity = ofGetElapsedTimef();
	if (!opts.allowDangerousKeys && wouldTriggerDangerousSequence(key)) return;
	editedMapping();
	if (key == '1' && mappingSaveAt > 0.0f) mappingSaveAt = ofGetElapsedTimef();   // leaving edit mode: save now

	// Show the cursor while editing so you can grab surface corners.
	if (key == '2' || key == '3' || key == '4') ofShowCursor();
	if (key == '1') ofHideCursor();
	piMapper.keyPressed(key);
}

void ofApp::keyReleased(int key) { piMapper.keyReleased(key); }

void ofApp::mousePressed(int x, int y, int button) {
	lastActivity = ofGetElapsedTimef();
	piMapper.mousePressed(x, y, button);
}

void ofApp::mouseReleased(int x, int y, int button) {
	editedMapping();
	piMapper.mouseReleased(x, y, button);
}

void ofApp::mouseDragged(int x, int y, int button) {
	lastActivity = ofGetElapsedTimef();
	piMapper.mouseDragged(x, y, button);
}
