#include "LayerSource.h"

#include <cmath>

LayerSource::LayerSource(int w, int h) : width(w), height(h) {
	// Must match the ids used by the touchscreen controller.
	// 0-5 are the touchscreen's buttons; 6-10 are the single-species pictures of
	// "Animal Migration" (3 is its overview). They are ordinary layers: the
	// touchscreen switches to them with /layer 6 .. /layer 10.
	// 11-23 (V2) are the single-slide pictures: each slide of a topic on the
	// touchscreen projects its own simplified picture (controller/exhibit_content.py).
	// 24-27 are the years of the glacier timeline (controller/glacier_timeline.py).
	// 28-30 are the Mountains topic (2026-12-02, scripts/make_ski_landmarks.py).
	layers.resize(31);
	auto set = [&](int i, const char * label, const char * title, ofColor color) {
		layers[i].label = label;
		layers[i].title = title;
		layers[i].color = color;
	};
	set(0, "IDLE",                      "shown before anyone taps a button", ofColor(0, 0, 0));
	set(1, "FOLIAGE BY ELEVATION",      "Foliage by Elevation",         ofColor(79, 157, 93));
	set(2, "WATER & GLACIERS",          "Water & Glaciers",             ofColor(59, 142, 194));
	set(3, "ANIMAL MIGRATION",          "Animal Migration",             ofColor(201, 138, 58));
	set(4, "NEDERLAND INFRASTRUCTURE",  "Nederland Infrastructure",     ofColor(176, 86, 107));
	// Picture is written by scripts/live_temperature.py into bin/data/layers/5_live_temperature.png
	set(5, "LIVE TEMPERATURE",          "Live Temperature",             ofColor(224, 120, 40));
	set(6, "WILDLIFE: ELK",             "Wildlife - Elk",               ofColor(201, 138, 58));
	set(7, "WILDLIFE: MOOSE",           "Wildlife - Moose",             ofColor(201, 138, 58));
	set(8, "WILDLIFE: MULE DEER",       "Wildlife - Mule Deer",         ofColor(201, 138, 58));
	set(9, "WILDLIFE: BLACK BEAR",      "Wildlife - Black Bear",        ofColor(201, 138, 58));
	set(10, "WILDLIFE: BIGHORN SHEEP",  "Wildlife - Bighorn Sheep",     ofColor(201, 138, 58));
	set(11, "WATER: GLACIERS",          "Water - Glaciers",             ofColor(59, 142, 194));
	set(12, "WATER: MELTWATER",         "Water - Glacier Meltwater",    ofColor(59, 142, 194));
	set(13, "WATER: BARKER RESERVOIR",  "Water - Barker Reservoir",     ofColor(59, 142, 194));
	set(14, "ELK: SUMMER",              "Elk - Summer",                 ofColor(201, 138, 58));
	set(15, "ELK: WINTER",              "Elk - Winter",                 ofColor(201, 138, 58));
	set(16, "ELK: ROUTES",              "Elk - Routes and Crossings",   ofColor(201, 138, 58));
	set(17, "INFRASTRUCTURE: ROADS",    "Infrastructure - Roads",       ofColor(176, 86, 107));
	set(18, "INFRASTRUCTURE: HOMES",    "Infrastructure - Homes and Fire", ofColor(176, 86, 107));
	set(19, "INFRASTRUCTURE: WATER",    "Infrastructure - Water and Power", ofColor(176, 86, 107));
	set(20, "INFRASTRUCTURE: RAILROAD", "Infrastructure - Railroad",    ofColor(176, 86, 107));
	set(21, "FOLIAGE: AROUND TOWN",     "Foliage - Around Town",        ofColor(79, 157, 93));
	set(22, "FOLIAGE: HIGH FOREST",     "Foliage - High Forest",        ofColor(79, 157, 93));
	set(23, "FOLIAGE: ABOVE THE TREES", "Foliage - Above the Trees",    ofColor(79, 157, 93));
	set(24, "GLACIER 1900",             "Glacier 1900",                 ofColor(59, 142, 194));
	set(25, "GLACIER 1960",             "Glacier 1960",                 ofColor(59, 142, 194));
	set(26, "GLACIER 1973",             "Glacier 1973",                 ofColor(59, 142, 194));
	set(27, "GLACIER 1999",             "Glacier 1999",                 ofColor(59, 142, 194));
	set(28, "MOUNTAINS: PEAKS",         "Mountains - Peaks",            ofColor(150, 130, 200));
	set(29, "MOUNTAINS: ELDORA",        "Mountains - Eldora Ski Area",  ofColor(150, 130, 200));
	set(30, "MOUNTAINS: DIVIDE",        "Mountains - Continental Divide", ofColor(150, 130, 200));
}

LayerSource::~LayerSource() {
	loader.stop();
}

void LayerSource::configure(const std::string & upload, const std::string & legacy) {
	uploadDir = upload;
	legacyDir = legacy;
}

void LayerSource::setup() {
	// This name is what appears in ofxPiMapper's source-selection list (mode 4)
	// and is stored in the saved mapping, so do not change it.
	name = "Nederland Layers";
	allocateFilteredFbo();

	ImageLoader::Settings s;
	s.uploadDir = uploadDir;
	s.legacyDir = legacyDir;
	s.maxWidth = width;
	s.maxHeight = height;
	for (const auto & L : layers) {
		ImageLoader::LayerInfo info;
		info.title = L.title;
		info.optional = (&L == &layers[0]);
		s.layers.push_back(info);
	}
	loader.start(s);

	// "You are here" marker (see LayerSource.h).
	const std::string where = ofGetEnv("NEDERLAND_YOU_ARE_HERE");
	if (where == "off" || where == "none") {
		markerOn = false;
	} else if (!where.empty()) {
		const auto parts = ofSplitString(where, ",", true, true);
		if (parts.size() == 2) {
			markerX = ofClamp(ofToFloat(parts[0]), 0, width);
			markerY = ofClamp(ofToFloat(parts[1]), 0, height);
		} else {
			ofLogWarning("LayerSource") << "NEDERLAND_YOU_ARE_HERE should be \"x,y\" or \"off\"; got \"" << where << "\"";
		}
	}
	markerStretch = ((float)width / (float)height) / (31526.65f / 31620.76f);
	if (markerOn) {
		// Rendered markerStretch times larger and squeezed vertically when drawn,
		// so the glyphs stay sharp in both directions (see drawMarker).
		ofTrueTypeFontSettings fs("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
		                          (int)std::lround(13.0f * markerStretch));
		fs.antialiased = true;
		fs.addRanges({ ofUnicode::Latin, ofUnicode::Latin1Supplement });
		if (!markerFont.load(fs)) {
			ofLogWarning("LayerSource") << "marker font not found - using the built-in font";
		}
		ofLogNotice("LayerSource") << "\"You are here\" marker at " << markerX << "," << markerY;
	}
	markDirty();
}

void LayerSource::shutdown() {
	stopAnimation();
	for (Sound & snd : sounds) snd.player.unload();
	loader.stop();
}

// Replaces FboSource::allocate(): the addon's FBO gets oF's default texture,
// which on desktop GL is a rectangle texture, and those cannot have mipmaps.
// The addon only uses `fbo` and `texture` (normalized texture coordinates), so
// a GL_TEXTURE_2D target works unchanged.
void LayerSource::allocateFilteredFbo() {
	clear();
	fbo = new ofFbo();
	ofFboSettings s;
	s.width = width;
	s.height = height;
	s.internalformat = GL_RGBA;
	s.textureTarget = GL_TEXTURE_2D;
	s.minFilter = GL_LINEAR;
	s.maxFilter = GL_LINEAR;
	s.wrapModeHorizontal = GL_CLAMP_TO_EDGE;
	s.wrapModeVertical = GL_CLAMP_TO_EDGE;
	s.useDepth = false;
	s.useStencil = false;
	s.numSamples = 0;
	fbo->allocate(s);
	fbo->begin();
	ofClear(0, 0, 0, 255);
	fbo->end();
	texture = &fbo->getTexture();

	ofTexture & t = fbo->getTexture();
	t.generateMipmap();
	mipmaps = t.hasMipmap();
	if (mipmaps) {
		t.setTextureMinMagFilter(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR);
		// Anisotropic filtering: the picture is shrunk more across than down.
		const GLenum maxAniso = 0x84FF, aniso = 0x84FE;   // GL_(MAX_)TEXTURE_MAX_ANISOTROPY
		if (ofGLCheckExtension("GL_EXT_texture_filter_anisotropic") ||
		    ofGLCheckExtension("GL_ARB_texture_filter_anisotropic")) {
			GLfloat most = 1.0f;
			glGetFloatv(maxAniso, &most);
			const GLfloat use = std::min(4.0f, std::max(1.0f, most));
			glBindTexture(GL_TEXTURE_2D, t.getTextureData().textureID);
			glTexParameterf(GL_TEXTURE_2D, aniso, use);
			glBindTexture(GL_TEXTURE_2D, 0);
			ofLogNotice("LayerSource") << "FBO " << width << "x" << height << ": mipmapped, anisotropic x" << use;
		} else {
			ofLogNotice("LayerSource") << "FBO " << width << "x" << height << ": mipmapped (no anisotropic filtering)";
		}
	} else {
		ofLogWarning("LayerSource") << "FBO mipmaps not available - using plain linear filtering";
	}
}

void LayerSource::refreshMipmaps() {
	if (mipmaps) fbo->getTexture().generateMipmap();
}

void LayerSource::reloadImages() {
	loader.requestRescan();
}

void LayerSource::markDirty() {
	redrawFrames = 3;
	setDisableDraw(false);   // let the addon draw our FBO again
}

bool LayerSource::needsAnotherFrame() const {
	const bool soundFading = sounds[0].level != sounds[0].goal || sounds[1].level != sounds[1].goal;
	// A playing animation is not listed: it asks for a redraw only when a new
	// video frame arrives (see service()), 30 times a second, not every frame.
	return redrawFrames > 0 || soundFading || mix < 1.0f || isAnimated(target) || (mix < 1.0f && isAnimated(current));
}

bool LayerSource::isBusy() const {
	return needsAnotherFrame() || animView >= 0;   // keep the app loop fast to poll the video
}

void LayerSource::service() {
	// One image per frame keeps the texture uploads from ever causing a hitch.
	ImageLoader::Result r;
	if (loader.tryReceive(r)) applyResult(r);
	updateSounds();

	if (animView >= 0) {
		anim.update();
		if (anim.isFrameNew()) {
			animHasFrame = true;
			redrawFrames = std::max(redrawFrames, 1);
			setDisableDraw(false);
		}
		if (animYuv && !animHasFrame && ofGetElapsedTimef() - animStarted > 2.0f) {
			ofLogWarning("LayerSource") << "animations: no NV12 frame after 2 s - converting to RGB on the CPU";
			animYuv = false;
		}
		if (!animYuv && anim.getPixelFormat() == OF_PIXELS_NV12) {   // NV12 failed: same clip again as RGB
			anim.close();
			animHasFrame = false;
			if (openAnimation(animPath)) {
				const float d = anim.getDuration();
				animDeadline = ofGetElapsedTimef() + ((d > 0.0f && d < 60.0f) ? d : 12.0f) + 2.0f;
			} else {
				stopAnimation();
				markDirty();
				return;
			}
		}
		if (anim.getIsMovieDone() || ofGetElapsedTimef() > animDeadline) {
			stopAnimation();   // the still is the animation's last frame
			markDirty();
		}
	}
}

// <animDir>/<index>_<name>/loop.mp4, or "" if there is none.
std::string LayerSource::findAnimation(int index) const {
	if (animDir.empty() || index <= 0) return "";
	ofDirectory dir(animDir);
	if (!dir.exists()) return "";
	dir.listDir();
	const std::string prefix = ofToString(index) + "_";
	for (std::size_t i = 0; i < dir.size(); ++i) {
		const std::string name = dir.getName(i);
		if (!dir.getFile(i).isDirectory() || name.compare(0, prefix.size(), prefix) != 0) continue;
		const std::string path = ofFilePath::join(dir.getPath(i), "loop.mp4");
		if (ofFile::doesFileExist(path, false)) return path;
	}
	return "";
}

void LayerSource::playLayer(int index) {
	if (index < 0 || index >= (int)layers.size()) return;
	stopAnimation();
	setLayer(index);   // the cross-fade from the previous picture runs over the first frames
	fadeOutSound();    // also when the same view is played again
	const std::string clip = findSound(index);
	if (!clip.empty()) {
		if (startSound(clip)) {
			sounds[soundNow].level = 0.0f;    // fade in from silence
			loopClip = clip;
			ofLogNotice("LayerSource") << "layer " << index << ": sound " << clip << " (loops)";
		} else {
			ofLogWarning("LayerSource") << "layer " << index << ": could not open " << clip << " - no sound";
		}
	}
	const std::string path = findAnimation(index);
	if (path.empty()) return;
	if (!openAnimation(path)) {
		ofLogWarning("LayerSource") << "layer " << index << ": could not open " << path << " - showing the picture";
		return;
	}
	animView = index;
	animHasFrame = false;
	const float d = anim.getDuration();
	animDeadline = ofGetElapsedTimef() + ((d > 0.0f && d < 60.0f) ? d : 12.0f) + 2.0f;
	ofLogNotice("LayerSource") << "layer " << index << ": playing " << path;
	markDirty();
}

// Opens and starts the clip, as NV12 if that still works, else as RGB.
bool LayerSource::openAnimation(const std::string & path) {
	if (animYuv) {
		anim.setPixelFormat(OF_PIXELS_NV12);
		if (anim.load(path) && anim.getPixelFormat() == OF_PIXELS_NV12) {
			anim.setLoopState(OF_LOOP_NONE);
			anim.play();
			animPath = path;
			animStarted = ofGetElapsedTimef();
			return true;
		}
		anim.close();
		animYuv = false;
		ofLogWarning("LayerSource") << "animations: NV12 not available - converting to RGB on the CPU";
	}
	anim.setPixelFormat(OF_PIXELS_RGB);
	if (!anim.load(path)) return false;
	anim.setLoopState(OF_LOOP_NONE);
	anim.play();
	animPath = path;
	animStarted = ofGetElapsedTimef();
	return true;
}

// Draws the current NV12 frame through the shader. False if it cannot (then
// the caller falls back to RGB).
bool LayerSource::drawAnimYuv(float alpha) {
	auto & planes = anim.getTexturePlanes();
	if (planes.size() < 2 || !planes[0].isAllocated() || !planes[1].isAllocated()) return false;
	const int target = planes[0].getTextureData().textureTarget;
	if (yuvShaderTarget != target) {
		const bool rect = (target != GL_TEXTURE_2D);
		const std::string vert = R"(#version 120
void main() {
	gl_TexCoord[0] = gl_MultiTexCoord0;
	gl_FrontColor = gl_Color;
	gl_Position = ftransform();
})";
		// BT.601, limited range: what ffmpeg's libx264 uses for these RGB-made clips.
		std::string frag = std::string("#version 120\n") +
			(rect ? "#extension GL_ARB_texture_rectangle : enable\n"
			        "uniform sampler2DRect Ytex;\nuniform sampler2DRect UVtex;\n"
			        "#define SAMPLE(t, c) texture2DRect(t, c)\n#define UVSCALE 0.5\n"
			      : "uniform sampler2D Ytex;\nuniform sampler2D UVtex;\n"
			        "#define SAMPLE(t, c) texture2D(t, c)\n#define UVSCALE 1.0\n") + R"(
void main() {
	vec2 tc = gl_TexCoord[0].xy;
	float y = 1.164 * (SAMPLE(Ytex, tc).r - 0.0625);
	vec4 c = SAMPLE(UVtex, tc * UVSCALE);
	float u = c.r - 0.5;
	float v = c.a - 0.5;
	vec3 rgb = vec3(y + 1.596 * v, y - 0.391 * u - 0.813 * v, y + 2.018 * u);
	gl_FragColor = vec4(clamp(rgb, 0.0, 1.0), 1.0) * gl_Color;
})";
		yuvShader.unload();
		if (!yuvShader.setupShaderFromSource(GL_VERTEX_SHADER, vert) ||
			!yuvShader.setupShaderFromSource(GL_FRAGMENT_SHADER, frag) || !yuvShader.linkProgram()) {
			ofLogWarning("LayerSource") << "animations: YUV shader failed - converting to RGB on the CPU";
			return false;
		}
		yuvShaderTarget = target;
		ofLogNotice("LayerSource") << "animations: NV12 frames, colour converted on the GPU (" << (rect ? "rect" : "2D") << " textures)";
	}
	ofSetColor(255, 255, 255, (int)(ofClamp(alpha, 0.0f, 1.0f) * 255.0f + 0.5f));
	yuvShader.begin();
	yuvShader.setUniformTexture("Ytex", planes[0], 0);
	yuvShader.setUniformTexture("UVtex", planes[1], 1);
	planes[0].draw(0, 0, width, height);
	yuvShader.end();
	return true;
}

// <audioDir>/<index>_<name>.ogg or .wav, or "" if there is none.
std::string LayerSource::findSound(int index) const {
	if (audioDir.empty() || index <= 0) return "";
	ofDirectory dir(audioDir);
	if (!dir.exists()) return "";
	dir.allowExt("ogg");
	dir.allowExt("wav");
	dir.listDir();
	const std::string prefix = ofToString(index) + "_";
	for (std::size_t i = 0; i < dir.size(); ++i) {
		if (dir.getName(i).compare(0, prefix.size(), prefix) == 0) return dir.getPath(i);
	}
	return "";
}

// Starts `clip` in the other player and makes it the current one (full goal).
bool LayerSource::startSound(const std::string & clip) {
	soundNow ^= 1;
	Sound & snd = sounds[soundNow];
	snd.player.unload();
	snd.handedOn = false;
	if (!snd.player.load(clip)) return false;
	snd.player.setLoop(false);
	snd.level = 1.0f;
	snd.goal = 1.0f;
	snd.player.setVolume(muted ? 0.0f : snd.level);
	snd.player.play();
	return true;
}

// Each clip has a 1 s fade in and out built in. One second before the current
// clip ends, the same clip starts again in the other player, so the fade-out and
// the next fade-in overlap and the loop has no gap.
void LayerSource::loopSound() {
	if (loopClip.empty()) return;
	Sound & snd = sounds[soundNow];
	if (!snd.player.isLoaded() || !snd.player.isPlaying() || snd.goal <= 0.0f || snd.handedOn) return;
	const float pos = snd.player.getPosition();
	if (pos < 0.05f) return;
	const float lengthMs = snd.player.getPositionMS() / pos;
	if (lengthMs - snd.player.getPositionMS() > 1000.0f) return;
	snd.handedOn = true;
	if (!startSound(loopClip)) {
		ofLogWarning("LayerSource") << "could not loop " << loopClip;
		loopClip.clear();
	}
}

void LayerSource::fadeOutSound() {
	loopClip.clear();   // no more repeats
	for (Sound & snd : sounds) snd.goal = 0.0f;   // both: a loop hand-over may be under way
}

void LayerSource::setMuted(bool m) {
	muted = m;
	ofLogNotice("LayerSource") << (m ? "sound muted" : "sound on");
	for (Sound & snd : sounds) {
		if (snd.player.isLoaded()) snd.player.setVolume(muted ? 0.0f : snd.level);
	}
}

// Steps the fades by real time (the frame rate drops when the picture is still).
void LayerSource::updateSounds() {
	const float now = ofGetElapsedTimef();
	const float step = std::min(0.25f, now - lastSoundUpdate) / std::max(0.05f, soundFadeSeconds);
	lastSoundUpdate = now;
	loopSound();
	for (Sound & snd : sounds) {
		if (!snd.player.isLoaded()) { snd.level = snd.goal = 0.0f; continue; }
		if (!snd.player.isPlaying()) {        // the clip ended by itself (its own tail fades out)
			snd.player.unload();
			snd.level = snd.goal = 0.0f;
			continue;
		}
		if (snd.level < snd.goal) snd.level = std::min(snd.goal, snd.level + step);
		else if (snd.level > snd.goal) snd.level = std::max(snd.goal, snd.level - step);
		snd.player.setVolume(muted ? 0.0f : snd.level);
		if (snd.level <= 0.0f && snd.goal <= 0.0f) {
			snd.player.stop();
			snd.player.unload();
		}
	}
	ofSoundUpdate();
}

void LayerSource::stopAnimation() {
	if (animView < 0) return;
	anim.stop();
	anim.close();
	animView = -1;
	animHasFrame = false;
}

void LayerSource::applyResult(ImageLoader::Result & r) {
	if (r.layer < 0 || r.layer >= (int)layers.size()) return;
	Layer & L = layers[r.layer];

	if (r.cleared) {
		L.tex.clear();
		L.hasImage = false;
		ofLogNotice("LayerSource") << "layer " << r.layer << ": image removed - back to the placeholder";
		markDirty();
		return;
	}

	ofTexture t;
	t.allocate(r.pixels);
	t.loadData(r.pixels);
	if (!t.isAllocated()) {
		ofLogError("LayerSource") << "layer " << r.layer << ": could not create a texture for " << r.label;
		return;
	}
	t.setTextureMinMagFilter(GL_LINEAR, GL_LINEAR);
	t.setTextureWrap(GL_CLAMP_TO_EDGE, GL_CLAMP_TO_EDGE);
	L.tex = std::move(t);
	L.hasImage = true;
	r.pixels.clear();   // the pixels now live on the GPU
	ofLogNotice("LayerSource") << "layer " << r.layer << ": showing " << r.label;
	markDirty();
}

void LayerSource::setLayer(int index) {
	if (index < 0 || index >= (int)layers.size() || index == target) return;
	stopAnimation();   // its view is no longer the one coming in
	fadeOutSound();
	// If a fade is in progress, start the new fade from whatever is mostly visible.
	current = (mix >= 0.5f) ? target : current;
	target = index;
	if (fadeSeconds > 0.0f) {
		mix = 0.0f;
	} else {
		mix = 1.0f;
		current = target;
	}
	ofLogNotice("LayerSource") << "layer -> " << index;
	markDirty();
}

void LayerSource::update() {
	if (mix < 1.0f) {
		// Clamp the step so one long frame cannot skip the whole fade.
		const float dt = std::min(0.25f, std::max(0.0f, (float)ofGetLastFrameTime()));
		mix = std::min(1.0f, mix + dt / std::max(0.05f, fadeSeconds));
		if (mix >= 1.0f) {
			current = target;
			markDirty();   // draw the final, fully opaque frame
		}
	}
}

void LayerSource::draw() {
	ofClear(0, 0, 0, 255);
	ofEnableAlphaBlending();

	if (mix < 1.0f) {
		// A true cross-dissolve: the outgoing layer opaque, the incoming layer
		// on top with rising opacity (smoothstep). Destination alpha stays 1.
		drawLayer(current, 1.0f);
		const float t = mix * mix * (3.0f - 2.0f * mix);
		glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE);
		drawLayer(target, t);
		glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
	} else {
		drawLayer(target, 1.0f);
	}
	if (markerOn) {
		// The words belong to the white home screen (view 0) only; inside a topic
		// just the dot stays. They fade together with the picture.
		const float t = mix * mix * (3.0f - 2.0f * mix);
		float label = (target == 0) ? 1.0f : 0.0f;
		if (mix < 1.0f) label = (current == 0 ? 1.0f - t : 0.0f) + (target == 0 ? t : 0.0f);
		drawMarker(label);
	}
	ofSetColor(255);

	// The addon calls draw() between fbo->begin() and fbo->end(). The mipmaps
	// can only be built from a finished frame, so close the FBO here, rebuild
	// them, and reopen it for the addon's own end().
	if (mipmaps) {
		fbo->end();
		refreshMipmaps();
		fbo->begin();
	}

	if (redrawFrames > 0) --redrawFrames;
	// Nothing left to animate: tell the addon to skip this FBO until something changes.
	if (!needsAnotherFrame()) setDisableDraw(true);
}

void LayerSource::drawLayer(int index, float alpha) {
	const Layer & L = layers[index];
	const int a = (int)(ofClamp(alpha, 0.0f, 1.0f) * 255.0f + 0.5f);
	if (index == animView) {
		if (animHasFrame) {
			if (animYuv && !drawAnimYuv(alpha)) animYuv = false;   // RGB from the next clip on
			if (!animYuv && anim.getPixelFormat() != OF_PIXELS_NV12) {
				ofSetColor(255, 255, 255, a);
				anim.draw(0, 0, width, height);
			}
		}
		return;
	}
	if (L.hasImage && L.tex.isAllocated()) {
		// Stretch to the full source: the image's four corners land on the
		// corners of the mapped surface, whatever the image's aspect ratio.
		ofSetColor(255, 255, 255, a);
		L.tex.draw(0, 0, width, height);
	} else if (index == 0) {
		// Idle with no image: light the whole model plain white.
		ofSetColor(255, 255, 255, a);
		ofDrawRectangle(0, 0, width, height);
	} else {
		ofPushStyle();
		ofSetColor(255, 255, 255, a);
		drawPlaceholder(L, index);
		ofPopStyle();
	}
}

void LayerSource::drawPlaceholder(const Layer & L, int index) {
	float a = ofGetStyle().color.a;  // oF 0.12: style color is ofFloatColor, alpha already 0..1
	ofColor c = L.color;

	// Background tint.
	ofSetColor(c.r * 0.25f, c.g * 0.25f, c.b * 0.25f, 255 * a);
	ofDrawRectangle(0, 0, width, height);

	// Fake "contour lines" so you can see the warp while mapping.
	ofNoFill();
	ofSetLineWidth(2);
	float t = ofGetElapsedTimef() * 0.15f;
	for (int ring = 1; ring <= 9; ++ring) {
		ofSetColor(c, 200 * a);
		ofBeginShape();
		for (int i = 0; i <= 120; ++i) {
			float ang = TWO_PI * i / 120.0f;
			float r = ring * height * 0.05f *
			          (1.0f + 0.18f * ofSignedNoise(cos(ang) + ring * 0.3f, sin(ang), t + index));
			ofVertex(width * 0.5f + cos(ang) * r * 1.6f, height * 0.5f + sin(ang) * r);
		}
		ofEndShape();
	}
	ofFill();

	// Border, to check edges when mapping.
	ofNoFill();
	ofSetLineWidth(6);
	ofSetColor(c, 255 * a);
	ofDrawRectangle(4, 4, width - 8, height - 8);
	ofFill();

	// Label (bitmap font scaled up; no font file required).
	std::string text = ofToString(index) + "  " + L.label;
	float scale = 4.0f;
	ofPushMatrix();
	ofTranslate(40, 80);
	ofScale(scale, scale);
	ofSetColor(255, 255, 255, 255 * a);
	ofDrawBitmapString(text, 0, 0);
	ofSetColor(255, 255, 255, 170 * a);
	ofScale(0.5f, 0.5f);
	ofDrawBitmapString("placeholder - put an image in the \"" + ofToString(index) + "\" folder", 0, 30);
	ofDrawBitmapString("of Desktop/Nederland Layer Images", 0, 50);
	ofPopMatrix();
}

// "You are here": a red dot with a dark and a light ring (readable on white and
// on any picture) and a small two-language label on a dark plate. The label is
// drawn with opacity labelAlpha (1 on the home screen, 0 inside a topic).
//
// Drawn in a local frame: origin at the marker, sizes multiplied by
// markerStretch, then squeezed vertically by the same factor. On the model this
// gives a round dot and normal-width letters (the picture itself is stretched
// across by markerStretch); the height is the same as before.
void LayerSource::drawMarker(float labelAlpha) {
	const float k = markerStretch;
	ofPushStyle();
	ofPushMatrix();
	ofTranslate(markerX, markerY);
	ofScale(1.0f, 1.0f / k);

	ofFill();
	ofSetCircleResolution(64);

	// Small compass behind the rings: four points, north longer and red.
	// Picture up is north (MAP_SPEC); the mapping's rotation turns it with
	// the map, so the red point shows real north on the model.
	for (int i = 0; i < 4; i++) {
		const bool north = (i == 0);
		const float len = (north ? 27.0f : 20.0f) * k, half = 4.5f * k;
		ofPushMatrix();
		ofRotateDeg(90.0f * i);   // 0 = up (north), then east, south, west
		ofSetColor(0, 0, 0, 255);
		ofDrawTriangle(-half - 1.5f * k, -10 * k, half + 1.5f * k, -10 * k, 0, -len - 2.5f * k);
		if (north) ofSetColor(255, 40, 40, 255);
		else ofSetColor(255, 255, 255, 255);
		ofDrawTriangle(-half, -10 * k, half, -10 * k, 0, -len);
		ofPopMatrix();
	}

	ofSetColor(255, 255, 255, 255);
	ofDrawCircle(0, 0, 13 * k);
	ofSetColor(0, 0, 0, 255);
	ofDrawCircle(0, 0, 11 * k);
	ofSetColor(255, 40, 40, 255);
	ofDrawCircle(0, 0, 7.5f * k);

	const int a = (int)std::lround(255.0f * ofClamp(labelAlpha, 0.0f, 1.0f));
	if (a <= 0) {
		ofPopMatrix();
		ofPopStyle();
		return;
	}
	const std::string line1 = "You are here";
	const bool ttf = markerFont.isLoaded();
	const std::string line2 = ttf ? "Usted est\u00e1 aqu\u00ed" : "Usted esta aqui";
	const float lineH = ttf ? markerFont.getLineHeight() : 14.0f * k;
	const float w1 = ttf ? markerFont.stringWidth(line1) : line1.size() * 8.0f * k;
	const float w2 = ttf ? markerFont.stringWidth(line2) : line2.size() * 8.0f * k;
	const float pad = 6.0f * k;
	const float boxW = std::max(w1, w2) + 2 * pad;
	const float boxH = 2 * lineH + 2 * pad - 2 * k;
	// Plate to the upper right of the dot; flipped to the left / below near an
	// edge (x is in picture pixels, y in local units = picture pixels * k).
	float bx = 16 * k, by = -14 * k - boxH;
	if (markerX + bx + boxW > width - 4) bx = -16 * k - boxW;
	if (markerY + by / k < 4) by = 16 * k;
	// "N" above the north point, only with the words (home screen).
	if (ttf) {
		const float nw = markerFont.stringWidth("N");
		ofSetColor(0, 0, 0, a);
		ofDrawCircle(0, -38 * k, 9 * k);
		ofSetColor(255, 255, 255, a);
		markerFont.drawString("N", -nw / 2, -38 * k + markerFont.getLineHeight() * 0.33f);
	}
	ofSetColor(0, 0, 0, a);
	ofDrawRectRounded(bx - 1.5f * k, by - 1.5f * k, boxW + 3 * k, boxH + 3 * k, 6 * k);
	ofSetColor(255, 255, 255, a);
	ofNoFill();
	ofSetLineWidth(1.5f);
	ofDrawRectRounded(bx, by, boxW, boxH, 5 * k);
	ofFill();
	const float y1 = by + pad + lineH * 0.78f, y2 = y1 + lineH;
	if (ttf) {
		markerFont.drawString(line1, bx + pad, y1);
		ofSetColor(255, 210, 120, a);
		markerFont.drawString(line2, bx + pad, y2);
	} else {
		ofPushMatrix();
		ofScale(k, k);   // the bitmap font has a fixed size
		ofDrawBitmapString(line1, (bx + pad) / k, y1 / k);
		ofDrawBitmapString(line2, (bx + pad) / k, y2 / k);
		ofPopMatrix();
	}
	ofPopMatrix();
	ofPopStyle();
}
