#include "ImageLoader.h"

#include <sys/stat.h>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <map>
#include <sstream>

namespace {

namespace stdfs = std::filesystem;

// ---------------------------------------------------------------------------
// Folder scanning
// ---------------------------------------------------------------------------

struct Candidate {
	std::string path;
	std::string label;          // what to call it in logs and STATUS.txt
	long long size = 0;
	long long mtimeNs = 0;
	int priority = 0;           // 0 = upload folder, 1 = legacy folder

	std::string signature() const {
		return path + "|" + std::to_string(size) + "|" + std::to_string(mtimeNs);
	}
};

struct Scan {
	std::vector<std::vector<Candidate>> perLayer;   // best candidate first
	std::vector<std::string> notes;                 // problems worth telling the user about
	bool uploadDirExists = false;
};

std::string lowerCase(std::string s) {
	std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::tolower(c); });
	return s;
}

bool isImageName(const std::string & name) {
	static const char * kExts[] = { ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".gif", ".webp" };
	const std::string ext = lowerCase(stdfs::path(name).extension().string());
	for (const char * e : kExts) {
		if (ext == e) return true;
	}
	return false;
}

// Files that are clearly not meant as artwork and need no comment.
bool isQuietName(const std::string & name) {
	const std::string ext = lowerCase(stdfs::path(name).extension().string());
	return ext == ".txt" || ext == ".md" || ext == ".url" || ext == ".tmp" || ext == ".part"
		|| ext == ".crdownload" || ext == ".db" || ext == ".ini";
}

// Hidden and temporary names: macOS "._photo.png" companions on USB sticks,
// ".DS_Store", Office "~$" files, editor backups.
bool isHiddenName(const std::string & name) {
	return name.empty() || name[0] == '.' || name[0] == '~' || name[0] == '#';
}

// "3 Animal Migration" / "3_wildlife.png" / "3.jpg" -> 3;  "10 Bighorn" -> 10.
// One or two leading digits, no leading zero ("03 x"), not followed by a third
// digit ("2026-11-02.png"), and the number must be an existing layer; else -1.
int leadingLayer(const std::string & name, int numLayers) {
	if (name.empty() || !std::isdigit((unsigned char)name[0])) return -1;
	int n = name[0] - '0';
	if (name.size() > 1 && std::isdigit((unsigned char)name[1])) {
		if (n == 0) return -1;
		if (name.size() > 2 && std::isdigit((unsigned char)name[2])) return -1;
		n = n * 10 + (name[1] - '0');
	}
	return n < numLayers ? n : -1;
}

bool statRegular(const std::string & path, long long & size, long long & mtimeNs) {
	struct stat st;
	if (::stat(path.c_str(), &st) != 0 || !S_ISREG(st.st_mode)) return false;
	size = (long long)st.st_size;
	mtimeNs = (long long)st.st_mtim.tv_sec * 1000000000LL + (long long)st.st_mtim.tv_nsec;
	return true;
}

bool pathExists(const std::string & path) {
	struct stat st;
	return ::stat(path.c_str(), &st) == 0;
}

void addCandidate(Scan & scan, int layer, const std::string & path, const std::string & label, int priority) {
	Candidate c;
	c.path = path;
	c.label = label;
	c.priority = priority;
	if (!statRegular(path, c.size, c.mtimeNs)) return;
	if (c.size <= 0) {
		scan.notes.push_back("\"" + label + "\" is empty (0 bytes) and was ignored.");
		return;
	}
	scan.perLayer[layer].push_back(std::move(c));
}

// Files directly inside a numbered sub-folder: any name is fine.
void scanLayerFolder(Scan & scan, const std::string & dir, const std::string & folderName, int layer) {
	std::error_code ec;
	int entries = 0;
	for (stdfs::directory_iterator it(dir, stdfs::directory_options::skip_permission_denied, ec), end;
		 !ec && it != end; it.increment(ec)) {
		if (++entries > 500) break;
		const std::string name = it->path().filename().string();
		if (isHiddenName(name)) continue;
		std::error_code e2;
		if (!it->is_regular_file(e2)) continue;
		if (isImageName(name)) {
			addCandidate(scan, layer, it->path().string(), name, 0);
		} else if (!isQuietName(name)) {
			scan.notes.push_back("\"" + folderName + "/" + name + "\" is not a picture type I can use. Please save it as PNG or JPG.");
		}
	}
}

// Top level of a folder: numbered sub-folders (upload folder only) and
// numbered image files.
void scanTopLevel(Scan & scan, const std::string & dir, int priority, int numLayers) {
	std::error_code ec;
	int entries = 0;
	for (stdfs::directory_iterator it(dir, stdfs::directory_options::skip_permission_denied, ec), end;
		 !ec && it != end; it.increment(ec)) {
		if (++entries > 500) break;
		const std::string name = it->path().filename().string();
		if (isHiddenName(name)) continue;
		std::error_code e2;
		if (it->is_directory(e2)) {
			if (priority != 0) continue;
			const int layer = leadingLayer(name, numLayers);
			if (layer < 0) {
				scan.notes.push_back("Folder \"" + name + "\" is not used: folder names must start with a number 0-" + std::to_string(numLayers - 1) + ".");
				continue;
			}
			scanLayerFolder(scan, it->path().string(), name, layer);
		} else if (it->is_regular_file(e2)) {
			if (!isImageName(name)) continue;
			const int layer = leadingLayer(name, numLayers);
			if (layer < 0) {
				if (priority == 0) {
					scan.notes.push_back("\"" + name + "\" in the main folder was not used. Put it inside one of the numbered folders.");
				}
				continue;
			}
			addCandidate(scan, layer, it->path().string(), name, priority);
		}
	}
}

Scan scanFolders(const ImageLoader::Settings & cfg) {
	const int n = (int)cfg.layers.size();
	Scan scan;
	scan.perLayer.resize(n);
	if (!cfg.uploadDir.empty()) {
		scan.uploadDirExists = pathExists(cfg.uploadDir);
		if (scan.uploadDirExists) scanTopLevel(scan, cfg.uploadDir, 0, n);
	}
	if (!cfg.legacyDir.empty()) scanTopLevel(scan, cfg.legacyDir, 1, n);

	for (auto & list : scan.perLayer) {
		std::sort(list.begin(), list.end(), [](const Candidate & a, const Candidate & b) {
			if (a.priority != b.priority) return a.priority < b.priority;
			if (a.mtimeNs != b.mtimeNs) return a.mtimeNs > b.mtimeNs;   // newest first
			return a.label < b.label;
		});
	}
	return scan;
}

// A file is safe to read once nobody is still writing it: unchanged since the
// previous scan, and not modified in the last couple of seconds. At start-up
// there is no previous scan, so only files that are clearly old are taken.
bool isSettled(const Candidate & c, const std::map<std::string, std::string> & previous, bool firstScan) {
	const double ageSec = std::difftime(std::time(nullptr), (std::time_t)(c.mtimeNs / 1000000000LL));
	if (firstScan) return ageSec >= 10.0;
	const auto it = previous.find(c.path);
	const bool unchanged = (it != previous.end() && it->second == c.signature());
	// ageSec < 0: the file's clock is ahead of ours (no network time yet); the
	// "unchanged between two scans" test is enough then.
	return unchanged && (ageSec >= 2.0 || ageSec < 0.0);
}

// ---------------------------------------------------------------------------
// Decoding
// ---------------------------------------------------------------------------

// Shrinks `src` to at most maxW x maxH with an exact area average (no aliasing
// like a plain bilinear shrink would give) and converts any pixel format to
// opaque RGBA. Transparent areas are flattened onto black: a projector can
// only add light, so "transparent" means "dark".
void fitToRGBA(const ofPixels & src, int maxW, int maxH, ofPixels & dst) {
	const int sw = (int)src.getWidth();
	const int sh = (int)src.getHeight();
	const int ch = (int)src.getNumChannels();
	const int dw = std::min(sw, maxW);
	const int dh = std::min(sh, maxH);

	struct Span {
		int first = 0;
		int count = 0;
		size_t offset = 0;
	};
	auto makeSpans = [](int srcLen, int dstLen, std::vector<Span> & spans, std::vector<float> & weights) {
		spans.resize(dstLen);
		weights.clear();
		const double scale = (double)srcLen / (double)dstLen;
		for (int d = 0; d < dstLen; ++d) {
			const double start = d * scale;
			const double end = (d + 1) * scale;
			int i0 = (int)std::floor(start);
			int i1 = std::min(srcLen - 1, (int)std::ceil(end) - 1);
			if (i1 < i0) i1 = i0;
			Span & s = spans[d];
			s.first = i0;
			s.count = i1 - i0 + 1;
			s.offset = weights.size();
			double sum = 0.0;
			const size_t base = weights.size();
			for (int i = i0; i <= i1; ++i) {
				const double lo = std::max(start, (double)i);
				const double hi = std::min(end, (double)(i + 1));
				const double w = std::max(0.0, hi - lo);
				weights.push_back((float)w);
				sum += w;
			}
			if (sum <= 0.0) {
				weights[base] = 1.0f;
				sum = 1.0;
			}
			for (size_t k = base; k < weights.size(); ++k) weights[k] = (float)(weights[k] / sum);
		}
	};

	std::vector<Span> xs, ys;
	std::vector<float> xw, yw;
	makeSpans(sw, dw, xs, xw);
	makeSpans(sh, dh, ys, yw);

	// Pass 1: horizontal. tmp holds dw x sh RGB floats.
	std::vector<float> tmp((size_t)dw * sh * 3);
	std::vector<float> row((size_t)sw * 3);
	const unsigned char * p = src.getData();
	for (int y = 0; y < sh; ++y) {
		const unsigned char * in = p + (size_t)y * sw * ch;
		float * r = row.data();
		for (int x = 0; x < sw; ++x, in += ch, r += 3) {
			switch (ch) {
			case 1:
				r[0] = r[1] = r[2] = in[0];
				break;
			case 2: {
				const float a = in[1] * (1.0f / 255.0f);
				r[0] = r[1] = r[2] = in[0] * a;
				break;
			}
			case 3:
				r[0] = in[0];
				r[1] = in[1];
				r[2] = in[2];
				break;
			default: {
				const float a = in[3] * (1.0f / 255.0f);
				r[0] = in[0] * a;
				r[1] = in[1] * a;
				r[2] = in[2] * a;
				break;
			}
			}
		}
		float * out = tmp.data() + (size_t)y * dw * 3;
		for (int x = 0; x < dw; ++x) {
			const Span & s = xs[x];
			const float * w = xw.data() + s.offset;
			const float * rp = row.data() + (size_t)s.first * 3;
			float a0 = 0, a1 = 0, a2 = 0;
			for (int k = 0; k < s.count; ++k, rp += 3) {
				a0 += rp[0] * w[k];
				a1 += rp[1] * w[k];
				a2 += rp[2] * w[k];
			}
			out[x * 3 + 0] = a0;
			out[x * 3 + 1] = a1;
			out[x * 3 + 2] = a2;
		}
	}

	// Pass 2: vertical, straight into 8-bit RGBA.
	dst.allocate(dw, dh, OF_IMAGE_COLOR_ALPHA);
	unsigned char * o = dst.getData();
	std::vector<float> acc((size_t)dw * 3);
	for (int y = 0; y < dh; ++y) {
		const Span & s = ys[y];
		const float * w = yw.data() + s.offset;
		std::fill(acc.begin(), acc.end(), 0.0f);
		for (int k = 0; k < s.count; ++k) {
			const float * t = tmp.data() + (size_t)(s.first + k) * dw * 3;
			const float wk = w[k];
			for (size_t i = 0; i < acc.size(); ++i) acc[i] += t[i] * wk;
		}
		unsigned char * out = o + (size_t)y * dw * 4;
		for (int x = 0; x < dw; ++x, out += 4) {
			for (int c = 0; c < 3; ++c) {
				const float v = acc[(size_t)x * 3 + c] + 0.5f;
				out[c] = (unsigned char)(v < 0.0f ? 0.0f : (v > 255.0f ? 255.0f : v));
			}
			out[3] = 255;
		}
	}
}

bool decodeImage(const Candidate & c, int maxW, int maxH, ofPixels & out, int & srcW, int & srcH, std::string & error) {
	try {
		if (c.size > 512LL * 1024 * 1024) {
			error = "is too big (over 512 MB).";
			return false;
		}
		ofPixels pix;
		ofImageLoadSettings settings;
		settings.exifRotate = true;   // phone photos show the way up they were taken
		if (!ofLoadImage(pix, c.path, settings) || !pix.isAllocated()) {
			error = "could not be read (damaged, or not really a picture).";
			return false;
		}
		srcW = (int)pix.getWidth();
		srcH = (int)pix.getHeight();
		if (srcW < 2 || srcH < 2) {
			error = "is too small to use.";
			return false;
		}
		fitToRGBA(pix, maxW, maxH, out);
		return true;
	} catch (const std::exception & e) {
		error = std::string("could not be processed (") + e.what() + ").";
	} catch (...) {
		error = "could not be processed.";
	}
	return false;
}

// ---------------------------------------------------------------------------
// STATUS.txt
// ---------------------------------------------------------------------------

struct Report {
	enum State { None, Ok, Waiting, Problem } state = None;
	std::string detail;
};

bool writeFileAtomic(const std::string & path, const std::string & content) {
	const std::string tmp = stdfs::path(path).parent_path().string() + "/.STATUS.tmp";
	{
		std::ofstream f(tmp, std::ios::binary | std::ios::trunc);
		if (!f) return false;
		f << content;
		f.flush();
		if (!f) return false;
	}
	if (std::rename(tmp.c_str(), path.c_str()) != 0) {
		std::remove(tmp.c_str());
		return false;
	}
	return true;
}

std::string buildStatusBody(const ImageLoader::Settings & cfg, const std::vector<Report> & reports, const Scan & scan) {
	std::ostringstream s;
	if (!scan.uploadDirExists) {
		s << "The image folder \"" << cfg.uploadDir << "\" was not found.\n";
		return s.str();
	}
	for (size_t i = 0; i < cfg.layers.size(); ++i) {
		const auto & layer = cfg.layers[i];
		s << (i == 0 ? "Home screen" : "View " + std::to_string(i)) << " - " << layer.title << "\n   ";
		switch (reports[i].state) {
		case Report::Ok:
			s << "OK: " << reports[i].detail;
			break;
		case Report::Waiting:
			s << "WAITING: " << reports[i].detail;
			break;
		case Report::Problem:
			s << "PROBLEM: " << reports[i].detail;
			break;
		default:
			s << (layer.optional ? "no image (plain white is shown)" : "NO IMAGE YET - a test pattern is shown");
			break;
		}
		s << "\n\n";
	}
	if (!scan.notes.empty()) {
		s << "Notes:\n";
		for (const auto & n : scan.notes) s << " - " << n << "\n";
	}
	return s.str();
}

} // namespace

// ---------------------------------------------------------------------------
// ImageLoader
// ---------------------------------------------------------------------------

void ImageLoader::start(const Settings & settings) {
	stop();
	cfg = settings;
	stopFlag = false;
	rescanFlag = false;
	worker = std::thread([this] { run(); });
}

void ImageLoader::stop() {
	if (!worker.joinable()) return;
	{
		std::lock_guard<std::mutex> lock(mutex);
		stopFlag = true;
	}
	wake.notify_all();
	worker.join();
}

bool ImageLoader::tryReceive(Result & out) {
	return results.tryReceive(out);
}

void ImageLoader::requestRescan() {
	rescanFlag = true;
	wake.notify_all();
}

void ImageLoader::run() {
	const int n = (int)cfg.layers.size();
	std::vector<std::string> shownSig(n);        // signature of the file the renderer has now
	std::vector<std::string> shownDetail(n);     // text for STATUS.txt
	std::vector<bool> hasFile(n, false);
	std::map<std::string, std::string> previous; // path -> signature at the previous scan
	std::map<std::string, std::string> failed;   // signature -> why it was rejected
	bool firstScan = true;
	std::string lastBody;

	while (!stopFlag) {
		if (rescanFlag.exchange(false)) {
			std::fill(shownSig.begin(), shownSig.end(), std::string());
			failed.clear();
			lastBody.clear();
		}

		Scan scan = scanFolders(cfg);
		std::map<std::string, std::string> current;
		std::vector<Report> reports(n);
		bool again = false;

		for (int layer = 0; layer < n && !stopFlag; ++layer) {
			const auto & list = scan.perLayer[layer];
			for (const auto & c : list) current[c.path] = c.signature();
			Report & rep = reports[layer];

			if (list.empty()) {
				if (hasFile[layer]) {
					Result r;
					r.layer = layer;
					r.cleared = true;
					results.send(std::move(r));
					hasFile[layer] = false;
					shownSig[layer].clear();
					shownDetail[layer].clear();
				}
				continue;
			}

			// Newest candidate that has not already been rejected.
			const Candidate * pick = nullptr;
			for (const auto & c : list) {
				if (!failed.count(c.signature())) {
					pick = &c;
					break;
				}
			}
			if (!pick) {
				rep.state = Report::Problem;
				rep.detail = "\"" + list[0].label + "\" " + failed[list[0].signature()];
				if (hasFile[layer]) rep.detail += "  Still showing: " + shownDetail[layer];
				continue;
			}

			// Newer files that were rejected: tell the user why they are not used.
			for (const auto & c : list) {
				const auto f = failed.find(c.signature());
				if (f != failed.end()) {
					scan.notes.push_back("\"" + c.label + "\" " + f->second + " This view is using another picture instead.");
				}
			}

			const std::string sig = pick->signature();
			if (sig == shownSig[layer]) {
				rep.state = Report::Ok;
				rep.detail = shownDetail[layer];
				continue;
			}
			if (!isSettled(*pick, previous, firstScan)) {
				rep.state = Report::Waiting;
				rep.detail = "\"" + pick->label + "\" is still being copied or was just changed...";
				if (hasFile[layer]) rep.detail += "  Meanwhile showing: " + shownDetail[layer];
				continue;
			}

			Result r;
			r.layer = layer;
			r.label = pick->label;
			std::string error;
			if (decodeImage(*pick, cfg.maxWidth, cfg.maxHeight, r.pixels, r.sourceWidth, r.sourceHeight, error)) {
				std::ostringstream d;
				d << "\"" << pick->label << "\" (" << r.sourceWidth << "x" << r.sourceHeight;
				if ((int)r.pixels.getWidth() != r.sourceWidth || (int)r.pixels.getHeight() != r.sourceHeight) {
					d << ", shrunk to " << r.pixels.getWidth() << "x" << r.pixels.getHeight();
				}
				d << ")";
				if (pick->priority != 0) d << " [from the program's own layers folder]";
				ofLogNotice("ImageLoader") << "layer " << layer << " <- " << d.str();
				shownSig[layer] = sig;
				shownDetail[layer] = d.str();
				hasFile[layer] = true;
				rep.state = Report::Ok;
				rep.detail = shownDetail[layer];
				results.send(std::move(r));
			} else {
				ofLogWarning("ImageLoader") << "layer " << layer << ": \"" << pick->label << "\" " << error;
				failed[sig] = error;
				rep.state = Report::Problem;
				rep.detail = "\"" + pick->label + "\" " + error;
				again = true;   // try the next candidate right away
			}
		}

		previous.swap(current);
		firstScan = false;

		// Keep STATUS.txt current, writing only when the content really changed.
		if (!stopFlag && scan.uploadDirExists) {
			const std::string body = buildStatusBody(cfg, reports, scan);
			const std::string statusPath = cfg.uploadDir + "/STATUS.txt";
			if (body != lastBody || !pathExists(statusPath)) {
				char stamp[32];
				const std::time_t now = std::time(nullptr);
				std::strftime(stamp, sizeof(stamp), "%Y-%m-%d %H:%M:%S", std::localtime(&now));
				const std::string header =
					"NEDERLAND PROJECTION - STATUS OF YOUR IMAGES\n"
					"(Written automatically by the projector program. Nothing to edit here.)\n"
					"Last change: " + std::string(stamp) + "\n\n";
				if (writeFileAtomic(statusPath, header + body)) lastBody = body;
			}
		}

		std::unique_lock<std::mutex> lock(mutex);
		wake.wait_for(lock, std::chrono::milliseconds(again ? 50 : cfg.scanIntervalMs),
			[this] { return stopFlag.load() || rescanFlag.load(); });
	}
}
