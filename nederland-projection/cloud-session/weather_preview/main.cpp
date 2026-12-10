// Headless check of WeatherAnim: draws one view and saves frames at given seconds.
#include "ofMain.h"
#include "WeatherAnim.h"
static std::string gDir, gOut; static int gView; static std::vector<float> gTimes;
class App : public ofBaseApp {
	WeatherAnim w; size_t next = 0; ofFbo fbo;
	void setup() override { w.setDir(gDir); w.service(); w.restart(); fbo.allocate(1280, 720, GL_RGBA); }
	void draw() override {
		fbo.begin(); ofClear(0, 0, 0, 255); ofEnableAlphaBlending();
		bool ok = w.draw(gView, 1.0f, 1280, 720); fbo.end();
		ofSetColor(255); fbo.draw(0, 0);
		if (next < gTimes.size() && ofGetElapsedTimef() >= gTimes[next]) {
			ofPixels p; fbo.readToPixels(p);
			ofSaveImage(p, gOut + "_" + ofToString(gTimes[next], 1) + ".png");
			ofLogNotice() << "saved t=" << gTimes[next] << " drew=" << ok << " fps=" << ofGetFrameRate();
			if (++next == gTimes.size()) ofExit();
		}
	}
};
int main(int argc, char ** argv) {
	gDir = argv[1]; gView = std::stoi(argv[2]); gOut = argv[3];
	for (int i = 4; i < argc; ++i) gTimes.push_back(std::stof(argv[i]));
	ofGLWindowSettings s; s.setSize(1280, 720); s.setGLVersion(2, 1);
	ofCreateWindow(s); ofRunApp(new App());
}
