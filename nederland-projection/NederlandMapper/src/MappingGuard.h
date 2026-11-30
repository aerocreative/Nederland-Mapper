#pragma once

// Protects the hand-calibrated projection mapping (bin/data/ofxpimapper.xml).
//
// Aligning the surface to the physical model is slow work, and the mapping
// file can be lost: ofxPiMapper's autosave writes whatever is in memory, so
// one accidental "clear" in edit mode leaves an empty file.
//
//   startup()  - call BEFORE ofxPiMapper::setup(). If the file is missing,
//                damaged, or has no surfaces, the newest good snapshot (or
//                ofxpimapper.default.xml) is restored. A good file is
//                snapshotted if it changed.
//   poll()     - call every frame. About every 10 s it checks whether the
//                file changed and snapshots it when it is valid.
//
// Snapshots live in bin/data/mapping_backups/ (newest 40 are kept).
namespace MappingGuard {

void startup();
void poll(bool force = false);

} // namespace MappingGuard
