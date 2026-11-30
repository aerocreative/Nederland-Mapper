#pragma once

#include <atomic>
#include <deque>
#include <mutex>
#include <string>
#include <thread>

// A small, hardened OSC-over-UDP receiver.
//
// Why not ofxOsc? In openFrameworks 0.12.1, ONE malformed UDP packet (for
// example "unterminated address pattern") makes the receiver's listener thread
// exit for good, while isListening() still says true. The touchscreen would
// silently stop controlling the projector until the program was restarted.
// This receiver checks every byte it reads, ignores anything it cannot parse,
// keeps a bounded queue and never stops listening.
//
// It understands plain OSC messages (not bundles) and keeps the first argument
// of type i, h, f, d or s - all the controller ever sends.
class OscInbox {
public:
	struct Message {
		std::string address;
		char argType = 0;        // 0 = no argument, else 'i' (also h), 'f' (also d) or 's'
		long long intValue = 0;
		double floatValue = 0.0;
		std::string stringValue;
	};

	OscInbox() = default;
	~OscInbox() { stop(); }
	OscInbox(const OscInbox &) = delete;
	OscInbox & operator=(const OscInbox &) = delete;

	// host: "127.0.0.1" (this Pi only) or "0.0.0.0" (also from the network).
	// Returns false if the port could not be opened (for example it is in use).
	bool start(const std::string & host, int port);
	void stop();
	bool isListening() const { return fd >= 0; }

	// Non-blocking. Returns false when the queue is empty.
	bool tryPop(Message & out);

	// Parses one datagram. Public so it can be tested; returns false for anything
	// that is not a well-formed OSC message.
	static bool parse(const unsigned char * data, size_t size, Message & out);

private:
	void run();

	int fd = -1;
	std::thread worker;
	std::atomic<bool> stopFlag{false};
	std::mutex mutex;
	std::deque<Message> queue;
};
