#include "OscInbox.h"

#include <arpa/inet.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <sys/socket.h>
#include <unistd.h>

#include <cstdint>
#include <cstring>

namespace {

const size_t kMaxPacket = 2048;
const size_t kMaxQueued = 256;   // beyond this, new messages are dropped

// Index of the first byte after the NUL-terminated string starting at `pos`,
// rounded up to a multiple of 4 as OSC requires; 0 if there is no terminator
// inside the packet.
size_t skipPaddedString(const unsigned char * d, size_t size, size_t pos) {
	if (pos >= size) return 0;
	const void * nul = std::memchr(d + pos, 0, size - pos);
	if (!nul) return 0;
	const size_t end = (size_t)((const unsigned char *)nul - d);   // index of the NUL
	return (end + 4) & ~(size_t)3;                                   // NUL included, padded to 4
}

uint32_t be32(const unsigned char * p) {
	return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

uint64_t be64(const unsigned char * p) {
	return ((uint64_t)be32(p) << 32) | be32(p + 4);
}

} // namespace

bool OscInbox::parse(const unsigned char * d, size_t size, Message & out) {
	out = Message();
	if (!d || size < 4 || size > kMaxPacket) return false;

	// Address: "/something", NUL-terminated and padded.
	if (d[0] != '/') return false;   // also rejects "#bundle"
	size_t next = skipPaddedString(d, size, 0);
	if (next == 0) return false;
	out.address.assign((const char *)d, std::strlen((const char *)d));

	// Type tags are optional in very old senders: no tags means no arguments.
	if (next >= size || d[next] != ',') return true;
	const size_t tagsStart = next + 1;
	size_t argPos = skipPaddedString(d, size, next);
	if (argPos == 0) return false;
	const char * tags = (const char *)d + tagsStart;
	if (*tags == '\0') return true;   // "," only: no arguments

	switch (*tags) {
	case 'i':
		if (argPos + 4 > size) return false;
		out.argType = 'i';
		out.intValue = (int32_t)be32(d + argPos);
		break;
	case 'h':
		if (argPos + 8 > size) return false;
		out.argType = 'i';
		out.intValue = (int64_t)be64(d + argPos);
		break;
	case 'f': {
		if (argPos + 4 > size) return false;
		const uint32_t bits = be32(d + argPos);
		float f;
		std::memcpy(&f, &bits, 4);
		out.argType = 'f';
		out.floatValue = f;
		break;
	}
	case 'd': {
		if (argPos + 8 > size) return false;
		const uint64_t bits = be64(d + argPos);
		double v;
		std::memcpy(&v, &bits, 8);
		out.argType = 'f';
		out.floatValue = v;
		break;
	}
	case 's': {
		if (argPos >= size) return false;
		const void * nul = std::memchr(d + argPos, 0, size - argPos);
		if (!nul) return false;
		out.argType = 's';
		out.stringValue.assign((const char *)d + argPos, (const char *)nul);
		break;
	}
	default:
		break;   // T, F, N, ... : keep the address, ignore the argument
	}
	return true;
}

bool OscInbox::start(const std::string & host, int port) {
	stop();
	if (port <= 0 || port > 65535) return false;

	const int s = ::socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
	if (s < 0) return false;

	sockaddr_in addr;
	std::memset(&addr, 0, sizeof(addr));
	addr.sin_family = AF_INET;
	addr.sin_port = htons((uint16_t)port);
	if (::inet_pton(AF_INET, host.c_str(), &addr.sin_addr) != 1) {
		::close(s);
		return false;
	}
	// No SO_REUSEADDR/SO_REUSEPORT on purpose: a second copy of the program must
	// fail to bind instead of silently sharing (and splitting) the messages.
	if (::bind(s, (const sockaddr *)&addr, sizeof(addr)) != 0) {
		::close(s);
		return false;
	}

	fd = s;
	stopFlag = false;
	worker = std::thread([this] { run(); });
	return true;
}

void OscInbox::stop() {
	if (worker.joinable()) {
		stopFlag = true;
		worker.join();
	}
	if (fd >= 0) {
		::close(fd);
		fd = -1;
	}
	std::lock_guard<std::mutex> lock(mutex);
	queue.clear();
}

bool OscInbox::tryPop(Message & out) {
	std::lock_guard<std::mutex> lock(mutex);
	if (queue.empty()) return false;
	out = std::move(queue.front());
	queue.pop_front();
	return true;
}

void OscInbox::run() {
	unsigned char buf[kMaxPacket + 1];
	while (!stopFlag) {
		try {
			pollfd p;
			p.fd = fd;
			p.events = POLLIN;
			p.revents = 0;
			const int r = ::poll(&p, 1, 200);   // wake up regularly to notice stop()
			if (r <= 0 || !(p.revents & POLLIN)) continue;

			const ssize_t n = ::recv(fd, buf, sizeof(buf), 0);
			if (n <= 0) continue;

			Message m;
			if (!parse(buf, (size_t)n, m)) continue;   // garbage: ignore it, keep listening

			std::lock_guard<std::mutex> lock(mutex);
			if (queue.size() < kMaxQueued) queue.push_back(std::move(m));
		} catch (...) {
			// Nothing here may end the thread.
		}
	}
}
