#include "MappingGuard.h"

#include "ofMain.h"

#include <sys/stat.h>

#include <algorithm>
#include <cstdio>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <sstream>

namespace {

namespace stdfs = std::filesystem;

const char * const kMappingFile = "ofxpimapper.xml";
const char * const kDefaultFile = "ofxpimapper.default.xml";
const char * const kBackupDir = "mapping_backups";
const size_t kKeepSnapshots = 40;
const float kPollSeconds = 10.0f;

std::string dataFile(const std::string & name) {
	std::string p = ofToDataPath(name, true);
	return p;
}

bool readAll(const std::string & path, std::string & out) {
	std::ifstream f(path, std::ios::binary);
	if (!f) return false;
	std::ostringstream ss;
	ss << f.rdbuf();
	out = ss.str();
	return out.size() < (4u << 20);   // a mapping file is a few KB; refuse anything absurd
}

// ofxXmlSettings writes plain XML. A usable mapping has the closing tag (so it
// was not cut short) and at least one <surface ...> element.
bool looksValid(const std::string & xml) {
	if (xml.find("</surfaces>") == std::string::npos) return false;
	size_t pos = 0;
	while ((pos = xml.find("<surface", pos)) != std::string::npos) {
		const char c = xml.size() > pos + 8 ? xml[pos + 8] : '\0';
		if (c == ' ' || c == '>' || c == '\t' || c == '\r' || c == '\n') return true;   // not "<surfaces"
		pos += 8;
	}
	return false;
}

bool writeAtomic(const std::string & path, const std::string & content) {
	const std::string tmp = path + ".tmp";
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

std::string timestamp() {
	char buf[32];
	const std::time_t now = std::time(nullptr);
	std::strftime(buf, sizeof(buf), "%Y%m%d_%H%M%S", std::localtime(&now));
	return buf;
}

// Snapshot file names sort oldest-to-newest.
std::vector<std::string> listSnapshots() {
	std::vector<std::string> names;
	std::error_code ec;
	for (stdfs::directory_iterator it(dataFile(kBackupDir), ec), end; !ec && it != end; it.increment(ec)) {
		const std::string n = it->path().filename().string();
		if (n.rfind("ofxpimapper_", 0) == 0 && n.size() > 4 && n.substr(n.size() - 4) == ".xml") names.push_back(n);
	}
	std::sort(names.begin(), names.end());
	return names;
}

void snapshotIfChanged(const std::string & xml) {
	const auto names = listSnapshots();
	if (!names.empty()) {
		std::string newest;
		if (readAll(dataFile(std::string(kBackupDir) + "/" + names.back()), newest) && newest == xml) return;
	}
	const std::string name = std::string("ofxpimapper_") + timestamp() + ".xml";
	if (writeAtomic(dataFile(std::string(kBackupDir) + "/" + name), xml)) {
		ofLogNotice("MappingGuard") << "saved a snapshot of the mapping: " << name;
	}
	// Keep only the newest few.
	auto all = listSnapshots();
	while (all.size() > kKeepSnapshots) {
		std::error_code ec;
		stdfs::remove(dataFile(std::string(kBackupDir) + "/" + all.front()), ec);
		all.erase(all.begin());
	}
}

long long mtimeNs(const std::string & path) {
	struct stat st;
	if (::stat(path.c_str(), &st) != 0) return 0;
	return (long long)st.st_mtim.tv_sec * 1000000000LL + (long long)st.st_mtim.tv_nsec;
}

} // namespace

namespace MappingGuard {

void startup() {
	std::error_code ec;
	stdfs::create_directories(dataFile(kBackupDir), ec);

	const std::string mappingPath = dataFile(kMappingFile);
	std::string current;
	const bool haveCurrent = readAll(mappingPath, current);

	if (haveCurrent && looksValid(current)) {
		snapshotIfChanged(current);
		ofLogNotice("MappingGuard") << "mapping file is OK";
		return;
	}

	ofLogWarning("MappingGuard") << (haveCurrent ? "mapping file has no surfaces or is damaged" : "mapping file is missing")
								 << " - looking for a good copy";

	// Newest good snapshot first, then the shipped default.
	std::string restored, source;
	auto names = listSnapshots();
	for (auto it = names.rbegin(); it != names.rend(); ++it) {
		std::string xml;
		if (readAll(dataFile(std::string(kBackupDir) + "/" + *it), xml) && looksValid(xml)) {
			restored = xml;
			source = *it;
			break;
		}
	}
	if (restored.empty()) {
		std::string xml;
		if (readAll(dataFile(kDefaultFile), xml) && looksValid(xml)) {
			restored = xml;
			source = kDefaultFile;
		}
	}
	if (restored.empty()) {
		ofLogError("MappingGuard") << "no good copy found; ofxPiMapper will start with an empty mapping";
		return;
	}

	if (haveCurrent && !current.empty()) {
		// Keep the bad file for inspection.
		writeAtomic(dataFile(std::string(kBackupDir) + "/invalid_" + timestamp() + ".xml"), current);
	}
	if (writeAtomic(mappingPath, restored)) {
		ofLogWarning("MappingGuard") << "RESTORED the mapping from " << source;
	} else {
		ofLogError("MappingGuard") << "could not write " << mappingPath;
	}
}

void poll(bool force) {
	static float nextCheck = 0.0f;
	static long long lastMtime = 0;
	const float now = ofGetElapsedTimef();
	if (!force && now < nextCheck) return;
	nextCheck = now + kPollSeconds;

	const std::string mappingPath = dataFile(kMappingFile);
	const long long m = mtimeNs(mappingPath);
	if (!force && m == lastMtime) return;
	lastMtime = m;

	std::string xml;
	if (!readAll(mappingPath, xml)) return;
	if (looksValid(xml)) {
		snapshotIfChanged(xml);
	} else {
		ofLogWarning("MappingGuard") << "the mapping file on disk now has no surfaces; "
									 << "it will be restored from the latest snapshot at the next start";
	}
}

} // namespace MappingGuard
