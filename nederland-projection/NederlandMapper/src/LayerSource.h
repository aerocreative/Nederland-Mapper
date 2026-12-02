#pragma once

#include "ofMain.h"
#include "FboSource.h"
#include "ImageLoader.h"

// An ofxPiMapper FBO source that shows one of several map layers and
// cross-fades between them. Map ONE surface onto the topographic model with
// this source; every layer is then warped to the model identically.
//
// Layer artwork comes from the "Nederland Layer Images" folder on the Desktop
// (one numbered sub-folder per view; see ImageLoader.h). Images are loaded in
// the background and replaced live when files change. Until a layer has an
// image it shows a generated placeholder (the idle layer 0 shows plain white).
//
// Efficiency: the FBO is only redrawn while something changes (a cross-fade,
// a new image, or an animated placeholder). In the steady state the addon
// skips the FBO completely.
//
// Image quality: the calibrated quad on the projector is much smaller than the
// 1280x720 FBO (about 730x620 px), so the picture is shrunk when it is drawn.
// The FBO therefore uses a GL_TEXTURE_2D texture with mipmaps (trilinear, plus
// anisotropic filtering when the GPU has it): every projector pixel averages
// the picture pixels it covers, so thin streams and roads neither break up nor
// alias. The mipmaps are rebuilt only when the FBO is redrawn.
class LayerSource : public ofx::piMapper::FboSource {
public:
	LayerSource(int width = 1280, int height = 720);
	~LayerSource();

	// Optional; call before the source is registered with ofxPiMapper.
	void configure(const std::string & uploadDir, const std::string & legacyDir);

	void setup();
	void update();
	void draw();

	// Render-thread housekeeping (installs freshly loaded images); every frame.
	void service();

	void setLayer(int index);

	// Show `index` and play its animation once (if it has one), then hold the
	// picture. The last frame of every animation equals the picture, so the hand-over
	// is invisible. Any other setLayer/playLayer stops it.
	void playLayer(int index);
	void setAnimationsDir(const std::string & dir) { animDir = dir; }
	// Slide sounds: <dir>/<index>_<name>.ogg (or .wav), started by playLayer and
	// faded out when the view changes. Muted = silent, but clips keep their timing.
	void setAudioDir(const std::string & dir) { audioDir = dir; }
	void setMuted(bool m);
	int getLayer() const { return target; }
	int getNumLayers() const { return (int)layers.size(); }

	// True while frames must be produced quickly (fade, new image, animation).
	bool isBusy() const;

	// Read all images again, ignoring what was loaded or rejected before.
	void reloadImages();
	void shutdown();

	// Seconds for a cross-fade between layers.
	float fadeSeconds = 0.8f;

private:
	struct Layer {
		std::string label;     // upper case, drawn on the placeholder
		std::string title;     // for STATUS.txt
		ofColor color;
		ofTexture tex;
		bool hasImage = false;
	};

	std::string findAnimation(int index) const;
	std::string findSound(int index) const;
	void fadeOutSound();
	void updateSounds();
	void stopAnimation();
	void drawLayer(int index, float alpha);
	void drawPlaceholder(const Layer & layer, int index);
	void drawMarker(float labelAlpha);
	void allocateFilteredFbo();
	void refreshMipmaps();
	void applyResult(ImageLoader::Result & r);
	void markDirty();
	bool isAnimated(int index) const { return index != 0 && !layers[index].hasImage; }
	bool needsAnotherFrame() const;

	// Slide animation (one at a time). animView = the view it belongs to, -1 = none.
	ofVideoPlayer anim;
	std::string animDir;
	int animView = -1;
	bool animHasFrame = false;   // false until the first decoded frame: draw nothing (frames start dark)
	// Frames come as NV12 (brightness + colour planes) and a small shader turns them into
	// RGB on the GPU; converting to RGB in GStreamer took a whole CPU core. If NV12 does not
	// work (no shader, or no frame arrives), animYuv goes false and RGB is used from then on.
	bool animYuv = true;
	float animStarted = 0.0f;
	std::string animPath;
	ofShader yuvShader;
	int yuvShaderTarget = 0;     // texture target the shader was built for (0 = not built)
	bool drawAnimYuv(float alpha);
	bool openAnimation(const std::string & path);
	float animDeadline = 0.0f;   // stop by then even if the player never reports the end

	// Slide sound. Two players so the old one can fade out while the new one fades in.
	struct Sound { ofSoundPlayer player; float level = 0.0f; float goal = 0.0f; bool handedOn = false; };
	Sound sounds[2];
	int soundNow = 0;            // the one that belongs to the current slide
	std::string loopClip;        // the current slide's sound, played again and again while it is up
	bool startSound(const std::string & clip);
	void loopSound();
	std::string audioDir;
	bool muted = false;
	float soundFadeSeconds = 1.0f;
	float lastSoundUpdate = 0.0f;

	std::vector<Layer> layers;
	ImageLoader loader;
	std::string uploadDir, legacyDir;
	int width, height;
	int current = 0;        // layer fading out
	int target = 0;         // layer fading in
	float mix = 1.0f;       // 0 = all current, 1 = all target
	int redrawFrames = 3;   // frames still to draw after a change
	bool mipmaps = false;   // FBO texture has a mipmap chain (false = plain linear filtering)

	// "You are here" marker: the red dot is drawn on top of every layer, the
	// words only on the white idle screen (view 0). Position in source pixels (1280x720 picture space). Override with
	// the environment variable NEDERLAND_YOU_ARE_HERE="x,y", or "off" to hide it.
	bool markerOn = true;
	float markerX = 944.0f, markerY = 417.0f;   // Wild Bear Nature Center
	ofTrueTypeFont markerFont;
	// The 1280x720 picture covers the (almost square) model, so one picture pixel
	// is wider than it is tall on the model. The marker is drawn squeezed by this
	// factor vertically so that the dot is round and the text is not condensed
	// once it is on the model. = (width / height) / (model width / model height),
	// model 31526.65 m x 31620.76 m (MAP_SPEC.md). Set in setup().
	float markerStretch = 1.0f;
};
